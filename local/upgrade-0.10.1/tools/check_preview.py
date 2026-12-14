# Check an update preview log against the new bundle's install.json:
# back in fastboot with no writes, installed/candidate versions, matching system disk identity,
# and no erase / partition table / macos partition step in the plan.
# Usage: python3 -I check_preview.py preview.log /path/to/bundle/install.json
import json, re, sys
log = open(sys.argv[1]).read(); man = json.load(open(sys.argv[2]))
inst = json.loads(re.search(r"^Installed VERSION: (\{.*\})$", log, re.M).group(1))
cand = re.search(r"^Candidate VERSION: (\S+)$", log, re.M).group(1)
print("1 ends in fastboot, no writes:", log.rstrip().endswith("Returned to fastboot without issuing storage write commands."))
print("2 installed version:", inst["version"], "| candidate:", cand, "| manifest:", man["version"])
for k in ("disk_bytes", "root_code_sha256", "root_inputs_sha256"):
    print(f"3 {k}: installed == install.json -> {inst[k] == man[k]}")
plan = [l for l in log.splitlines() if l.startswith("PLAN")]
bad = [l for l in plan if re.search(r"erase|sgdisk|gpt|parted|wipe|mkfs|/dev/sda18|partlabel/macos\b|flash", l, re.I) and "when boot_a" not in l]
devs = sorted(set(re.findall(r"/dev/\S+", "\n".join(plan))))
print("4 PLAN lines:", len(plan), "| suspicious:", bad or "none", "| devices named:", devs)
hostcmds = [l for l in log.splitlines() if l.startswith("HOST")]
print("  host fastboot commands:", [l.split(" ", 3)[3] if len(l.split()) > 3 else l for l in hostcmds])
