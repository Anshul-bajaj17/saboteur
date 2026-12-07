/* SPDX-License-Identifier: MIT */
/* catalog.h: the messages catalogd understands (codelab 3's example; see README.md). */
#ifndef CATALOG_H
#define CATALOG_H

#include <stdint.h>
#include <sys/iomsg.h>

#define CAT_NAME      "catalog"         /* the name catalogd attaches */
#define CAT_GET       (_IO_MAX + 1)     /* the record with this id */
#define CAT_PRIO      (_IO_MAX + 2)     /* the priority this request was served at */
#define CAT_MAX_REPLY 64                /* the most catalogd ever replies, in bytes */

struct cat_req {
    uint16_t type;                      /* CAT_GET or CAT_PRIO */
    uint16_t zero;
    uint32_t id;                        /* CAT_GET: the record's id */
};

struct cat_rec {
    uint32_t id;
    uint32_t stock;
    char     name[16];                  /* NUL-terminated */
};

#endif
