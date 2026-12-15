#!/usr/bin/env python3
"""Check the mainline installer's prepare output before running install.

Usage: python3 -I check_prepared.py WORK SERIAL

WORK is the --work directory given to tools/install.py. Prints CONDITIONS OK
only when prepared.json names SERIAL, holds exactly linux_rootfs and
linux_data, each image file has the recorded size, and each image expands to
the partition size that the backup phase read from the tablet.
"""
import json
import os
import sys

work, serial = sys.argv[1], sys.argv[2]
prepared = json.load(open(os.path.join(work, 'prepared.json')))
backup = json.load(open(os.path.join(work, 'backup.json')))
ok = prepared['serial'] == serial and set(prepared['images']) == {'linux_rootfs', 'linux_data'}
print('rootfs:', prepared['rootfs_sha256'][:16], '| container:', prepared['container'][:40])
for name, entry in prepared['images'].items():
    partition = backup['partitions'][name]['bytes']
    size = os.path.getsize(os.path.join(work, 'images', name + '.img'))
    good = entry['partition_bytes'] == partition and size == entry['bytes']
    ok &= good
    print(f"{name}: image {size / 2**30:.2f} GiB, expands to {entry['partition_bytes']}"
          f" == tablet partition {partition}: {good}")
print('ubuntu boot set:', {k: v[:12] for k, v in prepared['ubuntu_sha256'].items()})
print('CONDITIONS', 'OK' if ok else 'FAILED')
sys.exit(0 if ok else 1)
