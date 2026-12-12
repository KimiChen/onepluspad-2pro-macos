# Run on the tablet: every ~15 s print fault lines in the last 15 s and CPU of key processes, for ~15 min.
end=$(( $(date +%s) + 900 ))
while [ $(date +%s) -lt $end ]; do
  f=$(/usr/bin/log show --last 15s --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "V3 fault snapshot"' 2>/dev/null | tail -n +2 | wc -l | tr -d ' ')
  c=$(top -l 2 -s 2 -stats pid,command,cpu 2>/dev/null | awk '/^PID/{n++} n==2 && ($2=="WindowServer"||$2=="kernel_task"||$2=="screensharingd"||$2=="replayd"||$2=="UURemoteServer"){printf "%s=%s ", $2, $3}')
  s=$(netstat -an -p tcp 2>/dev/null | grep -c '\.5900 .*ESTABLISHED')
  echo "$(date +%H:%M:%S) faults15s=$f vnc_conns=$s $c"
  sleep 8
done
