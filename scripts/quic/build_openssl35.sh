#!/usr/bin/env bash
# Build OpenSSL 3.5 (which ships the QUIC client+server API) from source into a
# local prefix, so we can run a real PQC-over-QUIC / HTTP-3 handshake for
# reviewer item #7. The system OpenSSL is 3.0.2 and has NO QUIC API; this build
# is fully self-contained and does NOT touch the system install.
set -euo pipefail
ROOT=/home/anss/random/bench/quic
PREFIX="$ROOT/openssl-install"
mkdir -p "$ROOT"
cd "$ROOT"

# The measurements used the openssl-3.5 branch at this commit (12 June 2026).
# The branch tip is not equivalent: OpenSSL 3.5.10 (1 December 2026) fixes the
# QUIC client's handling of a multi-datagram ClientHello after a Retry
# (issues #33077 and #33079), so a later build does not show the extra round
# trips that the paper's Retry measurements record. Set OPENSSL_COMMIT to
# build another revision.
OPENSSL_COMMIT="${OPENSSL_COMMIT:-23b03960e099e26226546018bcedd02028988cc1}"

echo "[1/4] fetching openssl at $OPENSSL_COMMIT ..."
rm -rf openssl-src
git init -q openssl-src
git -C openssl-src remote add origin https://github.com/openssl/openssl
git -C openssl-src fetch -q --depth 1 origin "$OPENSSL_COMMIT"
git -C openssl-src checkout -q FETCH_HEAD

echo "[2/4] configuring (prefix=$PREFIX) ..."
cd openssl-src
./Configure --prefix="$PREFIX" --libdir=lib shared

echo "[3/4] building with $(nproc) cores ..."
make -j"$(nproc)"

echo "[4/4] installing software (no docs) ..."
make install_sw

echo "DONE: $("$PREFIX/bin/openssl" version)"
