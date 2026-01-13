#ifndef _STDLIB_H
#define _STDLIB_H

#include "syscall.h"

static inline void exit(int status) {
    syscall1(SYS_exit, (long)status);
    __builtin_unreachable();
}

static inline void abort(void) {
    exit(1);
    __builtin_unreachable();
}

#endif