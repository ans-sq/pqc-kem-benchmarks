#!/usr/bin/env bash
# pilot: native vs provider-loaded handshakes on plain loopback (inside unshare -r -n)
V2=/home/anss/random/bench/v2; OSSL=/home/anss/random/bench/quic/openssl-install
export OPENSSL_MODULES=$V2/oqsprov35-012/lib OPENSSL_CONF=$V2/tls/openssl35.cnf
export LD_LIBRARY_PATH=$OSSL/lib:$V2/install-016/lib
C=$V2/tls/certs35; ip link set lo up
run() { # group srvprov cliprov
  local g=$1 sp=$2 cp=$3 port=44330
  local pv=(); [ "$sp" = 1 ] && pv=(-provider oqsprovider -provider default)
  taskset -c 2 $OSSL/bin/openssl s_server "${pv[@]}" -tls1_3 -groups $g -cert $C/single.pem -key $C/single.key \
     -accept $port -naccept 300 -rev -quiet </dev/null >/dev/null 2>&1 &
  sleep 0.5
  local ca=(); [ "$cp" = 1 ] && ca=(oqs)
  taskset -c 0 $V2/tls/tls_hs 127.0.0.1 $port $g 300 full $C/single.pem "${ca[@]}" > out_${g}_${sp}${cp}.csv
  wait
}
for rep in 1 2; do
run x25519 0 0; run x25519 1 1; run x25519 1 0; run x25519 0 1
run X25519MLKEM768 0 0; run X25519MLKEM768 1 1; run x25519_mlkem512 1 1
done
