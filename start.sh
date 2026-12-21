#!/bin/bash
# Start (or update) the scheduled job: publish.sh every 15 minutes in the service partition.
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
[ -d "$here/data/.git" ] || { echo "Run the first-time setup in README.md first." >&2; exit 1; }
gitdir=$(dirname "$(command -v git)")
case "$(git --version)" in *" 1."*) echo "git is too old; run: module load system git" >&2; exit 1;; esac

# Keep any other scrontab entries. Stop if the current table cannot be read, rather than overwrite it.
if ! table=$(scrontab -l 2>&1); then
    case "$table" in *"no crontab for"*) table= ;; *) echo "cannot read scrontab: $table" >&2; exit 1 ;; esac
fi
{
    sed '/^# BEGIN sherlock-pulse$/,/^# END sherlock-pulse$/d' <<< "$table" | sed '/./,$!d'
    cat <<END
# BEGIN sherlock-pulse
#SCRON -p service
#SCRON -c 1
#SCRON --mem=512M
#SCRON -t 00:05:00
#SCRON --job-name=sherlock-pulse
#SCRON --dependency=singleton
#SCRON --open-mode=append
#SCRON -o $here/data/publish.log
*/15 * * * * PATH=$gitdir:/usr/bin:/bin /bin/bash $here/publish.sh
# END sherlock-pulse
END
} | scrontab -
echo "Started: one sample every 15 minutes. Check with status.sh, end with stop.sh."
