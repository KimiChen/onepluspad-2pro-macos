"""Synthetic tests only. No USB, network or device operations."""
from dataclasses import replace
import json
import struct
import sys
import unittest
import uuid
import zlib
import gpt_evidence as g

sys.path.insert(0,str(g.HERE.parent/"src/tests/installer"))
from test_install import stock_table, distinct, captured

def build_gpt(table, primary):
    sector=bytearray(4096)
    entries=bytearray(16384)
    for part in table.parts:
        struct.pack_into("<16s16sQQQ72s",entries,128*(part.number-1),uuid.UUID(part.kind).bytes_le,
            uuid.UUID(part.guid).bytes_le,part.first,part.last,int(part.flags,16),part.name.encode("utf-16-le"))
    final=table.sectors-1
    struct.pack_into("<8sIIII",sector,0,b"EFI PART",0x10000,92,0,0)
    struct.pack_into("<QQQQ",sector,24,1 if primary else final,final if primary else 1,6,table.last)
    sector[56:72]=uuid.UUID(table.guid).bytes_le
    struct.pack_into("<QIII",sector,72,2 if primary else final-4,32,128,zlib.crc32(entries[:4096]))
    struct.pack_into("<I",sector,16,zlib.crc32(sector[:92]))
    return bytes(sector+entries if primary else entries+sector)

def change(table, n, **updates):
    parts=list(table.parts)
    parts[n-1]=replace(parts[n-1],**updates)
    return replace(table,parts=parts)

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.stock=distinct(stock_table())
        self.table=self.stock
        diff=json.loads((g.HERE.parent/"slot-a-layout-check.json").read_text())
        for row in diff["differences"]:
            self.table=change(self.table,row["partition"],kind=row["expected_and_observed"]["type"][1])
        self.memory=json.loads((g.HERE.parent/"diagnostic-memory.json").read_text())
        refs=json.loads((g.HERE/"c35-reference.json").read_text())["images"]
        self.boot={k+"_a":refs[k] for k in g.TRIPLET}

    def analyze(self, tbl=None):
        tbl=tbl or self.table
        return g.analyze(build_gpt(tbl,True),build_gpt(tbl,False),captured(tbl),self.boot,self.memory)

    def test_baseline(self):
        out=self.analyze(self.stock)
        self.assertEqual(out["project_validation"],"stock")
        self.assertFalse(out["write_authorized"])

    def test_observed_remains_rejected(self):
        out=self.analyze()
        self.assertEqual(out["type_order"],"observed-pair-order")
        self.assertTrue(out["both_gpt_crcs_and_tables_match_report"])
        self.assertEqual(out["different_type_entries"],[6,7,8,9])
        self.assertIn("REJECTED: Protected partition 6",out["project_validation"])
        self.assertFalse(out["write_authorized"])
        self.assertNotIn(self.table.guid, json.dumps(out))
        for part in self.table.parts:
            self.assertNotIn(part.guid, json.dumps(out))

    def test_other_order(self):
        self.assertEqual(self.analyze(change(self.table,9,kind=self.stock.parts[8].kind))["type_order"],"unrecognized")

    def test_corruption(self):
        for primary in (True,False):
            blob=build_gpt(self.table,primary)
            for at,what in [(24 if primary else 16408,"header CRC"),(4200 if primary else 214,"array CRC")]:
                damaged=bytearray(blob)
                damaged[at]^=1
                with self.assertRaisesRegex(ValueError,what): g.parse_copy(damaged,primary)
            with self.assertRaisesRegex(ValueError,"Incomplete"):g.parse_copy(blob[:-1],primary)

    def test_real_header_padding(self):
        for primary in (True,False):
            damaged=bytearray(build_gpt(self.table,primary))
            damaged[12600]=1
            with self.assertRaisesRegex(ValueError,"padding"): g.parse_copy(damaged,primary)
            wrong=bytearray(build_gpt(self.table,primary))
            offset=0 if primary else 16384
            struct.pack_into("<I",wrong,offset+80,128)
            struct.pack_into("<I",wrong,offset+16,0)
            struct.pack_into("<I",wrong,offset+16,zlib.crc32(wrong[offset:offset+92]))
            with self.assertRaisesRegex(ValueError,"dimensions"): g.parse_copy(wrong,primary)

    def test_cross_check(self):
        a=build_gpt(self.table,True)
        for b,report,error in [(self.stock,self.table,"copies disagree"),(self.table,self.stock,"inspect differs")]:
            with self.assertRaisesRegex(ValueError,error):
                g.analyze(a,build_gpt(b,False),captured(report),self.boot,self.memory)

    def test_id_and_geometry(self):
        for n,args in [(8,{"guid":self.table.parts[2].guid}),(6,{"first":16000}),(6,{"name":"other"}),
                       (15,{"last":self.table.last-1}),(15,{"kind":self.table.parts[1].kind})]:
            with self.assertRaises(ValueError): self.analyze(change(self.table,n,**args))

    def test_image_mismatch(self):
        self.boot["boot_a"]["bytes"]-=1
        self.boot["vendor_boot_a"]["sha256"]="0"*64
        status=self.analyze()["a_boot_images_compared_to_C35"]
        self.assertEqual(status,dict(boot_a="length differs",init_boot_a="identical",vendor_boot_a="content differs"))

    def test_memory_difference(self):
        self.memory["granted"][-1][1]-=1024*1024
        self.assertFalse(self.analyze()["memory_same_as_diagnostic_snapshot"])

if __name__=="__main__":
    unittest.main(verbosity=2)
