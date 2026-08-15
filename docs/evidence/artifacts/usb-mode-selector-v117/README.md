# USB mode selector v117 — fixed DAP gain, media HID and X5 Link

Date: 2026-07-20

Status: **offline-only; built, adversarially reviewed and packaged; never launched; native Windows and hardware validation pending**.

v116 remains the latest live audio/recovery baseline. This artifact does not supersede it.

## Purpose

v117 changes only the DAC profile to use fresh PID `0525:a4b0` and expose:

- UAC1 adaptive PCM OUT with no Feature Unit, so USB controls cannot alter Rockbox/PCM1792 hardware gain;
- non-boot HID Consumer Control for Play/Pause, Next, Previous, Stop, Fast Forward and Rewind, with no host volume/mute usages;
- 64-byte report-ID-4 `X5 Link` Feature reports for transactional UTF-8 metadata, state and timeline data over EP0, separate from PCM.

Dev, Files and Charging identities remain unchanged. Metadata is never embedded in audio.

## Review fixes

Three adversarial reviews initially blocked release. The final source:

- rejects short or errored EP0 OUT data stages while preserving control-IN response capacity;
- poisons a metadata transaction after any semantic error until a fresh RESET;
- validates complete UTF-8 fields before COMMIT and rejects invalid scalars/noncharacters;
- accepts exactly one Playing/Paused/Stopped state;
- keeps HID inactive until configuration and serializes endpoint submission with disconnect;
- rejects malformed UAC direction, length, opcode and unadvertised sample-rate requests;
- bounds autonomous GSMTC strings by UTF-8 bytes and detects cleared publication across reconnect/reset;
- executes the six-test host suite from the static verifier.

The final independent rereview reported **no remaining release blockers**. Native Windows and target behavior remain unqualified.

## Offline evidence

- build: `build/usb-mode-selector-v117/`;
- ELF32 little-endian MIPS R3000, entry `0x80004000`, soft-float;
- no undefined symbols;
- no NAND write/erase/program/flash symbol found;
- protected recovery map and audited hwstub hash passed;
- 39 codecs packaged; ZIP embeds the exact current image;
- `X5_LINK_SELF_TEST_OK reports=9 report_size=64`;
- six host unit tests passed;
- final `PORT VERIFICATION PASSED`.

Final files:

```text
9e1593de2d681ba62f774d28539190e7a3e319a737a6d26ad129bcd77cb1c1df  rockbox.elf
9386f3a6f1f5f34817cf8f73e3660e708e51be207d360d03914c7aa5a9bd1efa  rockbox.x5
289d67fa43d6b2e875b4d074a840b538997e0fb5563cdec8c28134a2fca2e8cc  rockbox.zip
```

Sizes are 1,374,908 B ELF, 1,141,108 B X5 and 3,058,930 B ZIP.

## Safety and live contract

Do not flash or write NAND. A future test must be RAM-only:

1. start from physical ROM, run the validated self-test and park/hash the audited recovery hwstub;
2. upload and compare every byte of `rockbox.x5` before jumping to `0x80004000`;
3. require `0525:a4b0` Audio + Consumer + vendor HID enumeration;
4. test fixed hardware gain, local-only volume, all media controls, 44.1/48 kHz PCM, metadata boundaries, malformed transactions and reconnect resend;
5. perform controlled audio-quiesced recovery and compare the complete 12,692-byte stub to SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.

No hardware launch, card write or NAND mutation occurred while creating this artifact.
