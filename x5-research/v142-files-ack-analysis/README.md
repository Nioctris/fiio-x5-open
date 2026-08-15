# v142 Files-ACK analysis

Date: 2026-07-24

Status: source/build/package reviewed and immutably packaged at
`artifacts/usb-mode-selector-v142-files-ack/`. Runs 1-2 stopped safely at failed
TF1 preflight. Run 3 passed healthy Dev TF1, idle DAC recorder initialization,
DAC→Files exact ACK/exclusive storage, read-only MSC/FAT32 sector0, Files→Dev
remount and a third exact recovery. v142 is narrowly accepted for that scope;
active recording and writes remain unqualified. No TF1 or NAND write was
performed. Live evidence is
`x5-research/v142-files-ack-live/`.

v142 is the first storage-correction candidate after exhausted v140. v141 is
reserved and blocked for the separately proposed DMAC diagnostic because the
available JZ4760B documentation does not prove the required clock-off access
semantics.

The live symptom was discriminating: Dev read the full TF1 capacity, FAT32
sector zero and mounted filesystem, while Files after DAC recorder
initialization reported `exclusive_requested=1`, `exclusive_enabled=0` and
`acks_remaining=1`. The recorder queue was registered for broadcasts but did
not implement the exclusive-storage ACK contract.

The final v142 implementation keeps the recorder registered, serializes private
START/STOP publication plus queue posts against Files, converts a raced
transient to terminal ERROR, finalizes/closes any active WAV before the exact
ACK, and remains disk-inactive through disconnect. The first source review
found the stale-STARTING race; the corrected independent rereview found no
blocker and returned SHIP for offline packaging.

See:

- `PLAN.md`
- `v125-reconstruction.md`
- `source-review.md` (first review/blocker)
- `source-rereview.md` (corrected SHIP verdict)
- `baseline-review.md`
- `package-review.md` (historical pycache blocker before cleanup)
- `final-package-gate.md` (clean 42-file/41-hash GO)

Final normal build:

```text
4e6ec3382b308426fff6e740e0a13dc86c1ca26f461785aaa997105655a5bfa3  rockbox.elf
23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1  rockbox.x5
8d64a9ff6e6e876fd7b79de032ae79a0a610b12816c5eaf2813c67ea2fa977be  rockbox.zip
```

Dev top-level mkdir/upload remains unqualified and deliberately outside v142.
No factory v5 package may use v142 as its final payload.
