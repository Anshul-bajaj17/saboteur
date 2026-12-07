/* SPDX-License-Identifier: MIT */
/* cat_client: asks catalogd for a record or for its priority (the example's test client).
 *   cat_client get <id>        prints the record, or the error
 *   cat_client prio            prints the priority catalogd served this request at
 * It sends its request from, and receives the reply into, one buffer: a union of the request and the record. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/neutrino.h>
#include "../../src/catalog.h"

int main(int argc, char **argv)
{
    union {
        struct cat_req req;
        struct cat_rec rec;
        int            prio;
    } m;

    memset(&m, 0, sizeof m);
    if (argc == 3 && strcmp(argv[1], "get") == 0) {
        m.req.type = CAT_GET;
        m.req.id = (uint32_t)strtoul(argv[2], NULL, 10);
    } else if (argc == 2 && strcmp(argv[1], "prio") == 0) {
        m.req.type = CAT_PRIO;
    } else {
        fprintf(stderr, "usage: cat_client get <id> | prio\n");
        return 2;
    }
    int coid = name_open(CAT_NAME, 0);
    if (coid == -1) { perror("cat_client: name_open"); return 2; }

    int get = m.req.type == CAT_GET;
    long n = MsgSend(coid, &m, sizeof m, &m, sizeof m);
    if (n == -1) { printf("error: %s\n", strerror(errno)); return 1; }
    if (get) printf("record %u: %s, stock %u (%ld bytes)\n", m.rec.id, m.rec.name, m.rec.stock, n);
    else printf("served at priority %d\n", m.prio);
    name_close(coid);
    return 0;
}
