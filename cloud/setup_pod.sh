#!/bin/bash
# Prepare a fresh CPU pod (runpod/base:1.4.1-ubuntu2404) to run protocell:
#
#   bash setup_pod.sh /root/pc/protocell.bundle BRANCH [TEST_FILE ...]
#
# Clones the code from a git bundle pushed from this box, or from the public origin's address given in the bundle's
# place (cloud/stage_pod.sh chooses; the pod never holds GitHub credentials), installs the
# pinned numerical stack, runs the test suite (the platform-pinned hash test skips here, saying why), and prints the
# stack and the CPU quota it ended up on. With test files named, only those are run (a stage on the compiled life
# names its own: the whole suite is a quarter of an hour of a pod).
set -euo pipefail
# An SSH session does not inherit the container's environment, so adopt pid 1's (RunPod's RUNPOD_* among it).
while IFS= read -r -d '' kv; do export "$kv"; done < /proc/1/environ
BUNDLE=${1:?bundle}
BRANCH=${2:?branch}
shift 2
TESTS="$*"  # none: the whole suite
at() { echo "$(date -Is) setup: $*"; }  # each step's time, for the staging log on the box that launched the pod
cd /root
rm -rf protocell
at "cloning $BRANCH"
if [ -s /root/pc/sparse.txt ] && [[ $BUNDLE == https://* ]]; then
    # Only the tip commit, and of its files only those the patterns name (cloud/stage_pod.sh's POD_SPARSE): a few MB. The
    # whole history with every stage's results is some 320 MB, and a pod's download of it was cut off after eight
    # minutes (D129). The checkout is clean to git and names the same commit.
    ok=0
    for i in 1 2 3; do
        rm -rf protocell
        if timeout 180 git -c http.version=HTTP/1.1 clone -q --depth 1 --filter=blob:none --no-checkout -b "$BRANCH" "$BUNDLE" protocell \
            && git -C protocell sparse-checkout init --no-cone && cp /root/pc/sparse.txt protocell/.git/info/sparse-checkout \
            && timeout 300 git -C protocell -c http.version=HTTP/1.1 checkout -q "$BRANCH"; then
            ok=1
            break
        fi
        at "the clone failed on try $i"
        sleep 10
    done
    [ "$ok" = 1 ] || exit 1
    cd protocell
    at "cloned the files the patterns name: $(du -sh .git | cut -f1) fetched, $(find . -path ./.git -prune -o -type f -print | wc -l) files"
else
    git clone -q -b "$BRANCH" "$BUNDLE" protocell
    cd protocell
    at "cloned"
fi
if ! python3 -m pip --version > /dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get -qq update
    DEBIAN_FRONTEND=noninteractive apt-get -qq install -y python3-pip > /dev/null
fi
command -v rsync > /dev/null || { DEBIAN_FRONTEND=noninteractive apt-get -qq update; DEBIAN_FRONTEND=noninteractive apt-get -qq install -y rsync > /dev/null; }
# The same numpy as this box's runs (2.4.6), and the Numba this box checked the compiled life with (protocell/fast.py);
# Ubuntu 24.04 marks its Python as externally managed.
at "installing the numerical stack"
python3 -m pip install -q --break-system-packages "numpy==2.4.6" "threadpoolctl==3.7.0" "pytest==8.4.2" "numba==0.68.1" "llvmlite==0.50.0"
python3 -m pip install -q --break-system-packages --no-deps -e .
at "installed; the tests start"
quota=$(cat /sys/fs/cgroup/cpu.max 2> /dev/null || echo "$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us) $(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us)")
echo "code:  $(git rev-parse --short HEAD) $(git status --porcelain --untracked-files=no | wc -l) dirty"
echo "stack: $(python3 -c 'import protocell, sys, numpy, numba; print(sys.version.split()[0], "numpy", numpy.__version__, "numba", numba.__version__)')"
echo "cpu:   $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)  quota '$quota'  RUNPOD_CPU_COUNT=${RUNPOD_CPU_COUNT:-?}"
# shellcheck disable=SC2086  # the test files are separate words
echo "tests: $(python3 -W error::RuntimeWarning -m pytest -q $TESTS 2>&1 | tail -1)"
echo "cost:  $(python3 -W error::RuntimeWarning -c "import protocell; from experiments.stage1_budget import cost; r = cost(48); print(round(r['us_per_tick']), 'us a tick for 48 cells')")"
