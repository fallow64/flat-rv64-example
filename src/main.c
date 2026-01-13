#include "sys/stdio.h"
#include "sys/stdlib.h"

extern void extreme_start(void);
extern void advanced_start(void);

void _start() {
    extreme_start();
    advanced_start();
    return;
}
