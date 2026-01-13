#ifndef _STDIO_H
#define _STDIO_H

#include "syscall.h"
#include <stddef.h>
#include <stdint.h>

/* =================== putchar =================== */
static inline int putchar(int c) {
    unsigned char ch = (unsigned char)c;
    long ret = write(1, &ch, 1);
    return (ret == 1) ? c : -1;
}

/* =================== getchar =================== */
static inline int getchar(void) {
    unsigned char ch;
    long ret = read(0, &ch, 1);
    if (ret == 1)
        return (int)ch;
    return -1; /* EOF or error */
}

/* =================== puts =================== */
static inline int puts(const char *s) {
    const char *p = s;
    size_t len = 0;

    // Calculate string length
    while (p[len])
        len++;

    // Use a small buffer to combine string + newline
    if (len < 1024) { // for reasonable strings
        char buf[1024];
        for (size_t i = 0; i < len; i++)
            buf[i] = s[i];
        buf[len] = '\n';

        if (write(1, buf, len + 1) != (long)(len + 1))
            return -1;
    } else {
        // Fallback for very long strings
        if (write(1, s, len) != (long)len)
            return -1;
        if (write(1, "\n", 1) != 1)
            return -1;
    }

    return 0;
}

/* =================== gets =================== */
/* Reads a line from stdin, stores at most maxlen-1 characters, null-terminated
 */
static inline char *gets(char *buf, size_t maxlen) {
    if (maxlen == 0)
        return buf; /* cannot store anything */

    size_t i = 0;
    int c;
    while (i < maxlen - 1) {
        c = getchar();
        if (c == -1)
            break; /* EOF or error */
        if (c == '\n')
            break; /* newline terminates input */
        buf[i++] = (char)c;
    }
    buf[i] = '\0';
    return buf;
}

/* =================== printnum =================== */
/* Simple decimal printing for signed long integers */
static inline void printnum(long n) {
    if (n < 0) {
        putchar('-');
        n = -n;
    }

    char buf[20]; /* enough for 64-bit numbers */
    int i = 0;
    if (n == 0) {
        putchar('0');
        return;
    }
    while (n > 0) {
        buf[i++] = '0' + (n % 10);
        n /= 10;
    }
    while (i > 0)
        putchar(buf[--i]);
}

#endif /* _STDIO_H */
