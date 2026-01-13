ENTRY(_start)

SECTIONS
{
  /* Binary starts at offset 0 */
  . = 0;

  /* First 4 bytes: entry point address */
  .header :
  {
    LONG(_start)
  }

  /* Code starts immediately after header */
  .text :
  {
    *(.text.entry)
    *(.text*)
  }

  .rodata :
  {
    *(.rodata*)
  }

  .data :
  {
    *(.data*)
  }

  .bss :
  {
    *(.bss*)
    *(COMMON)
  }
}
