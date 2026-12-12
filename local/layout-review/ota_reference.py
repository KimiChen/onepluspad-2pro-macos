"""Read signed OTA manifest reference hashes. Never extract or write firmware."""
from pathlib import Path
from base64 import b64decode
import hashlib
import json
import runpy
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
C35 = ROOT / "stock-C35"
EXPECTED = "d923df1581b58ac4460bef025bf8d47039fe56c2653bd7133753bf005b6afbb9"

def read_reference():
    parser = runpy.run_path(str(C35/"verify_c35.py"))
    require, fields = parser["require"], parser["fields"]
    signed = json.loads((C35/"verification.json").read_bytes())
    with parser["path"].open("rb") as src:
        require(hashlib.file_digest(src,"sha256").hexdigest()==signed["sha256"]==EXPECTED, "ZIP differs from verified C.35")
        src.seek(0)
        with zipfile.ZipFile(src) as z:
            prop=parser["metadata"](z, "payload_properties.txt")
            with z.open("payload.bin") as f:
                header=f.read(24)
                magic,version,size,siglen=struct.unpack(">4sQQI",header)
                require(magic==b"CrAU" and version==2 and 0<size<2**27 and 0<siglen<2**20, "unexpected Android payload")
                manifest=f.read(size)
                require(len(manifest)==size and hashlib.sha256(header+manifest).digest()==b64decode(prop["METADATA_HASH"],validate=True), "metadata integrity")
    expected={"boot","init_boot","vendor_boot","vbmeta","vbmeta_vendor","vbmeta_system"}
    output={}
    for key,value in fields(manifest):
        if key!=13: continue
        record={k:v for k,v in fields(value) if k in (1,6,7)}
        name=record[1].decode("ascii")
        if name not in expected: continue
        info=dict(fields(record[7]))
        require(name not in output and 6 not in record and info[1]==signed["partitions"][name] and len(info[2])==32, "unexpected partition descriptor")
        output[name]={"bytes":info[1],"sha256":info[2].hex()}
    require(set(output)==expected, "incomplete reference")
    return {"package_sha256":EXPECTED, "partial_update":signed["partial_update"], "purpose":"Compare only the byte lengths listed in the signed package. No device data or installation authorization.", "images":output}

if __name__=="__main__":
    print(json.dumps(read_reference(),indent=2,sort_keys=True))
