# FiiO X5 LCD controller audit

This note records the cross-version stock-firmware audit used after the v33-v34
black-screen tests. The compared images were FW2.0/green, FW2.6, and FW2.7.

## Stock routines

| Image | Controller init | Data byte | Command byte | Panel init |
| --- | ---: | ---: | ---: | ---: |
| FW2.0/green | `0x800202f0` | `0x800210a4` | `0x80021040` | `0x80021110` |
| FW2.6 | `0x80021494` | `0x800226f0` | `0x80022788` | `0x80022ab4` |
| FW2.7 | `0x800212e4` | `0x80022540` | `0x800225d8` | `0x80022904` |

## Cold initialization order

Stock clears `LCD_CTRL.ENA`, builds its framebuffer descriptors, then writes:

1. `LCD_CTRL=0x20000005`.
2. Timing registers for a 360x400 physical output.
3. `LCD_CFG=0x9000008d` and `SLCD_CFG=0x00001100`.
4. `SLCD_CTRL |= 0x05`.
5. The complete OSD block, including `OSDC=0x001f`.
6. The LCD clock divider while the peripheral clock is gated.
7. `DA0=0x03ffff00` and `DA1=0x03ffff80`.
8. `LCD_CTRL |= ENA`, producing `0x2000000d`.
9. PF0/pinmux/PC9/PE4/PC18 setup and the 84-write panel routine.

Every stock cold/resume PIO panel transaction therefore runs with ENA set and
SLCD control bits 0 and 2 set. The architecture manual and independent Ingenic
drivers permit PIO with both clear, so this stock fact does not prove they are
required. It does correct the earlier claim that stock disables SLCD DMA before
cold panel commands; that occurs in the panel-off path, not cold init.

## Geometry and descriptors

Stock allocates a 400x360x32-bit framebuffer at physical
`0x03e80000..0x03f0ca00`. The physical panel window is X=60..419 and Y=0..399,
consistent with rotation `(x,y) -> (419-y,x)`.

The active descriptor heads are at `0x03ffff00` and `0x03ffff80`. Descriptor
DMA must not be enabled in Rockbox until those structures are reproduced in
owned RAM and every address/readback is validated. `LCD_CTRL.ENA=1` with
`SLCD_CTRL.DMA_EN=0` is the only bounded ENA-only experiment.

## Clock versions

FW2.6/FW2.7 request about 40.32 MHz and use `LPCDR=0x0d` with the preserved
576 MHz PLL. FW2.0 requests about 34.56 MHz and uses `LPCDR=0x0f`. The current
`0x0d` value is correct for FW2.6/FW2.7 but is not universal.

## Current evidence

PIO register semantics, byte order, GPIO mask, command bit 31, table contents,
and physical window all match stock closely enough that none explains total
darkness. The v34 static PE1-high test was not visible, but its saved GPIO
readback was never retrieved because USB reset recovery failed. The next
decisive observations are therefore:

1. v37 configured-bus reset survival, saved PE1/PF0 state, BUSY and PC pad
   transitions with the panel deselected.
2. v36 only if needed to isolate a v37 reset/reattach failure.
3. Only after those pass, an ENA-only A/B image with `SLCD_CTRL=0` and no DA.
4. Exact descriptors and DMA remain a later, separately reviewed experiment.

All experiments remain RAM-only. No NAND program or erase operation is part of
this plan.
