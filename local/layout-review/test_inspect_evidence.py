"""No hardware required. Model an already-authenticated official inspect session."""
import base64
from types import SimpleNamespace
import unittest
import inspect_evidence as read
import test_gpt_evidence as fixtures

class OnlyInspect(unittest.TestCase):
    def setUp(self):
        f=fixtures.EvidenceTests()
        f.setUp()
        raw=("MODEL=OnePlus Pad 2 Pro\nCMDLINE=oplusboot.prjname=24926 androidboot.serialno=FIXTURE "
             "rdinit=/init erhai.installer=1\nSECTOR=4096\nTABLE\n"+fixtures.captured(f.table)+
             "\nMOUNTS\nproc /proc proc rw 0 0\ntmpfs /run tmpfs rw 0 0")
        self.ops=[]
        self.allowed={read.READ_ONLY:"1",read.SIZE:str(4096*124196864),read.READ_TABLE:raw,
                      read.PRIMARY:base64.b64encode(fixtures.build_gpt(f.table,True)).decode(),
                      read.SECONDARY:base64.b64encode(fixtures.build_gpt(f.table,False)).decode()}
        def run(cmd):
            self.ops.append(cmd)
            return self.allowed[cmd]
        self.app=SimpleNamespace(raw=raw,table=f.table,channel=SimpleNamespace(run=run),
             args=SimpleNamespace(action="inspect",serial="FIXTURE",execute=False,erase_android=False),
             apply=False,boot_info=lambda:f.boot,live_memory=lambda:f.memory)

    def test_diagnostic_only(self):
        result=read.check_session(self.app)
        self.assertIn("REJECTED:",result["project_validation"])
        self.assertFalse(result["write_authorized"])
        self.assertEqual(self.ops,[read.READ_ONLY,read.SIZE,read.PRIMARY,read.SECONDARY,read.READ_TABLE,read.READ_ONLY])

    def test_identity_gates(self):
        for obj,field,value in ((self.app,"apply",True),(self.app.args,"action","install"),(self.app.args,"execute",True),
                                (self.app.args,"erase_android",True),(self.app.args,"serial","OTHER"),
                                (self.app,"raw",self.app.raw+"\n/dev/sda15 /data ext4 rw 0 0")):
            prior=getattr(obj,field)
            setattr(obj,field,value)
            with self.assertRaises(ValueError):read.check_session(self.app)
            setattr(obj,field,prior)
            self.assertEqual(self.ops,[])

    def test_observed_pstore(self):
        self.app.raw+="\nnone /sys/fs/pstore pstore rw,nosuid,nodev,noexec 0 0"
        self.allowed[read.READ_TABLE]=self.app.raw
        self.assertIn("REJECTED",read.check_session(self.app)["project_validation"])

    def test_mounts(self):
        for text in ["/dev/root / ext4 rw 0 0","UUID=OTHER /data ext4 rw 0 0",
                     "proc /proc proc ro 0 0","tmpfs /unknown tmpfs ro 0 0","none /data pstore ro 0 0","none /sys/fs/pstore ext4 ro 0 0","bad"]:
            old=self.app.raw
            self.app.raw+="\n"+text
            with self.assertRaisesRegex(ValueError,"mounted storage"):read.check_session(self.app)
            self.app.raw=old
            self.assertEqual(self.ops,[])

    def test_no_boot_collection_on_hidden_differences(self):
        stock=fixtures.distinct(fixtures.stock_table())
        for n,args in ((9,dict(kind=stock.parts[8].kind)),(15,dict(last=stock.last-1))):
            original=self.app.table
            raw=self.app.raw
            altered=fixtures.change(original,n,**args)
            self.app.raw=raw.replace(fixtures.captured(original),fixtures.captured(altered))
            self.app.table=altered
            self.allowed[read.PRIMARY]=base64.b64encode(fixtures.build_gpt(altered,True)).decode()
            self.allowed[read.SECONDARY]=base64.b64encode(fixtures.build_gpt(altered,False)).decode()
            self.app.boot_info=lambda:self.fail("unexpected hash read")
            self.app.live_memory=lambda:self.fail("unexpected memory read")
            with self.assertRaisesRegex(ValueError,"type order|userdata"):read.check_session(self.app)
            self.app.table=original
            self.app.raw=raw

    def test_readonly_gate(self):
        self.allowed[read.READ_ONLY]="0"
        with self.assertRaisesRegex(ValueError,"not read-only"):read.check_session(self.app)
        self.assertEqual(self.ops,[read.READ_ONLY])

    def test_recheck(self):
        self.allowed[read.READ_TABLE]=self.app.raw+"\n/dev/sda15 /data ext4 ro 0 0"
        with self.assertRaisesRegex(ValueError,"mounted storage"):read.check_session(self.app)

if __name__=="__main__":
    unittest.main(verbosity=2)
