#!/usr/bin/env bash
# valgrind memcheck with OQS_TEST_CT_CLASSIFY'd randomness, no suppressions:
# every report is a suspected secret-dependent branch or memory index
S=$(dirname "$0"); cd $S
run() { V=$1; K=$2
  valgrind --tool=memcheck --xml=yes --xml-file=xml/${V}__$K.xml --max-stackframe=20480000 --num-callers=20 \
    --error-limit=no build-$V/tests/test_kem $K > log/${V}_$K.out 2>&1
  echo "$V $K exit=$?"; }
mkdir -p xml log
for K in HQC-128 HQC-192 HQC-256; do run 015 $K & run 015-O3 $K & done; wait
for K in HQC-1 HQC-3 HQC-5; do run 016 $K & run 016-hqcavx2 $K & done; wait
for K in Classic-McEliece-348864 Classic-McEliece-460896 Classic-McEliece-8192128; do run 016 $K & run 016-O3 $K & done; wait
echo ALLDONE
