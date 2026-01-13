#include "sys/stdio.h"
#include "sys/stdlib.h"

/* ============================================
   Test 1: Unions and type punning
   ============================================ */

typedef union {
    long as_long;
    struct {
        int low;
        int high;
    } as_ints;
    unsigned char bytes[8];
} Value64;

void test_unions(void) {
    puts("Test 1: Unions and type punning");

    Value64 v;
    v.as_long = 0x0123456789ABCDEF;

    puts("  64-bit value: 0x0123456789ABCDEF");
    puts("  Low int:  "); printnum(v.as_ints.low); putchar('\n');
    puts("  High int: "); printnum(v.as_ints.high); putchar('\n');
    puts("  Bytes: ");
    for (int i = 0; i < 8; i++) {
        printnum(v.bytes[i]); putchar(' ');
    }
    putchar('\n');
    puts("");
}

/* ============================================
   Test 2: Bit manipulation (uses M extension)
   ============================================ */

long popcount(unsigned long x) {
    long count = 0;
    while (x) {
        count += x & 1;
        x >>= 1;
    }
    return count;
}

unsigned long reverse_bits_64(unsigned long x) {
    unsigned long result = 0;
    for (int i = 0; i < 64; i++) {
        result = (result << 1) | (x & 1);
        x >>= 1;
    }
    return result;
}

long leading_zeros(unsigned long x) {
    if (x == 0) return 64;
    long count = 0;
    unsigned long mask = 1UL << 63;
    while ((x & mask) == 0) {
        count++;
        mask >>= 1;
    }
    return count;
}

void test_bit_manipulation(void) {
    puts("Test 2: Bit manipulation");

    unsigned long val = 0xFF00FF00FF00FF00UL;
    puts("  popcount(0xFF00FF00FF00FF00) = ");
    printnum(popcount(val));
    putchar('\n');

    unsigned long bits = 0xF;
    unsigned long rev = reverse_bits_64(bits);
    puts("  reverse_bits_64(0xF) = 0x");
    // Print hex manually
    for (int i = 60; i >= 0; i -= 4) {
        int nibble = (rev >> i) & 0xF;
        putchar(nibble < 10 ? '0' + nibble : 'A' + nibble - 10);
    }
    putchar('\n');

    puts("  leading_zeros(0x00FF) = ");
    printnum(leading_zeros(0x00FF));
    putchar('\n');
    puts("");
}

/* ============================================
   Test 3: Complex nested structures
   ============================================ */

typedef struct Node {
    long value;
    struct Node *next;
} Node;

typedef struct {
    Node *head;
    long size;
} LinkedList;

void list_append(LinkedList *list, Node *node) {
    node->next = NULL;
    if (list->head == NULL) {
        list->head = node;
    } else {
        Node *current = list->head;
        while (current->next != NULL) {
            current = current->next;
        }
        current->next = node;
    }
    list->size++;
}

long list_sum(LinkedList *list) {
    long sum = 0;
    Node *current = list->head;
    while (current != NULL) {
        sum += current->value;
        current = current->next;
    }
    return sum;
}

void test_linked_list(void) {
    puts("Test 3: Linked list with pointers");

    // Create nodes on stack
    Node nodes[5];
    for (long i = 0; i < 5; i++) {
        nodes[i].value = (i + 1) * 10;
        nodes[i].next = NULL;
    }

    LinkedList list = {NULL, 0};
    for (long i = 0; i < 5; i++) {
        list_append(&list, &nodes[i]);
    }

    puts("  List size: "); printnum(list.size); putchar('\n');
    puts("  List sum: "); printnum(list_sum(&list)); putchar('\n');
    puts("  List contents: ");
    Node *current = list.head;
    while (current != NULL) {
        printnum(current->value);
        putchar(' ');
        current = current->next;
    }
    putchar('\n');
    puts("");
}

/* ============================================
   Test 4: Matrix operations (multi-dimensional arrays)
   ============================================ */

#define MATRIX_SIZE 4

void matrix_multiply(long a[MATRIX_SIZE][MATRIX_SIZE],
                     long b[MATRIX_SIZE][MATRIX_SIZE],
                     long result[MATRIX_SIZE][MATRIX_SIZE]) {
    for (int i = 0; i < MATRIX_SIZE; i++) {
        for (int j = 0; j < MATRIX_SIZE; j++) {
            result[i][j] = 0;
            for (int k = 0; k < MATRIX_SIZE; k++) {
                result[i][j] += a[i][k] * b[k][j];
            }
        }
    }
}

