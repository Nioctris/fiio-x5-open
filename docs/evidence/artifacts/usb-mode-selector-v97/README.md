# usb-mode-selector-v97

RAM-only FiiO X5 SD power-sequencing candidate built on 2026-07-19. This
artifact must never be written to NAND. It is intended only for upload through
the USB ROM / parked-hwstub recovery chain.

## Single hardware hypothesis

Stock firmware enables the common SD supply/load switch on PF7 before either
MSC controller initializes. v97 reproduces that missing board step and keeps
the rest of the first data-path validation bounded:

- configure PF7 as GPIO output/no-pull and drive it high before `sd_init`;
- wait 10 ms before MSC clock, pinmux, and controller initialization;
- mux the complete MSC1 PD20..PD25 and MSC0 PE20..PE23/PE28/PE29 groups;
- use PIO rather than the inherited unstable SD DMA path on FiiO X5;
- expose read-only PF7/card-detect telemetry through Dev command `sdpower`.

The exact candidate delta from v96 is preserved as `source-v97.patch`.

## Offline acceptance

- built with mipsel-elf GCC 9.5.0 / binutils 2.38;
- ELF entry is `0x80004000`;
- ELF is MIPS32 little-endian with GNU soft-float ABI;
- no undefined symbols;
- no linked NAND program/write/erase/flash entry point;
- `git diff --check` passed for the candidate and verifier files;
- `x5-research/verify-port.py` reported `PORT VERIFICATION PASSED`;
- selector ZIP embeds the exact standalone `rockbox.x5` image.

The compiler emitted only the pre-existing unused-function warnings in the
PLL/LCD diagnostic code. Exact build and verifier output are in `build.log`
and `verify-port.log`.

## First live test contract

1. Confirm USB ROM `601a:4760` and run the validated self-test/prepare chain.
2. Park recovery hwstub at `0x82000000`.
3. Confirm the test card is in TF1 / drive 0 (`PB24` low); the first
   `sdstate` and `sector0` contract intentionally targets drive 0 only.
4. Upload and verify the complete image at `0x80004000`, then jump from RAM.
5. On Dev `0525:a4aa`, run exactly:

```text
ping
sdpower
sdstate
storage
sector0
fs-info
```

6. Do **not** run `sdprobe`; it changes pin state and invalidates the normal
   production-path observation.
7. Return to the parked recovery hwstub with Dev command `hwstub`.

Expected PF7 telemetry: `FUN=0`, `SEL=0`, `DIR bit7=1`, `DAT bit7=1`, and
`PIN bit7=1`. Card detect PB24/PB26 is active-low. All diagnostic commands are
read-only; no card-sector or NAND write is requested.

## Live result

The first RAM-only run completed successfully on 2026-07-19 and returned to
the parked recovery hwstub. Dev enumerated as `0525:a4aa`.

```text
PONG tick=2295
SDPOWER pb_pin=bcd0e3fc pf_pin=00000ff7 pf_dat=000002a1 pf_fun=00000000 pf_sel=00000000 pf_dir=000002a1 pf_pe=00000ff1
SDSTATE d=0 msc=1 det=1 init=1 init_rc=0 cmd=24 cmd_rc=0 blocks=122191872 stat=00000040 ireg=00002040 cmdat=00000419 clkrt=0 arg=00003a64 msccdr=80000017 pd_fun=17f03000 pd_sel=00001000 pd_dir=00000000 lpm=00000001 pre=00000940/00002044 post=00002040 resp=1800000900 parse=0 r1=00000120 bb=0/0 c55=000000000000 c41=000000000000 ocr=00000000 res=1800/0009/0900
STORAGE d0=1 d1=0 root=/<microSD0>/ mounted=<microSD0>(v0,d0,p0)
SECTOR0 rc=0 sig=55aa bps=512 spc=64 reserved=34 fats=2 fat16=0 fat32=14913 p0=00:0:0 p1=00:0:0 p2=00:0:0 p3=00:0:0
SYNC version=1 mounted=1 root=/<microSD0> max=134217728 window=512
```

PF7 satisfied the expected state: GPIO function/select were clear and bit 7
was high in direction, data, and physical pin state. Drive 0 initialized on
MSC1 with the controller-proven `MSCCDR=0x80000017`, exposed 122,191,872
blocks, mounted its FAT32 volume, and returned a valid sector-zero signature.
This validates the v97 production path and identifies the missing PF7 power
sequence as the material cold-boot fix.

The read-only diagnostic commands did not request a write. However, `sdstate`
reported last command `cmd=24` with success, so normal Rockbox startup/filesystem
activity had issued an SD single-block write before telemetry was captured.
This must not be described as a no-card-write run. No NAND write/erase/flash
operation was linked or executed.

The initial orchestrator invocation encountered a harmless usbipd attach race
after hwstub had already enumerated; the self-test and launch were resumed
manually from that verified hwstub. Exact output is preserved in
`live-launch.log` and `live-diagnostics.log`.

## Hashes

```text
dd78e68d488d2d827a79bbe35e1565fde8fda0c7ee2b51a7660f8564630b651b  rockbox.elf
18d0576fa6e937b9b485c2ba279c0dea3ef26d9707e17291eb5ded8b8d359cbc  rockbox.x5
d6c8a86e32d62aefc2234a3352f3ae56c78fe6aa9edd0aec7d055b793010abbf  rockbox.zip
```
