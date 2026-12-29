#!/bin/bash
# Take one sample, redraw the chart, and publish both to the `data` branch.
# data/ must be its own git repository on branch `data` with an `origin` remote.
# The branch is one commit, amended each time and dated with the actual sample time, so the repo does not grow.
set -euo pipefail
export HOME=~ GIT_TERMINAL_PROMPT=0  # scheduled jobs start without HOME, which git needs to find its login
cd "$(dirname "$(readlink -f "$0")")"
[ -d data/.git ] || { echo "data/ is not a git repository; not publishing" >&2; exit 1; }
# Runs may overlap (scheduled + manual, any node): every run records its own sample, then they take turns publishing.
/usr/bin/python3 collect.py
exec 9>data/.publish.lock  # released by the kernel when this process exits, even if it is killed
flock -w 120 9 || { echo "sample saved, but another publish is stuck; the next run will publish it" >&2; exit 1; }
rm -f data/.git/index.lock  # we hold the lock, so this can only be left over from a killed run
/usr/bin/python3 plot.py
cd data
amend=()
if git rev-parse -q --verify HEAD >/dev/null; then
    amend=(--amend)
    # never replace published history with a shorter file
    if [ "$(git show HEAD:busy.csv | wc -l)" -gt "$(wc -l < busy.csv)" ]; then
        echo "busy.csv is shorter than the committed copy; not publishing" >&2; exit 1
    fi
fi
t=$(tail -n 1 busy.csv | cut -d, -f1)
git add busy.csv recent.svg
GIT_COMMITTER_DATE="$t" git commit -q "${amend[@]+"${amend[@]}"}" --date="$t" -m "Sample at $t"
git push -q --force-with-lease origin HEAD:data
git -c gc.auto=200 -c gc.autoDetach=false gc -q --auto --prune=now  # only every 50 runs or so
