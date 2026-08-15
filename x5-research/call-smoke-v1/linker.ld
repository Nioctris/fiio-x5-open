ENTRY(main)

SECTIONS
{
    . = 0xf4003800;
    .text :
    {
        *(.text.start)
        *(.text*)
        *(.rodata*)
    }
    .data : { *(.data*) }
    .bss (NOLOAD) : { *(.bss*) *(COMMON) }

    /DISCARD/ :
    {
        *(.comment*)
        *(.note*)
        *(.reginfo*)
        *(.MIPS*)
        *(.pdr*)
        *(.gnu.attributes*)
    }
}
