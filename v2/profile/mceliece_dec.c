// count decapsulation instructions: N decapsulations of one ciphertext
#include <oqs/oqs.h>
#include <stdlib.h>
int main(int c, char **v) {
    OQS_KEM *k = OQS_KEM_new(v[1]); int n = atoi(v[2]);
    unsigned char *pk = malloc(k->length_public_key), *sk = malloc(k->length_secret_key),
                  *ct = malloc(k->length_ciphertext), ss[64];
    OQS_KEM_keypair(k, pk, sk); OQS_KEM_encaps(k, ct, ss, pk);
    for (int i = 0; i < n; i++) OQS_KEM_decaps(k, ss, ct, sk);
    return 0;
}