void test_matrix_ops(void) {
    puts("Test 4: Matrix multiplication");

    long a[MATRIX_SIZE][MATRIX_SIZE];
    long b[MATRIX_SIZE][MATRIX_SIZE];
    long result[MATRIX_SIZE][MATRIX_SIZE];

    // Initialize identity matrix
    for (int i = 0; i < MATRIX_SIZE; i++) {
        for (int j = 0; j < MATRIX_SIZE; j++) {
            a[i][j] = (i == j) ? 1 : 0;
            b[i][j] = i * MATRIX_SIZE + j + 1;
        }
    }

    matrix_multiply(a, b, result);

    puts("  Identity * Matrix = Matrix");
    puts("  Result[0][0] = "); printnum(result[0][0]); putchar('\n');
    puts("  Result[1][1] = "); printnum(result[1][1]); putchar('\n');
    puts("  Result[2][3] = "); printnum(result[2][3]); putchar('\n');
    puts("  Result[3][3] = "); printnum(result[3][3]); putchar('\n');
    puts("");
}

/* ============================================
   Test 5: Quicksort (complex recursive algorithm)
   ============================================ */

void quicksort_partition_swap(long *a, long *b) {
    long temp = *a;
    *a = *b;
    *b = temp;
}

long quicksort_partition(long arr[], long low, long high) {
    long pivot = arr[high];
    long i = low - 1;

    for (long j = low; j < high; j++) {
        if (arr[j] < pivot) {
            i++;
            quicksort_partition_swap(&arr[i], &arr[j]);
        }
    }
    quicksort_partition_swap(&arr[i + 1], &arr[high]);
    return i + 1;
}

void quicksort(long arr[], long low, long high) {
    if (low < high) {
        long pi = quicksort_partition(arr, low, high);
        quicksort(arr, low, pi - 1);
        quicksort(arr, pi + 1, high);
    }
}

void test_quicksort(void) {
    puts("Test 5: Quicksort algorithm");

    long arr[10] = {64, 34, 25, 12, 22, 11, 90, 88, 45, 50};

    puts("  Before sort: ");
    for (int i = 0; i < 10; i++) {
        printnum(arr[i]);
        putchar(' ');
    }
    putchar('\n');

    quicksort(arr, 0, 9);

    puts("  After sort:  ");
    for (int i = 0; i < 10; i++) {
        printnum(arr[i]);
        putchar(' ');
    }
    putchar('\n');
    puts("");
}

/* ============================================
   Test 6: Multiply and divide stress test
   ============================================ */

void test_mul_div_edge_cases(void) {
    puts("Test 6: Multiply/Divide edge cases");

    // Large multiplications
    long a = 1000000000;
    long b = 2000000000;
    long product = a * b;
    puts("  1000000000 * 2000000000 = ");
    printnum(product);
    putchar('\n');

    // Division by various values
    long dividend = 123456789;
    long divisor = 97;
    long quotient = dividend / divisor;
    long remainder = dividend % divisor;
    puts("  123456789 / 97 = ");
    printnum(quotient);
    puts(" remainder ");
    printnum(remainder);
    putchar('\n');

    // Negative division
    long neg_a = -100;
    long neg_b = 7;
    puts("  -100 / 7 = ");
    printnum(neg_a / neg_b);
    putchar('\n');
    puts("  -100 % 7 = ");
    printnum(neg_a % neg_b);
    putchar('\n');

    puts("");
}

/* ============================================
   Test 7: Large stack frame test
   ============================================ */

long test_large_stack_frame(void) {
    // Allocate large arrays on stack
    long array1[100];
    long array2[100];
    long array3[50];

    // Initialize
    for (int i = 0; i < 100; i++) {
        array1[i] = i;
        array2[i] = 100 - i;
    }

    // Compute
    for (int i = 0; i < 50; i++) {
        array3[i] = array1[i * 2] * array2[i * 2 + 1];
    }

    // Sum result
    long sum = 0;
    for (int i = 0; i < 50; i++) {
        sum += array3[i];
    }

    return sum;
}

void test_large_stack(void) {
    puts("Test 7: Large stack frames");
    puts("  Large stack computation result = ");
    printnum(test_large_stack_frame());
    putchar('\n');
    puts("");
}

/* ============================================
   Main entry point
   ============================================ */

void extreme_start(void) {
    puts("=== EXTREME RV64IMA Tests ===");
    puts("");

    test_unions();
    test_bit_manipulation();
    test_linked_list();
    test_matrix_ops();
    test_quicksort();
    test_mul_div_edge_cases();
    test_large_stack();

    puts("=== All extreme tests completed! ===");
    puts("");
}
