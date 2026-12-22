#!/bin/bash
# Make a booted pod ready to run protocell at this checkout's commit:
#
#   bash cloud/stage_pod.sh POD_ID
#   POD_TESTS="tests/test_fast.py tests/test_stage8b.py" bash cloud/stage_pod.sh POD_ID     # only these tests there
#
# Gives the pod the current branch and the pod scripts, then runs cloud/setup_pod.sh there. The code comes straight from
# the public origin when it already holds this commit and the pod can read it there (nothing large then leaves this
# box: a slow uplink once spent 31 minutes of a pod's deadline on the bundle, D125); otherwise, or with BUNDLE=1, as a
# git bundle pushed from here. The pod never holds GitHub credentials. Refuses a dirty tree: a run's manifest must name a
# commit that holds its code; refuses a pod whose code is not that commit.
set -euo pipefail
POD=$1
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "refusing: the tree has uncommitted changes" >&2
    exit 1
fi
BRANCH=$(git rev-parse --abbrev-ref HEAD)
CHESS=$HOME/Documents/dev/chess
RP=("$CHESS/.venv/bin/python" "$CHESS/scripts/runpod_pod.py")
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
COMMIT=$(git rev-parse --short "$BRANCH")  # what the pod is given: this checkout may move on while the pod is set up
FULL=$(git rev-parse "$BRANCH")
# Every step's time, and everything the setup says, are kept here: what is shown is only the setup's summary lines, and
# a setup that failed before its first one said nothing (D127).
LOG=${SETUP_LOG_DIR:-$HOME/protocell-runs}/setup-$POD.log
mkdir -p "$(dirname "$LOG")"
step() { echo "$(date -Is) $*" >> "$LOG"; }
step "staging $COMMIT ($BRANCH) on $POD"
"${RP[@]}" ssh "$POD" -- mkdir -p /root/pc
step "the pod answers"
SOURCE=/root/pc/protocell.bundle
# The origin as anyone may read it: only the plain SSH form is turned into a web address (one holding a token is not used).
ORIGIN=$( (git remote get-url origin 2> /dev/null || true) | sed -n -E 's#^git@github\.com:(.*)$#https://github.com/\1#p')
if [ -z "${BUNDLE:-}" ] && [ -n "$ORIGIN" ] && [ "$(timeout 30 git ls-remote origin "refs/heads/$BRANCH" 2> /dev/null | cut -f1)" = "$FULL" ] \
    && timeout 60 "${RP[@]}" ssh "$POD" -- "git ls-remote $ORIGIN refs/heads/$BRANCH 2> /dev/null | grep -q ^$FULL"; then
    SOURCE=$ORIGIN
    step "the code comes from the origin"
    # POD_SPARSE, a file of sparse-checkout patterns in this checkout: the pod then fetches only the tip commit's files
    # that the patterns name (cloud/setup_pod.sh). A stage's last pod needs the code and a few results, not every stage's.
    if [ -n "${POD_SPARSE:-}" ]; then
        "${RP[@]}" push "$POD" "$POD_SPARSE" /root/pc/sparse.txt
        step "only the files $POD_SPARSE names are fetched"
    else
        "${RP[@]}" ssh "$POD" -- rm -f /root/pc/sparse.txt
    fi
else
    step "the origin cannot serve this commit to the pod: making a bundle"
    git bundle create "$STAGE/protocell.bundle" "$BRANCH" 2> /dev/null
    step "pushing the bundle ($(du -h "$STAGE/protocell.bundle" | cut -f1))"
    "${RP[@]}" push "$POD" "$STAGE/protocell.bundle" /root/pc/protocell.bundle
    step "the bundle is on the pod"
fi
for f in setup_pod.sh pod_job.sh; do "${RP[@]}" push "$POD" "cloud/$f" "/root/pc/$f"; done
step "the pod's scripts are on it; its setup starts"
# The setup is given SETUP_LIMIT seconds (it takes three to seven minutes): a pod whose setup hangs is paid for while it
# hangs (D126: two pods spent 46 and 63 minutes in setups that never finished). Its lines are shown as they come, so a
# setup that fails says how far it got.
# shellcheck disable=SC2086  # POD_TESTS is a list of files
timeout "${SETUP_LIMIT:-900}" "${RP[@]}" ssh "$POD" -- bash /root/pc/setup_pod.sh "$SOURCE" "$BRANCH" ${POD_TESTS:-} 2>&1 \
    | tee -a "$LOG" | grep -E --line-buffered '^(code|stack|cpu|tests|cost):' | tee "$STAGE/report.txt"
step "the setup ended"
if ! grep -q "^code:  $COMMIT 0 dirty" "$STAGE/report.txt"; then
    echo "refusing: the pod's code is not $COMMIT" >&2
    exit 1
fi
echo "source: $([ "$SOURCE" = "$ORIGIN" ] && echo "the origin" || echo "a bundle from this box")"
echo "staged $COMMIT on $POD"
