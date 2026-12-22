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
"${RP[@]}" ssh "$POD" -- mkdir -p /root/pc
SOURCE=/root/pc/protocell.bundle
# The origin as anyone may read it: only the plain SSH form is turned into a web address (one holding a token is not used).
ORIGIN=$(git remote get-url origin 2> /dev/null | sed -n -E 's#^git@github\.com:(.*)$#https://github.com/\1#p')
if [ -z "${BUNDLE:-}" ] && [ -n "$ORIGIN" ] && [ "$(git ls-remote origin "refs/heads/$BRANCH" 2> /dev/null | cut -f1)" = "$FULL" ] \
    && "${RP[@]}" ssh "$POD" -- "git ls-remote $ORIGIN refs/heads/$BRANCH 2> /dev/null | grep -q ^$FULL"; then
    SOURCE=$ORIGIN
else
    git bundle create "$STAGE/protocell.bundle" "$BRANCH" 2> /dev/null
    "${RP[@]}" push "$POD" "$STAGE/protocell.bundle" /root/pc/protocell.bundle
fi
for f in setup_pod.sh pod_job.sh; do "${RP[@]}" push "$POD" "cloud/$f" "/root/pc/$f"; done
# shellcheck disable=SC2086  # POD_TESTS is a list of files
report=$("${RP[@]}" ssh "$POD" -- bash /root/pc/setup_pod.sh "$SOURCE" "$BRANCH" ${POD_TESTS:-} 2>&1 | grep -E '^(code|stack|cpu|tests|cost):')
echo "$report"
if ! echo "$report" | grep -q "^code:  $COMMIT 0 dirty"; then
    echo "refusing: the pod's code is not $COMMIT" >&2
    exit 1
fi
echo "source: $([ "$SOURCE" = "$ORIGIN" ] && echo "the origin" || echo "a bundle from this box")"
echo "staged $COMMIT on $POD"
