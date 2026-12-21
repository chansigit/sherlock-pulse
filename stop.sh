#!/bin/bash
# Stop the scheduled job. Collected data, published data and other scrontab entries stay as they are.
set -euo pipefail
if ! table=$(scrontab -l 2>&1); then
    case "$table" in *"no crontab for"*) echo "Already stopped."; exit 0 ;; *) echo "cannot read scrontab: $table" >&2; exit 1 ;; esac
fi
grep -q '^# BEGIN sherlock-pulse$' <<< "$table" || { echo "Already stopped."; exit 0; }
rest=$(sed '/^# BEGIN sherlock-pulse$/,/^# END sherlock-pulse$/d' <<< "$table")
if [[ "$rest" =~ [^[:space:]] ]]; then scrontab - <<< "$rest"; else scrontab -r; fi
echo "Stopped."
