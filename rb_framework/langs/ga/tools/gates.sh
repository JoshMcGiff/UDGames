#!/usr/bin/env bash
# Run every gate (from rb_framework/). Exit non-zero if any gate fails.
#   bash langs/ga/tools/gates.sh
# The equivalence gates run only the rules moved from the original bank (GA_ORIGINAL_ONLY=1): they show that those rules still
# flag exactly what the original did. Rules added since Phase 3 (status: new) are tested by their examples (check_examples)
# and show up in the udgames validate numbers, which then differ from the original baseline on purpose.
set -o pipefail
export PYTHONIOENCODING=utf-8 PYTHONWARNINGS=ignore
fail=0
GA_ORIGINAL_ONLY=1 python -m udgames equiv "langs/ga/baseline/native_flags_{split}.json" langs/ga --split all --messages || fail=1      # the flags saved from the original bank
python -m udgames validate langs/ga --split dev 2>/dev/null | grep -E "^both right|^treebank" || fail=1
python langs/ga/tools/check_examples.py 2>/dev/null | grep -E "^BAD|^GAP|^DIFF|^   |rules," || fail=1
echo "gates: $([ $fail = 0 ] && echo PASS || echo FAIL)"
exit $fail
