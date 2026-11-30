#!/bin/bash
# Stage 8b's runs on a pod, one after another, each with every worker and its own log; exits non-zero if any failed:
#
#   bash cloud/run_stage8b.sh WORKERS PHASE:REPLICATE [PHASE:REPLICATE ...]
#   bash cloud/run_stage8b.sh 16 extend:1 fresh:1 fresh:6
#
# One after another, so a pod that reaches its deadline leaves one run unfinished and not three (a run checkpoints
# every generation and the same command carries it on). CHUNK, when set, is the genomes in a job. Started under
# cloud/pod_job.sh, which marks DONE when this returns, waits for this box to pull, then deletes the pod.
set -u
cd "${PROTOCELL_ROOT:-/root/protocell}" || exit 1
WORKERS=$1
shift
STAGE=${STAGE:-stage8b}  # the stage's module: stage8b, or a later stage with the same phases (stage8c)
mkdir -p logs
status=0
for run in "$@"; do
    # PHASE:REPLICATE (stages 8b to 8e), PHASE:WIRING:REPLICATE[:VARIANT] (stage 10b), or PHASE alone (stage 10b's step probe)
    IFS=: read -r -a part <<< "$run"
    case ${#part[@]} in
        1) args=(--phase "${part[0]}") ;;
        2) args=(--phase "${part[0]}" --replicate "${part[1]}") ;;
        3) args=(--phase "${part[0]}" --wiring "${part[1]}" --replicate "${part[2]}") ;;
        4) args=(--phase "${part[0]}" --wiring "${part[1]}" --replicate "${part[2]}" --variant "${part[3]}") ;;
        *) echo "a run is PHASE, PHASE:REPLICATE, PHASE:WIRING:REPLICATE or PHASE:WIRING:REPLICATE:VARIANT, not $run" >&2; status=1; continue ;;
    esac
    # shellcheck disable=SC2086  # the chunk and any extra arguments are separate words when set
    "${PYTHON:-python3}" -W error::RuntimeWarning -m "experiments.$STAGE" "${args[@]}" --workers "$WORKERS" \
        ${CHUNK:+--chunk $CHUNK} ${STAGE8B_EXTRA:-} > "logs/${LOG_TAG:+$LOG_TAG-}$STAGE-${run//:/-}.log" 2>&1 || status=1
done
exit $status
