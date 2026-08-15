# usb-mode-selector-v95

RAM-only diagnostic build tested on the first-generation FiiO X5 on
2026-07-19. The player returned to the parked hwstub after the test.

## Changes from v94

- Read all three `MSC_RES` words before clearing `END_CMD_RES`.
- Capture command `STAT/IREG` before W1C and `IREG` after W1C.
- Replace unavailable CP0 Count accounting with TCU2 scheduler-idle timing.
- Validate asynchronous TCNT2 reads with `TSTR.REAL2` and count invalid reads.

## Live result

```text
CLOCK busy=5 idle=95 cclk=576000000 pll0=576000000 cpccr=03633310 cppcr0=60098520 tcu2=001c30ed idle_ticks=89046 tstr=00060000 invalid=0
SDSTATE d=0 msc=1 det=1 init=0 init_rc=-1 cmd=55 cmd_rc=0 blocks=0 stat=00004140 ireg=00002080 cmdat=00000001 clkrt=7 arg=00000000 msccdr=8000001f pd_fun=17103000 pd_sel=00001000 pd_dir=00000000 lpm=00000001 pre=00004940/00002084 post=00002080 resp=0000000000 parse=18 r1=00000000 bb=0/0 c55=000000000000 c41=000000000000 ocr=00000000 res=0000/0000/0000
STORAGE d0=1 d1=0 root= mounted=
SECTOR0 rc=-1 sig=0000 bps=0 spc=0 reserved=0 fats=0 fat16=0 fat32=0
SYNC version=1 mounted=0 root=- max=134217728 window=512
POWER ... dcdc2=0:1c:1400mV temp=0:794:49.3C adc2=0:80
CLOCK busy=4 idle=96 cclk=576000000 pll0=576000000 cpccr=03633310 cppcr0=60098520 tcu2=001c7e56 idle_ticks=89730 tstr=00060000 invalid=0
```

`END_CMD_RES` was present before W1C (`IREG=0x2084`), but the response FIFO
was already zero. Moving the clear after `MSC_RES` therefore did not fix CMD55
and cleanly falsified that hypothesis. No volume mounted and no card sector was
written.

TCU2 accounting is live-valid: both samples had `invalid=0`, measured 95-96%
scheduler idle time, and reported 4-5% CPU busy instead of the former synthetic
100%. The core still runs at a static 576 MHz and 1.400 V. The AXP192 internal
sensor increased from 42.8 C in v94 to 49.3 C by the end of this session.

## Hashes

```text
0b980a4ef4e4b7f7b27002e9519c10ff43e623de5c942840c7f2fb1f495c454a  rockbox.elf
64af981ec0fc00f0d7c709a2c511d608323ee20d29568248eb6c524b1b22a32f  rockbox.x5
16d9b25fbac9b8813a241d726e879b164f79c587e0682e5999472c7771d5f79e  rockbox.zip
```
