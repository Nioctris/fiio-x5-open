# USB mode selector v115 — protected recovery allocation

Date: 2026-07-19

Status: **prompt live/hash test accepted; long memory-pressure soak pending**.

## Single firmware change

For FiiO X5 only, the linker now caps the single-region core/audio allocator at
`0x81fff000` and asserts that the firmware image ends below it. This leaves a
4 KiB lower guard before the existing recovery hwstub at `0x82000000`.

```text
_end / audiobuffer  0x80347f7c
new audiobufend      0x81fff000
lower guard          0x81fff000..0x82000000
parked hwstub        0x82000000..0x82003194
codecbuf             0x83e00000
pluginbuf            0x83f00000
```

The core/audio arena is reduced to 28.715 MiB. Codec and plugin addresses,
all recovery callers, hwstub binary and host protocol remain unchanged. This
is an allocator boundary, not an MPU barrier; it protects against legal
buflib/playback allocations, not an arbitrary bad DMA pointer.

There is no audio lifecycle, PMIC, GPIO, USB, storage, stimulus, classifier,
volume or NAND change relative to v114.

## Offline verification

- build: `build/usb-mode-selector-v115/`;
- six known pre-existing warnings only;
- `PORT VERIFICATION PASSED`;
- ELF map has exact values above;
- no ELF LOAD segment overlaps `0x81fff000..0x83e00000`;
- audited hwstub size `0x3194 <= 0x4000`, SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`;
- entry `0x80004000`, MIPS soft-float;
- zero undefined and NAND mutation symbols;
- all 39 codecs packaged.

## Artifact hashes

```text
c202a995683de26e6f4f43b7fc222140e0a7d919d0254b342a4b422a42987e89  rockbox.elf
857df96f8e07a0b3376ae56e54c542426d519a9c1686db35a6efbb26b8ab745d  rockbox.x5
915055a2bf15fddb777d46014f81f69fa22352f1e97196119674d62f35e29c8f  rockbox.zip
```

## First live contract

1. Start from ROM `601a:4760`; run full DDR/load-address self-test.
2. Park the audited hwstub at `0x82000000`.
3. Read all `0x3194` bytes before Rockbox and require the audited SHA-256.
4. Launch v115 RAM-only as Dev; confirm TF1 and basic monitor operation.
5. Run no tone, active PMIC probe, playback or long soak in this first test.
6. Request immediate v113 audio-quiesced recovery.
7. Require `fee1:dead`, hwstub 4.3, then read all `0x3194` bytes again and
   require exact SHA/cmp identity.
8. Only after prompt acceptance may separate long playback/DAC/Files memory
   pressure sessions test robustness.

NAND remains untouched. Pair classification remains `UNKNOWN`.

## Prompt live result

Starting from ROM `601a:4760`, the full DDR/exact-load-address self-test
passed. The audited hwstub was parked at `0x82000000`; all `0x3194` bytes were
read back before Rockbox and matched SHA-256
`e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

v115 launched RAM-only as Dev `0525:a4aa`. `ping`, TF1 mount and `fs-info`
passed; no tone, active PMIC probe, playback or soak was run. Immediate
recovery returned `fee1:dead`, hwstub 4.3 responded, and the full post-recovery
stub read matched both the pre-read byte-for-byte and the audited SHA-256.

Status: accepted for prompt protected recovery. Long playback/DAC/Files memory
pressure remains unqualified and is a separate future test.
