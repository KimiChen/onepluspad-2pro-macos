"""Offline evidence for one OPD2413. No transport, GPT writer or changes to installer validation."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import uuid
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src/tools/installer"))
import layout
from main import memory_identity

BLOCK, SECTORS = 4096, 124196864
HEADER = struct.Struct("<8sIIIIQQQQ16sQIII")
ENTRY = struct.Struct("<16s16sQQQ72s")
TRIPLET = ("boot", "init_boot", "vendor_boot")

def verify(condition, failure):
    if not condition:
        raise ValueError(failure)

def gid(raw):
    return str(uuid.UUID(bytes_le=raw)).upper()

def parse_copy(blocks, primary):
    verify(len(blocks)==5*BLOCK, "Incomplete GPT copy")
    sector = blocks[:BLOCK] if primary else blocks[-BLOCK:]
    array = blocks[BLOCK:] if primary else blocks[:-BLOCK]
    (sig, rev, size, crc, reserved, current, other, first, last, disk,
     base, count, stride, array_crc) = HEADER.unpack_from(sector)
    verify((sig,rev,size,reserved)==(b"EFI PART",65536,HEADER.size,0), "Unexpected GPT header format")
    verify(zlib.crc32(sector[:16]+bytes(4)+sector[20:size])==crc, "GPT header CRC mismatch")
    expected = (1,SECTORS-1,2) if primary else (SECTORS-1,1,SECTORS-5)
    verify((current,other,base)==expected, "Unexpected GPT addresses")
    verify(first==6 and last==SECTORS-6 and disk!=bytes(16), "Unexpected usable sectors or disk GUID")
    # The two headers on this OPD2413 declare 32 entries in a four-block area.
    # Only the first block is in the array CRC. Check the remaining padding separately.
    verify(count==32 and stride==ENTRY.size and count*stride==BLOCK, "Unexpected partition array dimensions")
    verify(not any(array[count*stride:]), "Unexpected nonzero reserved padding")
    array=array[:count*stride]
    verify(zlib.crc32(array)==array_crc, "GPT array CRC mismatch")
    ids={disk}
    parts=[]
    for n,(kind,ident,start,end,flags,name) in enumerate(ENTRY.iter_unpack(array),1):
        if kind==bytes(16):
            verify(not any(ident) and not start and not end and not flags and not any(name),
                   "Residual data in unused entry")
            continue
        verify(ident!=bytes(16) and ident not in ids, "Duplicate or missing partition identity")
        ids.add(ident)
        label=name.decode("utf-16-le").rstrip("\x00")
        verify(label and "\x00" not in label and n==len(parts)+1,"Unexpected labels or numbering")
        verify(first<=start<=end<=last and (not parts or parts[-1].last<start), "Invalid partition boundary")
        parts.append(layout.Partition(n,start,end,label,gid(kind),gid(ident),f"{flags:016X}"))
    verify(len(parts)==15 and len(set(p.name for p in parts))==15, "Expected 15 unique stock entries")
    return layout.Table(SECTORS,last,gid(disk),parts),array

def compare_tables(primary,secondary,report):
    """Return a redacted comparison. Any stock check failure remains a failure."""
    observed,entries=parse_copy(primary,True)
    other,copy=parse_copy(secondary,False)
    verify(observed==other and entries==copy, "GPT copies disagree")
    verify(layout.parse(report)==observed, "RAM inspect differs from the two GPT copies")
    expected=layout.CFG["protected"]
    verify(len(expected)==14, "Unexpected board profile")
    differences=[]
    vector=[]
    for p,fixed in zip(observed.parts[:14], expected):
        verify((p.number,p.first,p.last,p.name)==tuple(fixed[k] for k in ("number","first","last","name")),
               f"Unexpected geometry or label at entry {p.number}")
        if p.kind!=fixed["type"]:
            differences.append(p.number)
        if p.number in (6,7,8,9):
            vector.append(p.kind)
    known=[expected[i-1]["type"] for i in (7,6,9,8)]
    if not differences:
        variant="project-stock"
    elif differences==[6,7,8,9] and vector==known:
        variant="observed-pair-order"
    else:
        variant="unrecognized"
    data=observed.parts[14]
    verify((data.number,data.name,data.first,data.last,data.kind,data.size)==(
        15,"userdata",layout.CFG["userdata_first_lba"],SECTORS-6,layout.ANDROID,493892702208),
        "Unexpected userdata")
    try:
        official=layout.validate(observed)
    except ValueError as error:
        official="REJECTED: "+str(error)
    return {"project_validation":official, "type_order":variant, "different_type_entries":differences,
            "both_gpt_crcs_and_tables_match_report":True, "userdata_bytes":data.size,
            "diagnostic_only":True, "write_authorized":False}

def reference_data():
    raw=(HERE/"c35-reference.json").read_bytes()
    verify(hashlib.sha256(raw).hexdigest()=="c85a90f8086a1a8b60e04e31ce1851659d650a04e03b871dc3abe3a4ffe75609",
           "Signed reference summary differs from the independently rebuilt one")
    signed=json.loads(raw)
    verify(signed['package_sha256']=="d923df1581b58ac4460bef025bf8d47039fe56c2653bd7133753bf005b6afbb9","Wrong reference")
    original_memory=json.loads((HERE.parent/"diagnostic-memory.json").read_text())
    digest=memory_identity(original_memory)
    verify(digest=="0da92c1d0daa0a8189e7aec4ac0aaef19801f34d391dd3731cda5d6b8944ac72","Memory reference changed")
    return signed,digest

def analyze(primary,secondary,report,boot_info,memory):
    result=compare_tables(primary,secondary,report)
    signed,digest=reference_data()
    match={}
    for role in TRIPLET:
        current=boot_info[role+"_a"]
        original=signed["images"][role]
        match[role+"_a"]="length differs" if current["bytes"]!=original["bytes"] else (
            "identical" if current["sha256"]==original["sha256"] else "content differs")
    result["a_boot_images_compared_to_C35"]=match
    result["memory_same_as_diagnostic_snapshot"]=memory_identity(memory)==digest
    return result
