/* probe: checks catalogd's README promises on the target (private check before the generation run, not the example) */
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/neutrino.h>
#include "../example/src/catalog.h"

int main(int argc, char **argv)
{
    if (argc > 1) pthread_setschedprio(pthread_self(), atoi(argv[1]));
    int coid = name_open(CAT_NAME, 0);
    if (coid == -1) { perror("name_open"); return 2; }
    struct cat_req req = { CAT_GET, 0, 1 };
    unsigned char buf[100];
    long n;
    int zero = 1;

    memset(buf, 0xFF, sizeof buf);
    n = MsgSend(coid, &req, sizeof req, buf, 64);
    for (int i = 24; i < 64; i++) if (buf[i]) zero = 0;
    printf("64-byte buffer: n=%ld id=%u zero_past_record=%d\n", n, ((struct cat_rec *)buf)->id, zero);
    memset(buf, 0xFF, sizeof buf);
    n = MsgSend(coid, &req, sizeof req, buf, 100);
    zero = 1; for (int i = 24; i < 64; i++) if (buf[i]) zero = 0;
    printf("100-byte buffer: n=%ld zero_24_64=%d byte64=%02x\n", n, zero, buf[64]);
    memset(buf, 0xFF, sizeof buf);
    n = MsgSend(coid, &req, sizeof req, buf, 8);
    printf("8-byte buffer: n=%ld id=%u byte8=%02x\n", n, ((struct cat_rec *)buf)->id, buf[8]);
    n = MsgSend(coid, &req, 4, buf, 64);
    printf("short request: n=%ld errno=%d (%s) want EBADMSG=%d\n", n, errno, strerror(errno), EBADMSG);
    req.type = 999;
    n = MsgSend(coid, &req, sizeof req, buf, 64);
    printf("unknown type: n=%ld errno=%d want ENOSYS=%d\n", n, errno, ENOSYS);
    req.type = CAT_GET; req.id = 2;
    n = MsgSend(coid, &req, sizeof req, buf, 24);
    printf("still serving: n=%ld id=%u name=%s\n", n, ((struct cat_rec *)buf)->id, ((struct cat_rec *)buf)->name);
    req.type = CAT_PRIO;
    int p = -1;
    struct sched_param sp; int pol;
    pthread_getschedparam(pthread_self(), &pol, &sp);
    n = MsgSend(coid, &req, sizeof req, &p, sizeof p);
    printf("prio: n=%ld served_at=%d client_at=%d\n", n, p, sp.sched_curpriority);
    name_close(coid);
    return 0;
}
