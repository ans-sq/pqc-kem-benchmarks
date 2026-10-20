#!/usr/bin/env bash
# callgrind both endpoints: provider hybrid vs native hybrid, provider loaded on both sides in both cells
V2=/home/anss/random/bench/v2; OSSL=/home/anss/random/bench/quic/openssl-install
export OPENSSL_MODULES=$V2/oqsprov35-012/lib OPENSSL_CONF=$V2/tls/openssl35.cnf
export LD_LIBRARY_PATH=$OSSL/lib:$V2/install-016/lib
C=$V2/tls/certs35; ip link set lo up
for g in X25519MLKEM768 x25519_mlkem512; do for n in 10 40; do
  valgrind --tool=callgrind --callgrind-out-file=srv_${g}_$n.cg $OSSL/bin/openssl s_server -provider oqsprovider -provider default \
     -tls1_3 -groups $g -cert $C/single.pem -key $C/single.key -accept 44330 -naccept $n -rev -quiet </dev/null >/dev/null 2>srv_${g}_$n.log &
  sleep 8
  valgrind --tool=callgrind --callgrind-out-file=cli_${g}_$n.cg $V2/tls/tls_hs 127.0.0.1 44330 $g $n full $C/single.pem oqs > cli_${g}_$n.csv 2>cli_${g}_$n.log
  wait
done; done
