#!/usr/bin/env python3
"""Verify a received Erhai v0.8.1 macOS-only bundle using local files only.

Run with python3 -IBS check_bundle.py /path/to/bundle-macos [--manifest-sha256 HEX].
An independently recorded install.json digest binds all member hashes to the build.
This check cannot determine device compatibility or replace the installation preview.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import stat
import struct
import sys
import tomllib

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parents[1]
SRC = BASE / 'src'
MAP = BASE / 'diagnostic-memory.json'
EXPECTED_MAP = '0da92c1d0daa0a8189e7aec4ac0aaef19801f34d391dd3731cda5d6b8944ac72'
VERSION = '0.8.1'
SIZES = dict(disk_sectors=124196864, android_gib=16)
ROLES = {
    'payload': 'BOOT.BIN', 'installer': 'installer.img', 'stage0': 'stage0.bin',
    'uefi_esp': 'uefi-esp.img', 'uni_xnu_efi': 'UniXNU.efi', 'unixnu_toml': 'unixnu.toml',
    'disk': 'disk.sparse', 'disk_header': 'disk-header.sparse', 'esp': 'esp.fat', 'version': 'VERSION',
}
HASH_KEYS = {'root_code_sha256', 'root_inputs_sha256', 'project_sha256', 'memory_sha256'}
VERSION_KEYS = HASH_KEYS | {'version', 'disk_bytes'}
SHA = re.compile('[0-9a-f]{64}')

sys.path.insert(0, str(SRC / 'tools/installer'))
import main as installer
import layout
from layout import need
PACK = runpy.run_path(str(SRC / 'tools/installer-pack'))
DISK = PACK['system_disk']
HOOK = runpy.run_path(str(SRC / 'tools/boot-hook.py'))


class LocalBundle:
    """Bind only the three upstream file methods. No installer or transport is constructed."""
    file = installer.Installer.file
    validate_bundle = installer.Installer.validate_bundle
    verify_files = installer.Installer.verify_files

    def __init__(self, path, manifest):
        self.bundle = path
        self.manifest = manifest
        self.verified = set()


def unique_object(items):
    obj = dict(items)
    need(len(items) == len(obj), 'duplicate JSON key')
    return obj


def read_json(path):
    need(path.stat().st_size <= 1024**2, f'oversize {path.name}')
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)


def snapshot(folder):
    expected = {'install.json', *ROLES.values()}
    names = {f.name for f in folder.iterdir()}
    need(expected <= names, f'missing files: {sorted(expected - names)}')
    need(not (names - expected - {'.DS_Store'}), 'unlisted bundle members')
    result = {}
    for name in expected:
        info = (folder / name).lstat()
        need(stat.S_ISREG(info.st_mode), f'{name} must be a regular file without symlinks')
        result[name] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    need(len({x[:2] for x in result.values()}) == len(result), 'aliased bundle files')
    return result


def check_store(bundle, logical, store):
    """Match the two sparse images to the original v0.8.1 store writer without expanding them."""
    page = DISK.PAGE
    blocks = store // page
    pages = logical // page
    bitmap_bytes = ((pages + page * 8 - 1) // (8 * page)) * page
    prefix = 1 + bitmap_bytes // page

    def header(count):
        return struct.pack('<IHHHHIIII', DISK.SPARSE_MAGIC, 1, 0, 28, 12, page, blocks, count, 0)

    def raw(count):
        return struct.pack('<HHII', DISK.RAW, 0, count, 12 + count * page)

    # Compare all non-empty GPT pages of the inner disk to the deterministic upstream layout.
    gpt = {}
    for offset, data in DISK.gpt(logical):
        for n, byte in enumerate(data, offset):
            if byte:
                gpt.setdefault(n // page, bytearray(page))[n % page] = byte
    expected = bytearray(bitmap_bytes)
    present = 0
    with bundle.file('disk').open('rb') as f:
        start = f.read(28)
        count, = struct.unpack_from('<I', start, 20)
        need(count >= 2 and start == header(count), 'invalid sparse header')
        need(f.read(12) == raw(prefix) and f.read(page) == bytes(page), 'store header not cleared')
        bitmap = f.read(bitmap_bytes)
        pos = 0
        for _ in range(count - 1):
            kind, reserved, length, size = struct.unpack('<HHII', f.read(12))
            need(not reserved and length > 0, 'invalid sparse chunk')
            if kind == DISK.RAW:
                need(length <= DISK.RUN and pos + length <= pages and size == 12 + length * page,
                     'invalid store data extent')
                bits = ((1 << length) - 1) << (pos % 8)
                for index, byte in enumerate(bits.to_bytes((bits.bit_length() + 7) // 8, 'little'), pos // 8):
                    expected[index] |= byte
                present += length
                start = f.tell()
                for index in list(gpt):
                    if pos <= index < pos + length:
                        f.seek(start + page * (index - pos))
                        need(f.read(page) == gpt.pop(index), 'inner system disk GPT mismatch')
                f.seek(start + length * page)
            else:
                need(kind == DISK.DONT_CARE and size == 12, 'invalid store gap')
            pos += length
        need(pos + prefix == blocks and f.tell() == bundle.file('disk').stat().st_size,
             'unexpected sparse length')
        need(not gpt and expected == bitmap, 'missing inner GPT or wrong store bitmap')
    expected_header = (header(2) + raw(1) + DISK.store_header(pages, present)
                       + struct.pack('<HHII', DISK.DONT_CARE, 0, blocks - 1, 12))
    with bundle.file('disk_header').open('rb') as f:
        need(f.read(len(expected_header) + 1) == expected_header, 'store header or page count mismatch')


def check_boot(bundle, logical):
    need(bundle.file('stage0').stat().st_size <= HOOK['STAGE0_LIMIT'], 'oversized stage0')
    HOOK['validate_stage0_template'](bundle.file('stage0').read_bytes())
    boot_size = tomllib.loads(installer.BOARD_TOML.read_text())['boot']['stage0']['boot_bytes']
    need(bundle.file('installer').stat().st_size == boot_size, 'wrong RAM installer size')
    need(HOOK['parse_avb_footer'](bundle.file('installer').read_bytes()), 'missing installer AVB footer')
    need(bundle.file('uefi_esp').stat().st_size <= boot_size, 'oversized UEFI image')
    need(HOOK['read_uefi_input'](bundle.file('uefi_esp').read_bytes())['dtb'], 'UEFI DTB missing')
    menu = installer.menu_config.generate_unixnu_toml(layout.LAYOUT_SYSTEMS['macos'])
    need(bundle.file('unixnu_toml').read_bytes() == menu.encode(), 'wrong boot menu')
    with bundle.file('esp').open('rb') as f:
        sector = f.read(4096)
        need(sector[82:90] == b'FAT32   ' and struct.unpack_from('<H', sector, 11)[0] == 4096,
             'bad FAT32 ESP geometry')
    need(bundle.file('payload').stat().st_size < layout.GIB, 'payload cannot fit on ESP')
    images = PACK['payload_disks'](bundle.file('payload'))
    need(len(images) == 2 and PACK['seed_bytes'](images[0]) == logical, 'wrong seed or missing project image')
    need(hashlib.sha256(images[1]).hexdigest() == bundle.manifest['project_sha256'], 'project digest differs')


def check(folder, pin=None):
    need(not folder.is_symlink() and folder.is_dir(), 'expected a real bundle directory')
    folder = folder.resolve(strict=True)
    before = snapshot(folder)
    digest = installer.digest(folder / 'install.json')
    if pin is not None:
        need(digest == pin.lower(), 'install.json differs from the build manifest')
    m = read_json(folder / 'install.json')
    need(isinstance(m, dict) and set(m) == VERSION_KEYS | {'files', 'format', 'layout', 'store_bytes'},
         'unexpected install.json schema')
    need(type(m['format']) is int and m['format'] == 2 and m['layout'] == 'macos', 'wrong layout or format')
    need(m['version'] == VERSION == (SRC / 'VERSION').read_text().strip(), 'version mismatch')
    for key in HASH_KEYS:
        need(isinstance(m[key], str) and SHA.fullmatch(m[key]), f'invalid {key}')
    need(type(m['files']) is dict and m['files'].keys() == ROLES.keys(), 'wrong set of bundle roles')
    for role, name in ROLES.items():
        entry = m['files'][role]
        need(isinstance(entry, dict) and set(entry) == {'name', 'bytes', 'sha256'} and entry['name'] == name,
             f'invalid member or path for {role}')
        need(type(entry['bytes']) is int and entry['bytes'] > 0 and isinstance(entry['sha256'], str)
             and SHA.fullmatch(entry['sha256']), f'invalid size or SHA-256 for {role}')
    need(stat.S_ISREG(MAP.lstat().st_mode), 'expected local diagnostic memory map')
    need(installer.memory_identity(read_json(MAP)) == m['memory_sha256'] == EXPECTED_MAP, 'memory map mismatch')
    logical = layout.disk_capacity_mib('macos', **SIZES) * layout.MIB
    store = layout.macos_bytes('macos', **SIZES)
    for key, value in [('disk_bytes', logical), ('store_bytes', store)]:
        need(type(m[key]) is int and m[key] == value, f'wrong {key} for this layout')
    bundle = LocalBundle(folder, m)
    bundle.validate_bundle()
    need(read_json(bundle.file('version')) == {k: m[k] for k in VERSION_KEYS}, 'VERSION differs from manifest')
    bundle.verify_files(ROLES)
    check_boot(bundle, logical)
    check_store(bundle, logical, store)
    need(snapshot(folder) == before and installer.digest(folder / 'install.json') == digest,
         'bundle changed while checking')
    return dict(status='passed', scope='local files only', version=VERSION, layout='macos', **SIZES,
                disk_mib=logical // layout.MIB, store_bytes=store, memory_sha256=m['memory_sha256'],
                manifest_sha256=digest, manifest_pinned=pin is not None, verified_roles=sorted(bundle.verified))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--manifest-sha256', help='SHA-256 recorded on the build host before transfer')
    args = parser.parse_args()
    try:
        receipt = check(args.bundle, args.manifest_sha256)
    except (OSError, ValueError, KeyError, TypeError, struct.error, RuntimeError) as exc:
        parser.exit(1, f'Bundle check failed: {exc}\n')
    print(json.dumps(receipt, indent=2))
