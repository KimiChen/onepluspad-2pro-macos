# Run on the tablet: Sm8750Video fault lines in the last 30 s, kernel log lines, top CPU, UU processes.
date "+%H:%M:%S"
echo "fault_lines_30s=$(/usr/bin/log show --last 30s --style compact --predicate 'process == "kernel" AND eventMessage CONTAINS "V3 fault snapshot"' 2>/dev/null | tail -n +2 | wc -l | tr -d ' ')"
echo "kernel_lines_30s=$(/usr/bin/log show --last 30s --style compact --predicate 'process == "kernel"' 2>/dev/null | tail -n +2 | wc -l | tr -d ' ')"
top -l 2 -s 3 -o cpu -n 6 -stats pid,command,cpu 2>/dev/null | tail -6
uptime
ps -axo pid,%cpu,command | grep -i uuremote | grep -v grep | cut -c1-110
