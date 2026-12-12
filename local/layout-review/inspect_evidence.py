"""Evidence only, for a pre-existing, authenticated v0.8.1 inspect session.
There is no boot, slot selection, installation, device write, or command line entry point here.
"""
import base64
import re
from gpt_evidence import BLOCK, SECTORS, layout, verify, analyze

READ_ONLY="blockdev --getro /dev/sda"
SIZE="blockdev --getsize64 /dev/sda"
PRIMARY="dd if=/dev/sda bs=4096 skip=1 count=5 status=none | base64"
SECONDARY="dd if=/dev/sda bs=4096 skip=124196859 count=5 status=none | base64"
READ_TABLE="installer-device inspect"

def decode(raw):
    return base64.b64decode("".join(raw.split()),validate=True)

def check_session(app):
    # Installer.wait_ram_session stores raw and table only after its board, target,
    # RDINIT, serial and mounts checks. Do not change its validate() result.
    verify(app.args.action=="inspect" and app.apply is False and app.args.execute is False
           and app.args.erase_android is False, "Only a non-writing inspection is allowed")
    verify(app.raw and app.table and app.channel is not None, "No verified RAM inspection")
    def checked(text):
        verify(text.count("\nMOUNTS\n")==1, "Missing mount record")
        head,mounts=text.split("\nMOUNTS\n")
        verify("MODEL=OnePlus Pad 2 Pro" in head.splitlines() and "SECTOR=4096" in head.splitlines(),
               "Unexpected model or sector size")
        cmdline=re.findall(r"^CMDLINE=(.+)$",head,re.M)
        verify(len(cmdline)==1 and len(app.args.serial)>0, "Missing RAM identity")
        words=cmdline[0].split()
        verify({"oplusboot.prjname="+layout.CFG["project_id"],"rdinit=/init","erhai.installer=1"}<=set(words)
               and any(prefix+app.args.serial in words for prefix in ("oplusboot.serialno=","androidboot.serialno=")),
               "Wrong device or RAM environment")
        allowed={("rootfs","/","rootfs"),("rootfs","/","ramfs"),("rootfs","/","tmpfs"),
                 ("proc","/proc","proc"),("sysfs","/sys","sysfs"),("tmpfs","/run","tmpfs"),
                 ("pstore","/sys/fs/pstore","pstore"),("none","/sys/fs/pstore","pstore"),
                 ("configfs","/sys/kernel/config","configfs"),
                 ("devtmpfs","/dev","devtmpfs")}
        seen=set()
        for line in mounts.strip().splitlines():
            cols=line.split()
            verify(len(cols)==6 and tuple(cols[:3]) in allowed and cols[1] not in seen
                   and cols[-2:]==["0","0"],"Unconfirmed or mounted storage")
            seen.add(cols[1])
        verify({"/proc","/run"}<=seen,"Missing RAM mounts")
        verify(layout.parse(text)==app.table, "Inspection changed during capture")
    checked(app.raw)
    verify(layout.CFG["disk"]=="/dev/sda" and app.table.sectors==SECTORS and app.table.last==SECTORS-6
           and len(app.table.parts)==15, "Not this device's original geometry")
    try:
        verify(layout.validate(app.table)=="stock", "Not stock")
    except ValueError as error:
        if str(error)!="Protected partition 6 differs from the supported layout":
            raise
    run=app.channel.run
    verify(run(READ_ONLY)=="1", "Disk is not read-only")
    verify(run(SIZE)==str(SECTORS*BLOCK), "Disk length mismatch")
    primary,secondary=decode(run(PRIMARY)),decode(run(SECONDARY))
    from gpt_evidence import compare_tables,reference_data
    result=compare_tables(primary,secondary,app.raw)
    verify(result["type_order"] in ("project-stock","observed-pair-order"),"Unexpected type order")
    reference_data()
    checks=app.boot_info()
    memory=app.live_memory()
    checked(run(READ_TABLE))
    verify(run(READ_ONLY)=="1","Lost disk read-only state")
    return analyze(primary,secondary,app.raw,checks,memory)
