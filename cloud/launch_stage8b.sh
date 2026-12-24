#!/bin/bash
# Launch a CPU pod and make stage 8b runs on it, one after another, on the compiled life (docs/prereg/stage8b.md):
# launch at the owner's confirmed ceiling, wait for SSH, ask the host its speed, stage this commit, start the runs under
# the job guard, start the pull campaign. Started detached, so it does not depend on the session that started it:
#
#   setsid nohup bash cloud/launch_stage8b.sh TAG HOURS MAX_RATE PHASE:REPLICATE [PHASE:REPLICATE ...] \
#       > ~/protocell-runs/launch-TAG.log 2>&1 < /dev/null &
#   e.g. TAG protocell-s8b-1, HOURS 3.6, MAX_RATE 0.56, runs extend:1 fresh:1 fresh:6
#
# The pod's deadline (HOURS from the launch) and the sweeper cap everything if any step fails; a failed step after the
# launch terminates the pod. The owner confirms the flavour, MAX_RATE, HOURS and the worst cost first. Steps that ask
# RunPod's API are tried again when refused: its rate limit is shared with every other pod's polling.
set -u
TAG=$1
HOURS=$2
MAX_RATE=$3
shift 3
RUNS=("$@")
PULL_WAIT=${PULL_WAIT:-3600}
WORKERS=${WORKERS:-16}
VCPU=${VCPU:-16}
FLAVOR=${FLAVOR:-cpu5c}
SLOWEST=${SLOWEST:-0.6}  # the speed gate's seconds: this box takes about 0.24
STAGE=${STAGE:-stage8b}  # the stage's module: stage8b, or a later stage with the same phases (stage8c)
POD_TESTS=${POD_TESTS:-tests/test_fast.py tests/test_fastcheck.py tests/test_stage8b.py}
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO" || exit 1
CHESS=$HOME/Documents/dev/chess
RP=("$CHESS/.venv/bin/python" "$CHESS/scripts/runpod_pod.py")
PY=${PY:-$REPO/.venv/bin/python}  # a worktree without its own environment names the main checkout's
say() { echo "$(date -Is) $*"; }
try() {
    for i in 1 2 3 4 5; do
        "$@" && return 0
        say "retry $i: $*"
        sleep $((40 + RANDOM % 30))
    done
    return 1
}

names=()
for run in "${RUNS[@]}"; do
    # a stage with a rule of its own for its runs' names (stage 10b's run_name) uses it; a run it names "" leaves no champion
    name=$("$PY" -c "import experiments.$STAGE as s; r = '$run'; print(s.run_name(r) if hasattr(s, 'run_name') else (lambda p, k: f'{p}/{s.MODE}-{s.seed_for(p, int(k))}')(*r.split(':')))") || exit 1
    [ -n "$name" ] && names+=("$name")
done
say "launch $TAG: $STAGE ${RUNS[*]} -> ${names[*]}; ${HOURS} h cap at most \$${MAX_RATE}/h"
out=$("$PY" cloud/cpu_pod.py launch --tag "$TAG" --flavor "$FLAVOR" --vcpu "$VCPU" --hours "$HOURS" --max-rate "$MAX_RATE" --yes 2>&1)
echo "$out"
POD=$(echo "$out" | sed -n 's/^launched \([a-z0-9]*\) .*/\1/p')
if [ -z "$POD" ]; then
    say "no pod launched; stopping"
    exit 1
