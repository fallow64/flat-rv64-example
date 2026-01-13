#include "sys/stdio.h"
#include "sys/stdlib.h"

/* ============================================
   Test 1: Structs and returning structs
   ============================================ */

typedef struct {
    long x;
    long y;
    long z;
} Point3D;

typedef struct {
    Point3D start;
    Point3D end;
    long distance;
} Line;

// Return a struct by value
Point3D make_point(long x, long y, long z) {
    Point3D p;
    p.x = x;
    p.y = y;
    p.z = z;
    return p;
}

// Take struct by value and return by value
Point3D add_points(Point3D a, Point3D b) {
    Point3D result;
    result.x = a.x + b.x;
    result.y = a.y + b.y;
    result.z = a.z + b.z;
    return result;
}

// Nested structs
Line make_line(Point3D start, Point3D end) {
    Line line;
    line.start = start;
    line.end = end;
    // Simple "distance" calculation (not real Euclidean)
    line.distance = (end.x - start.x) + (end.y - start.y) + (end.z - start.z);
    return line;
}

/* ============================================
   Test 2: Recursive functions
   ============================================ */

long factorial(long n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}

long fibonacci(long n) {
    if (n <= 1) return n;
    return fibonacci(n - 1) + fibonacci(n - 2);
}

// Recursive function with struct
long sum_points_recursive(Point3D *points, long count) {
    if (count == 0) return 0;
    return points[0].x + points[0].y + points[0].z +
           sum_points_recursive(points + 1, count - 1);
}

/* ============================================
   Test 3: Pointer manipulation
   ============================================ */

// Write to pointer passed to us
void swap(long *a, long *b) {
    long temp = *a;
    *a = *b;
    *b = temp;
}

// Modify struct through pointer
void scale_point(Point3D *p, long factor) {
    p->x *= factor;
    p->y *= factor;
    p->z *= factor;
}

// Array manipulation through pointers
void reverse_array(long *arr, long size) {
    long *left = arr;
    long *right = arr + size - 1;
    while (left < right) {
        swap(left, right);
        left++;
        right--;
    }
}

/* ============================================
   Test 4: Data segment (global variables)
   ============================================ */

// Uninitialized global (BSS)
long global_counter;

// Initialized global (DATA)
long global_value = 42;
const char *global_message = "Global data works!";

// Static variables
static long static_counter = 100;

void increment_counters(void) {
    global_counter++;
    static_counter++;
}

/* ============================================
   Test 5: Stack-intensive operations
   ============================================ */

// Deep stack usage with local arrays
long array_sum_deep(long depth) {
    if (depth == 0) return 0;

    long local_array[10];
    for (long i = 0; i < 10; i++) {
        local_array[i] = depth * 10 + i;
    }

    long sum = 0;
    for (long i = 0; i < 10; i++) {
        sum += local_array[i];
    }

    return sum + array_sum_deep(depth - 1);
}

// Test alloca-like behavior (variable stack allocation)
long sum_array(long *arr, long size) {
    long sum = 0;
    for (long i = 0; i < size; i++) {
        sum += arr[i];
    }
    return sum;
}

/* ============================================
   Test 6: Function pointers and callbacks
   ============================================ */

typedef long (*BinaryOp)(long, long);

long add(long a, long b) { return a + b; }
long multiply(long a, long b) { return a * b; }
long subtract(long a, long b) { return a - b; }

long apply_operation(BinaryOp op, long a, long b) {
    return op(a, b);
}

/* ============================================
   Main test runner
   ============================================ */

void advanced_start(void) {
    puts("=== Advanced RV64IMA Tests ===");
    puts("");

    // Test 1: Structs
    puts("Test 1: Structs and returning structs");
    Point3D p1 = make_point(10, 20, 30);
    Point3D p2 = make_point(5, 15, 25);
    Point3D p3 = add_points(p1, p2);

    puts("  p3 = p1 + p2:");
    puts("    x = "); printnum(p3.x); putchar('\n');
    puts("    y = "); printnum(p3.y); putchar('\n');
    puts("    z = "); printnum(p3.z); putchar('\n');

    Line line = make_line(p1, p2);
    puts("  Line distance: "); printnum(line.distance); putchar('\n');
    puts("");

    // Test 2: Recursion
    puts("Test 2: Recursive functions");
    puts("  factorial(6) = "); printnum(factorial(6)); putchar('\n');
    puts("  fibonacci(10) = "); printnum(fibonacci(10)); putchar('\n');

    Point3D points[3] = {
        make_point(1, 2, 3),
        make_point(4, 5, 6),
        make_point(7, 8, 9)
    };
    puts("  sum_points_recursive = ");
    printnum(sum_points_recursive(points, 3));
    putchar('\n');
    puts("");

    // Test 3: Pointer manipulation
    puts("Test 3: Pointer manipulation");
    long a = 100, b = 200;
    puts("  Before swap: a="); printnum(a); puts(", b="); printnum(b); putchar('\n');
    swap(&a, &b);
    puts("  After swap:  a="); printnum(a); puts(", b="); printnum(b); putchar('\n');

    Point3D p4 = make_point(2, 3, 4);
    puts("  Before scale: "); printnum(p4.x); putchar(',');
    printnum(p4.y); putchar(','); printnum(p4.z); putchar('\n');
    scale_point(&p4, 5);
    puts("  After scale:  "); printnum(p4.x); putchar(',');
    printnum(p4.y); putchar(','); printnum(p4.z); putchar('\n');

    long arr[5] = {1, 2, 3, 4, 5};
    puts("  Before reverse: ");
    for (long i = 0; i < 5; i++) {
        printnum(arr[i]); putchar(' ');
    }
    putchar('\n');
    reverse_array(arr, 5);
    puts("  After reverse:  ");
    for (long i = 0; i < 5; i++) {
        printnum(arr[i]); putchar(' ');
    }
    putchar('\n');
    puts("");

    // Test 4: Global data
    puts("Test 4: Global and static data");
    puts("  "); puts(global_message);
    puts("  global_value = "); printnum(global_value); putchar('\n');
    puts("  Initial counters: global="); printnum(global_counter);
    puts(", static="); printnum(static_counter); putchar('\n');

    increment_counters();
    increment_counters();
    increment_counters();

    puts("  After 3 increments: global="); printnum(global_counter);
    puts(", static="); printnum(static_counter); putchar('\n');
    puts("");

    // Test 5: Stack intensive
    puts("Test 5: Deep stack usage");
    puts("  array_sum_deep(5) = "); printnum(array_sum_deep(5)); putchar('\n');

    long stack_array[20];
    for (long i = 0; i < 20; i++) {
        stack_array[i] = i * i;
    }
    puts("  sum of squares 0-19 = "); printnum(sum_array(stack_array, 20)); putchar('\n');
    puts("");

    // Test 6: Function pointers
    puts("Test 6: Function pointers");
    puts("  apply_operation(add, 15, 27) = ");
    printnum(apply_operation(add, 15, 27)); putchar('\n');
    puts("  apply_operation(multiply, 12, 8) = ");
    printnum(apply_operation(multiply, 12, 8)); putchar('\n');
    puts("  apply_operation(subtract, 100, 37) = ");
    printnum(apply_operation(subtract, 100, 37)); putchar('\n');
    puts("");

    puts("=== All tests completed! ===");
    exit(0);
}
