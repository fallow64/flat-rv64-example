#ifndef _SYSCALL_H
#define _SYSCALL_H

#include <stddef.h>
#include <stdint.h>

/* RISC-V Linux syscall numbers */
#define SYS_read 63
#define SYS_write 64
#define SYS_openat 56
#define SYS_close 57
#define SYS_getpid 172
#define SYS_exit 93

#define AT_FDCWD -100

/* Generic syscall helpers */
static inline long syscall0(long n) {
    long ret;
    asm volatile("mv a7, %1\n"
                 "ecall\n"
                 "mv %0, a0\n"
                 : "=r"(ret)
                 : "r"(n)
                 : "a0", "a7");
    return ret;
}

static inline long syscall1(long n, long a1) {
    long ret;
    asm volatile("mv a7, %1\n"
                 "mv a0, %2\n"
                 "ecall\n"
                 "mv %0, a0\n"
                 : "=r"(ret)
                 : "r"(n), "r"(a1)
                 : "a0", "a7");
    return ret;
}

static inline long syscall2(long n, long a1, long a2) {
    long ret;
    asm volatile("mv a7, %1\n"
                 "mv a0, %2\n"
                 "mv a1, %3\n"
                 "ecall\n"
                 "mv %0, a0\n"
                 : "=r"(ret)
                 : "r"(n), "r"(a1), "r"(a2)
                 : "a0", "a1", "a7");
    return ret;
}

static inline long syscall3(long n, long a1, long a2, long a3) {
    long ret;
    asm volatile("mv a7, %1\n"
                 "mv a0, %2\n"
                 "mv a1, %3\n"
                 "mv a2, %4\n"
                 "ecall\n"
                 "mv %0, a0\n"
                 : "=r"(ret)
                 : "r"(n), "r"(a1), "r"(a2), "r"(a3)
                 : "a0", "a1", "a2", "a7");
    return ret;
}

static inline long syscall4(long n, long a1, long a2, long a3, long a4) {
    long ret;
    asm volatile("mv a7, %1\n"
                 "mv a0, %2\n"
                 "mv a1, %3\n"
                 "mv a2, %4\n"
                 "mv a3, %5\n"
                 "ecall\n"
                 "mv %0, a0\n"
                 : "=r"(ret)
                 : "r"(n), "r"(a1), "r"(a2), "r"(a3), "r"(a4)
                 : "a0", "a1", "a2", "a3", "a7");
    return ret;
}

/* Common syscalls */

/* ssize_t write(int fd, const void *buf, size_t count) */
static inline long write(int fd, const void *buf, size_t count) {
    return syscall3(SYS_write, (long)fd, (long)buf, (long)count);
}

/* ssize_t read(int fd, void *buf, size_t count) */
static inline long read(int fd, void *buf, size_t count) {
    return syscall3(SYS_read, (long)fd, (long)buf, (long)count);
}

/* int close(int fd) */
static inline long close(int fd) { return syscall1(SYS_close, (long)fd); }

/* int openat(int dirfd, const char *pathname, int flags, int mode) */
static inline long openat(int dirfd, const char *pathname, int flags,
                          int mode) {
    return syscall4(SYS_openat, (long)dirfd, (long)pathname, (long)flags,
                    (long)mode);
}

/* Convenience open with AT_FDCWD */
static inline long open(const char *pathname, int flags, int mode) {
    return openat(AT_FDCWD, pathname, flags, mode);
}

#endif /* _SYSCALL_H */