fi
fail() {
    say "FAILED: $*; terminating $POD"
    try "${RP[@]}" terminate "$POD" || say "TERMINATE FAILED for $POD: its deadline and the sweeper remain; terminate it by hand"
    notify-send -u critical "protocell $TAG" "launch failed: $*" 2> /dev/null || true
    exit 1
}
# From here the pod is paid for. Everything up to the job's start must fit in STAGE_BUDGET seconds (default 1200; it
# takes five to eight minutes): a pod that cannot be reached or staged in that time is terminated, not waited for
# (D126: untimed waits and five staging tries once kept two pods for 46 and 63 minutes that never ran anything).
T0=$(date +%s)
left() { echo $(( ${STAGE_BUDGET:-1200} - ($(date +%s) - T0) )); }
"${RP[@]}" wait-ssh "$POD" --timeout 420 || "${RP[@]}" wait-ssh "$POD" --timeout 240 || fail "no SSH"
try "${RP[@]}" ssh "$POD" -- mkdir -p /root/pc || fail "no folder for the scripts"
try "${RP[@]}" push "$POD" cloud/speed_gate.py /root/pc/speed_gate.py || fail "pushing the speed gate"
speed=$("${RP[@]}" ssh "$POD" -- python3 /root/pc/speed_gate.py 2> /dev/null | tail -1)
say "the host's speed gate: ${speed:-none} s (this box about 0.24; at most $SLOWEST)"
if ! awk -v t="${speed:-99}" -v most="$SLOWEST" 'BEGIN { exit !(t + 0 > 0 && t + 0 <= most) }'; then
    # HOLD_SLOW: keep a slow host's pod for the caller to terminate once its next try is placed, so that the next try
    # cannot land on the same machine (stage 10b's pilot met one slow host five times running: freed, it was chosen again).
    # The pod's own deadline and the sweeper still cap it.
    if [ -n "${HOLD_SLOW:-}" ] && [ -n "$speed" ]; then
        say "HELD $POD: a slow host (${speed} s), kept for the caller to terminate"
        exit 3
    fi
    fail "a slow host (${speed:-no answer} s)"
fi
stage() {  # $1: the seconds it may take
    staged=$(POD_TESTS="$POD_TESTS" SETUP_LIMIT="$1" timeout "$1" bash cloud/stage_pod.sh "$POD" 2>&1)
    local status=$?
    echo "$staged"
    return $status
}
# Staging is tried at most STAGE_TRIES times (default 2), each within what is left of the budget.
ok=0
for i in $(seq 1 "${STAGE_TRIES:-2}"); do
    [ "$(left)" -lt 180 ] && break
    if stage "$(left)"; then ok=1; break; fi
    say "staging try $i failed with $(left) s of the budget left"
    sleep 20
done
[ "$ok" = 1 ] || fail "staging"
# Staging prints the pod's tests' last line and does not fail on it: read it here, and run nothing on a pod whose tests did not pass.
echo "$staged" | grep -E '^tests: ' | grep -q ' passed' || fail "the pod's tests did not pass"
if echo "$staged" | grep -E '^tests: ' | grep -q -E 'failed|error'; then fail "the pod's tests failed"; fi
# Start the job detached on the pod; the local ssh is cut after 30 s (the job is setsid and nohup there, so it lives on).
timeout 30 "${RP[@]}" ssh "$POD" -- "cd /root/protocell && STAGE=$STAGE LOG_TAG=$TAG ${CHUNK:+CHUNK=$CHUNK }${STAGE8B_EXTRA:+STAGE8B_EXTRA='$STAGE8B_EXTRA' }nohup setsid bash /root/pc/pod_job.sh /root/protocell/pc-job $PULL_WAIT -- bash /root/protocell/cloud/run_stage8b.sh $WORKERS ${RUNS[*]} > /dev/null 2>&1 < /dev/null &" > /dev/null 2>&1
sleep 25
try "${RP[@]}" ssh "$POD" -- "grep -q 'job start' /root/protocell/pc-job/lifecycle.log" || fail "the job did not start"
say "job started on $POD"
# The campaign pulls the stage's whole data folder (its phase is "."), and looks for each run under its own phase's folder.
# EXPERIMENT: the data's folder under docs/data/ when it is not the stage's module's name (stage 10b's test writes stage10b's)
EXPERIMENT=${EXPERIMENT:-$STAGE} PULL_EVERY=${PULL_EVERY:-180} setsid nohup bash cloud/campaign.sh "$POD" . "${names[@]}" > /dev/null 2>&1 < /dev/null &
say "campaign started for $POD (log ~/protocell-runs/campaign-${EXPERIMENT:-$STAGE}-.-$POD.log)"
