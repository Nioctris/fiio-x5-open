    .set noreorder
    .set noat
    .set mips32

    .section .text.start, "ax", @progbits
    .global _start
    .ent _start
_start:
    li      $t0, 0xf4003fe0
    li      $t1, 0x58355452
    sw      $t1, 0($t0)
    li      $t1, 0x5835d001
    sw      $t1, 4($t0)
    nor     $t1, $t1, $zero
    sw      $t1, 8($t0)
    sync

    li      $t0, 0xb0003000

rtc_ready:
    lw      $t1, 0($t0)
    andi    $t1, $t1, 0x80
    beqz    $t1, rtc_ready
    nop

    li      $t1, 0xa55a
    sw      $t1, 0x3c($t0)

rtc_unlocked:
    lw      $t1, 0x3c($t0)
    bgez    $t1, rtc_unlocked
    nop

    li      $t1, 0x5835d001
    sw      $t1, 0x34($t0)

rtc_write_done:
    lw      $t1, 0($t0)
    andi    $t1, $t1, 0x80
    beqz    $t1, rtc_write_done
    nop

halt:
    b       halt
    nop
    .end _start
