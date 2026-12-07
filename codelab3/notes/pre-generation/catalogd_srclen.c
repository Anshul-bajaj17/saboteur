/* SPDX-License-Identifier: MIT */
/* catalogd: a message-passing server that answers record lookups (codelab 3's example; see README.md). */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/neutrino.h>
#include "catalog.h"

static const struct cat_rec table[] = {
    { 1, 12, "bolt M6" },
    { 2, 0, "nut M6" },
    { 3, 250, "washer 6 mm" },
};

typedef union {
    uint16_t       type;
    struct _pulse  pulse;
    struct cat_req req;
} cat_msg_t;

static const struct cat_rec *find(uint32_t id)
{
    for (size_t i = 0; i < sizeof table / sizeof table[0]; i++)
        if (table[i].id == id) return &table[i];
    return NULL;
}

static int served_priority(void)
{
    struct sched_param sp;
    int policy;

    if (pthread_getschedparam(pthread_self(), &policy, &sp) != EOK) return -1;
    return sp.sched_curpriority;
}

int main(void)
{
    name_attach_t *att = name_attach(NULL, CAT_NAME, 0);
    if (att == NULL) { perror("catalogd: name_attach"); return 1; }
    printf("catalogd: ready\n");
    fflush(stdout);

    for (;;) {
        cat_msg_t msg;
        struct _msg_info info;
        rcvid_t rcvid = MsgReceive(att->chid, &msg, sizeof msg, &info);

        if (rcvid == -1) { perror("catalogd: MsgReceive"); return 1; }
        if (rcvid == 0) {                               /* a pulse */
            if (msg.pulse.code == _PULSE_CODE_DISCONNECT) ConnectDetach(msg.pulse.scoid);
            continue;
        }
        if (msg.type == _IO_CONNECT) { MsgReply(rcvid, EOK, NULL, 0); continue; }
        if (info.msglen < (int64_t)sizeof msg.req) { MsgError(rcvid, EBADMSG); continue; }

        char out[CAT_MAX_REPLY];
        long len;
        memset(out, 0, sizeof out);
        if (msg.req.type == CAT_GET) {
            const struct cat_rec *r = find(msg.req.id);
            if (r == NULL) { MsgError(rcvid, ENOENT); continue; }
            memcpy(out, r, sizeof *r);
            len = (long)sizeof *r;
        } else if (msg.req.type == CAT_PRIO) {
            int prio = served_priority();
            memcpy(out, &prio, sizeof prio);
            len = (long)sizeof prio;
        } else {
            MsgError(rcvid, ENOSYS);
            continue;
        }
        /* sized from the client's reply buffer: what fits of the record, then zeros, never more than out */
        size_t n = info.srcmsglen < (int64_t)sizeof out ? (size_t)info.srcmsglen : sizeof out;
        MsgReply(rcvid, len, out, n);
    }
}
