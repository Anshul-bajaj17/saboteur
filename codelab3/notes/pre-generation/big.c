/* big: a 64-byte reply buffer filled with 0xFF; prints whether the bytes past the record are zero (scratch check) */
#include <stdio.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/neutrino.h>
#include "../example/src/catalog.h"
int main(void)
{
    int coid = name_open(CAT_NAME, 0);
    struct cat_req req = { CAT_GET, 0, 1 };
    unsigned char b[64];
    memset(b, 0xFF, sizeof b);
    long n = MsgSend(coid, &req, sizeof req, b, sizeof b);
    int z = 1;
    for (int i = 24; i < 64; i++) if (b[i]) z = 0;
    printf("n=%ld zero_past_record=%d\n", n, z);
    return z ? 0 : 1;
}
