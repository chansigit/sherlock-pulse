#!/bin/bash
# Show whether the schedule is on, the next run, the newest sample, and whether GitHub has it.
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if ! table=$(scrontab -l 2>&1) && [[ "$table" != *"no crontab for"* ]]; then echo "Schedule:  unknown ($table)"
elif ! grep -q '^# BEGIN sherlock-pulse$' <<< "$table"; then echo "Schedule:  stopped"
elif grep -q '^#DISABLED.*sherlock-pulse' <<< "$table"; then echo "Schedule:  disabled by Slurm (run start.sh to turn it back on)"
else echo "Schedule:  running, every 15 minutes"; fi

jobs=$(squeue --me -h -n sherlock-pulse -o "%i %T, start %S (%r)" 2>&1)
echo "Job:       ${jobs:-none queued}"

if [ -s data/busy.csv ]; then
    t=$(tail -n 1 data/busy.csv | cut -d, -f1)
    echo "Sample:    $(date -d "$t" '+%b %d %H:%M:%S %Z'), $(( ($(date +%s) - $(date -d "$t" +%s)) / 60 )) min ago, $(( $(wc -l < data/busy.csv) - 1 )) in total"
else echo "Sample:    none yet"; fi

if [ -d data/.git ]; then
    if ! remote=$(GIT_TERMINAL_PROMPT=0 git -C data ls-remote origin refs/heads/data 2>&1); then echo "GitHub:    cannot reach it"
    elif [ "${remote%%[[:space:]]*}" = "$(git -C data rev-parse HEAD)" ] && git -C data diff --quiet HEAD -- busy.csv; then echo "GitHub:    up to date"
    else echo "GitHub:    behind; the next publish.sh run will catch up"; fi
else echo "GitHub:    not set up"; fi

if [ -s data/publish.log ]; then echo "Log:       data/publish.log (last lines)"; tail -n 5 data/publish.log | sed 's/^/  /'; else echo "Log:       no messages"; fi
