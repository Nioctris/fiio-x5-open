# usb-mode-selector-v94

RAM-only diagnostic build tested on the first-generation FiiO X5 on
2026-07-19. This image is not a release candidate.

## Purpose

- Remove the duplicate `fiiox5_sd_cold_prime()` boot path.
- Keep MSC1 at the selected 18 MHz parent and `CLKRT=7` throughout init.
- Disable GPIO wire sampling in normal command polling.
- Restore stock-style `LPM=1` auto-clock setup.
- Add read-only CCLK, PLL, CP0 Count, AXP192 DCDC2, and PMIC temperature
  telemetry.

## Live result

The image booted from SDRAM and enumerated as Dev `0525:a4aa`. It returned to
the parked hwstub successfully after diagnostics.

```text
CLOCK busy=0 tickbusy=100 cclk=576000000 pll0=576000000 cpccr=03633310 cppcr0=60098520 count=ffffffff window=0
POWER ... dcdc2=0:1c:1400mV temp=0:753:42.8C adc2=0:80
SDSTATE d=0 msc=1 det=1 init=0 init_rc=-1 cmd=55 cmd_rc=0 blocks=0 stat=00004140 ireg=00002080 cmdat=00000001 clkrt=7 arg=00000000 msccdr=8000001f pd_fun=17103000 pd_sel=00001000 pd_dir=00000000 lpm=00000001 resp=0000000000 parse=18 r1=00000000
STORAGE d0=1 d1=0 root= mounted=
SECTOR0 rc=-1 sig=0000 bps=0 spc=0 reserved=0 fats=0 fat16=0 fat32=0
SYNC version=1 mounted=0 root=- max=134217728 window=512
```

The test confirms the slot/controller mapping and coherent clock/LPM setup,
but CMD55 still reaches the parser with a zero response. No volume mounts and
no card sector was written.

CP0 Count reads as `0xffffffff` on this live target, so both `busy=0` and the
status-bar CPU value in this artifact are invalid. CCLK/PLL and AXP192 readings
are valid read-only telemetry. A replacement CPU metric is required before the
next device image.

## Hashes

```text
d6c49807f6b4a87ffb076739d5a584c9bf085e05f307acfd6686e9649d2fa840  rockbox.elf
fa5d266f0602958a7d0c3491d6c781e304f763019eab9d7162c7fa6fc9a87b38  rockbox.x5
a71dc6ae02f366de3cd0988337ac9d280ac29253ffce0f9be0e4b4eb2705dfc9  rockbox.zip
```
