#!/usr/bin/env bash
# liboqs's own constant-time test: memcheck with the suppression files the
# library ships for each scheme; a non-zero error count means a suspected
# secret-dependent site that the library does not document
S=$(dirname "$0"); V2=/home/anss/random/bench/v2; cd $S; mkdir -p supp
run() { V=$1; T=$2; K=$3
  sup=$(python3 -I -c "
import json,sys,os
d='$V2/$T/tests/constant_time/kem'
out=[]
for kind in ('passes','issues'):
    j=json.load(open(f'{d}/{kind}.json'))
    out+= [f'--suppressions={d}/{kind}/{f}' for f in j.get('$K',[])]
print(' '.join(out))")
  valgrind --tool=memcheck --error-exitcode=1 --max-stackframe=20480000 --num-callers=20 $sup \
     build-$V/tests/test_kem $K > supp/${V}_$K.out 2>&1
  echo "$V $K exit=$? $(grep -o 'ERROR SUMMARY: [0-9]* errors' supp/${V}_$K.out) supp_files=$(echo $sup | wc -w)"; }
for K in HQC-128 HQC-192 HQC-256; do run 015 liboqs-default $K & run 015-O3 liboqs-O3 $K & done; wait
for K in HQC-1 HQC-3 HQC-5; do run 016 liboqs-016 $K & run 016-hqcavx2 liboqs-016-hqcavx2 $K & done; wait
for K in Classic-McEliece-348864 Classic-McEliece-460896 Classic-McEliece-8192128; do run 016 liboqs-016 $K & run 016-O3 liboqs-016-O3 $K & done; wait
