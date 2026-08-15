ENTRY(main)

SECTIONS
{
    . = 0x80004000;
    .text : { *(.text.start) *(.text*) *(.rodata*) }
    .data : { *(.data*) }
    .bss (NOLOAD) : { *(.bss*) *(COMMON) }
    /DISCARD/ : { *(.comment*) *(.note*) *(.reginfo*) *(.MIPS*) *(.pdr*) *(.gnu.attributes*) }
}
