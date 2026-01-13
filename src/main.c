#include "sys/stdio.h"
#include "sys/stdlib.h"

void _start() {
    puts("Hello, RISC-V world!");

    puts("Type something:");
    char buf[128];
    gets(buf, sizeof(buf));
    puts("You typed:");
    puts(buf);

    exit(0);
}
