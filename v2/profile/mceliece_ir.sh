#!/usr/bin/env bash
# Instructions per Classic McEliece decapsulation (callgrind, collection
# toggled on OQS_KEM_decaps) in liboqs's -O1 build and the -O3 rebuild.
set -euo pipefail
cd "$(dirname "$0")"; V2=..
gcc-11 -O2 mceliece_dec.c -I $V2/install-016/include -L $V2/install-016/lib -loqs -o mceliece_dec
for b in 016 016-O3; do for K in Classic-McEliece-348864 Classic-McEliece-8192128; do
  LD_LIBRARY_PATH=$V2/install-$b/lib valgrind --tool=callgrind --toggle-collect=OQS_KEM_decaps \
      --callgrind-out-file=/tmp/mce_$$.cg ./mceliece_dec $K 20 >/dev/null 2>&1
  echo "$b,$K,$(( $(grep '^summary' /tmp/mce_$$.cg | cut -d' ' -f2) / 20 ))"; rm -f /tmp/mce_$$.cg
done; done
