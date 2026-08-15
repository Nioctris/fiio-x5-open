# USB mode selector v116 — stock PA25 line mute

Date: 2026-07-19

Status: **cold PA25/recovery and local MP3/WAV playback accepted; line-out and remaining codecs pending**.

## Single firmware change

Change only the line-out mute GPIO from current Rockbox PB25 to stock PA25:

```text
GPIO_LINE_MUTE: (32 * 1 + 25) -> (32 * 0 + 25)
```

Independent raw-image disassembly proved the same PA25 set/clear operations in
stock FW2.0, FW2.6 and FW2.7. FW2.6 writes mask `0x02000000` to GPIOA DATS at
`0xb0010014` for mute and GPIOA DATC at `0xb0010018` for unmute; stock also
configures PA25 as GPIO output. The compiled v116 object emits the same port-A
mask/register operations.

PB25 is no longer touched by the X5 audio target. Its board function remains
unknown.

v115's protected allocator and v113's `mixer_reset()`/`audiohw_close()`
recovery are unchanged. Headphone mute PB12, headphone power PF5, analog rail,
PCM1792, PMIC, USB, storage, volume, stimulus, classifier and NAND behavior are
unchanged.

## Offline verification

- build: `build/usb-mode-selector-v116/`;
- six known pre-existing warnings only;
- `PORT VERIFICATION PASSED`;
- source and compiled object use GPIOA bit 25;
- v115 exact protected memory map remains;
- entry `0x80004000`, MIPS soft-float;
- zero undefined and NAND mutation symbols;
- all 39 codecs packaged.

## Artifact hashes

```text
7edaf6880efc13df81ab5bb2835d247d80fae2cf7493e58db979cdf4cb9ddb98  rockbox.elf
fb53e7490543d88f2f93b50590281c1c63291bf9c1008b172756c7aa23d1fb3f  rockbox.x5
1f474163923a0ea87f9ed290904a4d98881c3a416168095b6994a8852c3bad4b  rockbox.zip
```

## First live contract

1. Begin from a fresh physical ROM `601a:4760`, not inherited v115 hwstub GPIO
   state.
2. Run full self-test, park/hash the protected recovery stub, launch v116
   RAM-only as Dev.
3. With headphones connected but not worn, issue no tone/playback. Require no
   click train or sustained output.
4. Recover immediately with v113 audio quiesce and require silent `fee1:dead`.
5. Through hwstub, read GPIOA/B PIN/DAT/FUN/SEL/DIR. Require PA25 GPIO output
   latched high after close. Record PB25 without writing it.
6. Verify the full recovery stub hash after the run.
7. Only after no-tone acceptance may a separate low-volume playback/line-out
   test qualify the corrected path.

NAND remains untouched. Pair classification remains `UNKNOWN`.

## Cold no-tone live result

A fresh physical ROM `601a:4760` boot and exact-address self-test passed. The
full protected hwstub matched its audited SHA before launch. v116 launched
RAM-only as Dev, TF1 mounted, and no tone/playback/active PMIC command ran.
Recovery returned `fee1:dead`, protocol 4.3, with the full stub identical
before/after and matching its audited SHA.

Fresh-ROM hwstub baseline had PA25/PB25 as inputs with low latches. After v116
`audiohw_close()`:

```text
PA25 DAT=1 DIR=1 FUN=0 SEL=0
PB25 DAT=0 DIR=0 FUN=0 SEL=0
```

Thus v116 commands stock PA25 and does not command PB25. PA25 `PXPIN` remained
low in five stable reads despite the high output latch; this requires later
electrical interpretation and prevents claiming line-out qualification. With
headphones connected, the user confirmed no click, buzz or other output during
the no-tone boot/recovery.

Status: accepted for cold no-tone pin-command and protected recovery behavior.
A separate low-volume line-out/audio test is still required before claiming
functional line mute.

## Controlled local playback result

v116 was launched again through full byte verification with the protected stub
parked. The user played local MP3 and WAV files from mounted TF1 using multiple
headphones and reported correct playback with no clicks, distortion or lockup.
The player was not physically reset: controlled recovery returned `fee1:dead`
and hwstub 4.3. The entire post-playback `0x3194`-byte stub matched the audited
binary and SHA-256 exactly.

Post-playback close retained PA25 GPIO output/latch high and left PB25
uncommanded. MP3/WAV are accepted for this bounded run. FLAC, AAC/M4A, Opus,
seek/rate-transition depth, extended playback and line-out remain pending.

After controlled recovery validation, v116 was uploaded and fully verified once
more, then left running RAM-only as Dev `0525:a4aa` for ordinary user testing.
Physical power-off removes both firmware and the parked recovery stub.
