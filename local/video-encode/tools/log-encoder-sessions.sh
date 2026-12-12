L=/usr/bin/log
P='(process == "screensharingd" OR process BEGINSWITH "VTEncoder" OR process BEGINSWITH "UURemote") AND (messageType == error OR eventMessage CONTAINS "Encoder" OR eventMessage CONTAINS "VTCompressionSessionCreate" OR eventMessage CONTAINS[c] "codec" OR eventMessage CONTAINS[c] "profile")'
for w in "22:11:00 22:11:36 VNC" "21:49:00 21:50:30 UU"; do
  set -- $w
  echo "===== $3 ($1-$2)"
  $L show --start "2026-12-12 $1" --end "2026-12-12 $2" --style compact --predicate "$P" 2>/dev/null | tail -n +2 \
   | sed -E 's/^[^ ]+ [^ ]+ +[A-Za-z]+ +//; s/\[[0-9]+:[0-9a-f]+\]//; s/0x[0-9a-f]+/#/g; s/\[#:CS\/[A-Z]+\]//; s/peer\[[0-9]+\]\.#//' \
   | cut -c1-190 | grep -v -E 'activating connection|lossless codec|EncodeDisplay|encodedisplay' | sort | uniq -c | sort -rn | head -14
done
