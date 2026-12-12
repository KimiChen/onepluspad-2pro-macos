L=/usr/bin/log
echo "== VNC high-perf: full property errors"
$L show --start "2026-12-12 22:11:07" --end "2026-12-12 22:11:30" --style compact --predicate 'process BEGINSWITH "VTEncoder" AND eventMessage CONTAINS "SetProperty"' 2>/dev/null | tail -n +2 | sed -E 's/^.*SetProperty: \(encoder 0x[0-9a-f]+\) //' | sort | uniq -c
echo "== VNC high-perf: CreateInstance full"
$L show --start "2026-12-12 22:11:07" --end "2026-12-12 22:11:09" --style compact --predicate 'process BEGINSWITH "VTEncoder" AND eventMessage CONTAINS "CreateInstance"' 2>/dev/null | tail -n +2 | head -1 | sed -E 's/guest UUID [^,]*, //; s/^.*CreateInstanceWithSpecification: //'
echo "== VNC realtime encoder messages"
$L show --start "2026-12-12 22:11:07" --end "2026-12-12 22:11:12" --style compact --predicate 'process BEGINSWITH "VTEncoder" AND (eventMessage CONTAINS "VCPRealtime" OR eventMessage CONTAINS "real codec" OR eventMessage CONTAINS "busy")' 2>/dev/null | tail -n +2 | sed -E 's/^2026-12-12 //; s/\[[0-9]+:[0-9a-f]+\]//' | cut -c1-220 | head -4
echo "== UU: property errors and session starts 22:08:05-22:08:15"
$L show --start "2026-12-12 22:08:05" --end "2026-12-12 22:08:15" --style compact --predicate 'process BEGINSWITH "VTEncoder" AND (eventMessage CONTAINS "SetProperty" OR eventMessage CONTAINS "StartSession" OR eventMessage CONTAINS "CreateInstance")' 2>/dev/null | tail -n +2 | sed -E 's/^.*>>>> //; s/0x[0-9a-f]+/#/g; s/guest UUID [^,]*, //' | sort | uniq -c
echo "== UU: kernel encode session params 22:08:05-22:08:15"
$L show --start "2026-12-12 22:08:05" --end "2026-12-12 22:08:15" --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "Sm8750Video" AND NOT eventMessage CONTAINS "V3 fault"' 2>/dev/null | tail -n +2 | sed -E 's/^[^)]*\) //' | grep -i -E "enc|session|width|height|fps|bitrate|profile|level|open|owner" | cut -c1-200 | sort | uniq -c | sort -rn | head -15
echo "== app versions"
for a in /Applications/UURemote.app; do defaults read "$a/Contents/Info" CFBundleShortVersionString 2>/dev/null; defaults read "$a/Contents/Info" CFBundleVersion 2>/dev/null; done
sw_vers; ioreg -p IODeviceTree -n chosen -r -l | grep system-firmware-version
system_profiler SPDisplaysDataType 2>/dev/null | grep -E "Resolution|UI Looks like|Refresh" | head -4
