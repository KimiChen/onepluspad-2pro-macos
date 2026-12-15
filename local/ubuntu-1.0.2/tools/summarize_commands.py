#!/usr/bin/env python3
"""Print each command in the mainline installer's commands.jsonl with its result.

Usage: python3 -I summarize_commands.py WORK/commands.jsonl

The installer writes one record when a command starts and one when it ends.
This pairs them and prints time, exit code, duration and a shortened command.
"""
import json
import sys

pending = None
for line in open(sys.argv[1]):
    record = json.loads(line)
    if 'command' in record:
        pending = record
        continue
    command = pending['command'] if pending else ['?']
    text = ' '.join(command) if isinstance(command, list) else str(command)
    text = text.replace('\n', ' ⏎ ')
    if len(text) > 140:
        text = text[:70] + ' … ' + text[-60:]
    time = pending['time'][11:19] if pending else '?'
    print(f"{time}  rc={record.get('returncode')}  {record.get('elapsed_seconds', 0):7.1f}s  {text}")
    pending = None
