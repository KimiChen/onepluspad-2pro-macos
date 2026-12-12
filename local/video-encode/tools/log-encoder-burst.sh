L=/usr/bin/log
norm() { sed -E 's/^2026-12-12 //; s/\[[0-9]+:[0-9a-f]+\]//; s/0x[0-9a-f]+/#/g; s/guest UUID <private>, //' | cut -c1-210; }
echo "===== UU reconnect 22:07:55-22:08:40: encoder create/start"
$L show --start "2026-12-12 22:07:55" --end "2026-12-12 22:08:40" --style compact --predicate '(process BEGINSWITH "VTEncoder" OR process == "UURemoteServer") AND (eventMessage CONTAINS "StartSession" OR eventMessage CONTAINS "CreateInstance" OR eventMessage CONTAINS "VTCompressionSessionCreate" OR eventMessage CONTAINS "requires hardware")' 2>/dev/null | tail -n +2 | norm | head -20
echo "===== 22:23:20-22:24:50: who used the encoder"
$L show --start "2026-12-12 22:23:20" --end "2026-12-12 22:24:50" --style compact --predicate '(process == "screensharingd" OR process BEGINSWITH "VTEncoder" OR process BEGINSWITH "UURemote") AND (eventMessage CONTAINS "CreateInstance" OR eventMessage CONTAINS "VTCompressionSessionCreate" OR eventMessage CONTAINS "StartSession" OR eventMessage CONTAINS[c] "codec now" OR eventMessage CONTAINS "No real codec" OR eventMessage CONTAINS "encoding profile")' 2>/dev/null | tail -n +2 | norm | sed -E 's/^[0-9:.]+ +[A-Za-z]+ +//' | sort | uniq -c | sort -rn | head -12
echo "===== fault lines per 10s 22:23:00-22:25:00"
$L show --start "2026-12-12 22:23:00" --end "2026-12-12 22:25:00" --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "V3 fault snapshot"' 2>/dev/null | awk 'NR>1{print substr($2,1,7)"0"}' | uniq -c
echo "===== screensharingd connection events 22:22:30-22:25:00"
$L show --start "2026-12-12 22:22:30" --end "2026-12-12 22:25:00" --style compact --predicate 'process == "screensharingd" AND (eventMessage CONTAINS[c] "connect" OR eventMessage CONTAINS "received RFB Encodings" OR eventMessage CONTAINS[c] "high performance")' 2>/dev/null | tail -n +2 | norm | head -12
