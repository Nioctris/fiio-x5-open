ENTRY(start)
OUTPUT_ARCH(mips)
SECTIONS
{
    . = 0x80003700;
    .text : { *(.text.start) *(.text*) *(.rodata*) }
    /DISCARD/ : { *(.reginfo*) *(.MIPS*) *(.note*) *(.comment*) }
}
