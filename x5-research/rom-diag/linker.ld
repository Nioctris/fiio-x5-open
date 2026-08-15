ENTRY(_start)

SECTIONS
{
    . = 0x80000000;
    .text : { KEEP(*(.text.start)) *(.text*) }
    /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) *(.gnu.attributes) }
}
