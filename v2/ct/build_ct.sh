#!/usr/bin/env bash
# Constant-time test builds: identical to the measured builds (gcc-11, Release,
# dist build, OpenSSL-backed SHA-3/AES) plus OQS_ENABLE_TEST_CONSTANT_TIME and
# test programs, with -g for symbols (-g does not change generated code).
set -euo pipefail
V2=/home/anss/random/bench/v2; S=$(dirname "$0")
for V in "$@"; do
  case $V in 015) T=liboqs-default; ALG="KEM_hqc_128;KEM_hqc_192;KEM_hqc_256";;
             015-O3) T=liboqs-O3; ALG="KEM_hqc_128;KEM_hqc_192;KEM_hqc_256";;
             016) T=liboqs-016; ALG="KEM_hqc_1;KEM_hqc_3;KEM_hqc_5;KEM_classic_mceliece_348864;KEM_classic_mceliece_460896;KEM_classic_mceliece_8192128";;
             016-O3) T=liboqs-016-O3; ALG="KEM_classic_mceliece_348864;KEM_classic_mceliece_460896;KEM_classic_mceliece_8192128";;
             016-hqcavx2) T=liboqs-016-hqcavx2; ALG="KEM_hqc_1;KEM_hqc_3;KEM_hqc_5";; esac
  cmake -S $V2/$T -B $S/build-$V -G Ninja -DCMAKE_C_COMPILER=gcc-11 -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_C_FLAGS=-g -DBUILD_SHARED_LIBS=ON -DOQS_DIST_BUILD=ON -DOQS_USE_OPENSSL=ON \
        -DOQS_ENABLE_TEST_CONSTANT_TIME=ON -DOQS_ENABLE_KEM_HQC=ON -DOQS_MINIMAL_BUILD="$ALG" > $S/cfg-$V.log 2>&1
  cmake --build $S/build-$V -j12 --target test_kem > $S/build-$V.log 2>&1
  echo "$V: $(ls $S/build-$V/tests/test_kem)"
done
