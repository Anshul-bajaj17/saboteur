#!/bin/bash
# Make build/base/<subject>: the copy every scratch copy is made from (tools/run_host.py, tools/run_target.sh).
#   tools/prepare_base.sh <subject> [host|target|equiv]...   (default: host)
# The copy is subjects/untouched/<subject> less the planted defects (tests/mutations/ and the mutation-test
# runner: the harness never needs them), made a git checkout (some of the subject's scripts ask git who they are),
# and built. foresight's build/data is a link to build/foresight-data, unpacked by the cut's own
# tools/unpack_build_data.py from build/foresight-build-data.tar.xz, the release asset of the public cut (decision
# 2; its sha256 is checked against the cut's tests/data/build-data-archive.sha256). Everything runs under nice -n 19.
set -eu
cd "$(dirname "$0")/.."
SUBJ=$1; shift
STEPS=${*:-host}
B=build/base/$SUBJ
N="nice -n 19"
if [ ! -d "$B" ]; then
    mkdir -p build/base
    cp -a "subjects/untouched/$SUBJ" "$B"
    rm -rf "$B/tests/mutations" "$B/scripts/run_mutation_tests.sh"
    if [ "$SUBJ" = foresight ]; then
        if [ ! -d build/foresight-data ]; then
            (cd build && sha256sum -c "../$B/tests/data/build-data-archive.sha256") || { echo "the release asset does not match"; exit 1; }
            mkdir -p "$B/build" && cp build/foresight-build-data.tar.xz "$B/build/"
            (cd "$B" && $N python3 -B -I tools/unpack_build_data.py build/foresight-build-data.tar.xz) || { echo "unpack failed"; exit 1; }
            mv "$B/build/data" build/foresight-data && rm "$B/build/foresight-build-data.tar.xz"
            chmod -R a-w build/foresight-data
        fi
        mkdir -p "$B/build" && ln -s "$PWD/build/foresight-data" "$B/build/data"
        (cd "$B" && sha256sum --quiet -c tests/data/build-data.sha256) || { echo "build/data does not match"; exit 1; }
    fi
    # D36: a subject with a harness of Saboteur's own (subjects/harness/<subject>: mavlink-router's Makefile and
    # target scripts, not upstream's) gets it in its base copy, never in what the roles see
    [ -d "subjects/harness/$SUBJ" ] && cp -a "subjects/harness/$SUBJ/." "$B/"
    (cd "$B" && git init -q && git config user.name saboteur && git config user.email saboteur@localhost \
        && git add -A && git commit -q -m "subject $SUBJ at $(grep "^$SUBJ " ../../../subjects/REVISIONS | cut -d' ' -f2)")
    # ... and its build folders configured once (untracked; every scratch copy reuses them)
    if [ -x "$B/scripts/configure-builds.sh" ]; then
        (cd "$B" && $N scripts/configure-builds.sh) > "build/base-$SUBJ-configure.log" 2>&1 || { echo "configure failed: build/base-$SUBJ-configure.log"; exit 1; }
    fi
fi
for s in $STEPS; do
    case "$s" in
    host)
        T=$(python3 -c "import sys; sys.path.insert(0,'tools'); from subjects import SUBJECTS; print(' '.join(SUBJECTS['$SUBJ']['host_targets']))")
        [ -z "$T" ] && { echo "$SUBJ has no host tests: no host build"; continue; }
        $N make -C "$B" -j2 $T > "build/base-$SUBJ-host.log" 2>&1 || { echo "host build failed: build/base-$SUBJ-host.log"; exit 1; } ;;
    target)
        if [ "$SUBJ" = foresight ]; then E=scripts/env.sh; else E=scripts/env.sh; fi
        (cd "$B" && . "$E" >/dev/null && $N make -j2 all) > "build/base-$SUBJ-target.log" 2>&1 || { echo "target build failed"; exit 1; } ;;
    equiv)
        (cd "$B" && FS_EQUIV_JOBS=8 $N make equiv-host) > "build/base-$SUBJ-equiv.log" 2>&1 || { echo "equiv-host failed"; exit 1; } ;;
    esac
done
(cd "$B" && git status --short | head -5)
echo "base $SUBJ: $STEPS done"
