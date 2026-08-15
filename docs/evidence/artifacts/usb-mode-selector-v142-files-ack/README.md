# USB mode selector v142-files-ack — recorder exclusive-storage lifecycle

Date: 2026-07-24

Status: **offline-verified, immutably packaged and never launched**.
No hardware, TF1 or NAND operation was performed while creating this package.

## Why this candidate exists

The current unidentified SD payload could read and mount TF1 in Dev: 122,191,872
sectors, valid FAT32 sector zero and signature `55aa`. After the DAC screen had
initialized its persistent recorder queue, Files instead exposed zero-byte LUNs.
The read-only X5M2 state was exact:

```text
exclusive_requested=1
exclusive_enabled=0
acks_remaining=1
```

`usb_recorder_queue` was registered for system broadcasts but its thread did
not handle `SYS_USB_CONNECTED` or send the sequence-matched acknowledgement.
The USB core cannot enable exclusive raw storage until every registered queue
releases storage and acknowledges. The failure is therefore a firmware
lifecycle defect, not an SD-card read failure.

## Baseline and single change

v142 reconstructs the accepted v125 behavior baseline:

- recorder-enabled adaptive UAC2, 16-bit stereo;
- 44.1/48/88.2/96 kHz only;
- DAC PID `0525:a4b6`;
- HS MPS 52 at 125 us and sequential eight-completion grouping;
- v123 prebuffer policy, v124 telemetry, v125 transport behavior;
- no direct S24, 176.4/192 kHz, PLL/MCLK/BCLK/OSS24/DMAC experiment.

Exactly one linked object differs from a clean v125 reconstruction:
`apps/fiiox5_usb_ui.o`. The recorder queue remains broadcast-enabled because it
can own an SD-backed WAV. Its corrected contract is:

1. STARTING/STOPPING publication and private queue posting are atomic against a
   Files storage lock.
2. If CONNECT was already ahead in the queue, the transient command which the
   disconnect wait will consume is converted to terminal ERROR.
3. An active WAV is stopped, drained, header-finalized, fsynced and closed;
   close/finalization failure is published before acknowledgement.
4. The exact `event.data` sequence is acknowledged only after storage release.
5. No recorder command or disk access occurs until `SYS_USB_DISCONNECTED`.

The first independent review found the stale-STARTING race. The implementation
and focused model were corrected; independent rereview found no blocker and
returned SHIP for offline packaging.

## Offline verification

Final clean builds:

- application: `build/usb-mode-selector-v142-files-ack-final/`;
- checked stage-2 bootloader: `build/fiiox5-bootloader-v142-files-ack-final/`.

Passed:

- focused idle/active/Files-lock-first/queued-START/finalization-failure test;
- microframe and prebuffer tests;
- X5 Link unit/self-tests;
- full `verify-port.py` (`PORT VERIFICATION PASSED`);
- all 615 object paths compared with the v125 reconstruction: only
  `apps/fiiox5_usb_ui.o` differs;
- ELF entry `0x80004000`, MIPS soft-float, no undefined symbols;
- no NAND write/erase/program symbol;
- no direct24/PLL/MCLK/BCLK/OSS24/DMAC diagnostic symbol;
- ZIP embeds the exact standalone X5 image; 212 entries and 39 codecs;
- final `make -q` clean for application and bootloader.

The clean application build has six inherited unused-function warnings
(`pll0_init` and five LCD diagnostic helpers). The bootloader has the same plus
inherited `wheel_sample`. No new recorder warning occurred.

## Hashes and sizes

```text
4e6ec3382b308426fff6e740e0a13dc86c1ca26f461785aaa997105655a5bfa3  rockbox.elf   1,380,380 bytes
23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1  rockbox.x5    1,145,716 bytes
8d64a9ff6e6e876fd7b79de032ae79a0a610b12816c5eaf2813c67ea2fa977be  rockbox.zip   3,046,629 bytes
e055b4f072ef9818a91b388f2de518a0d4626ad24963113edb5ab4893de27ddf  bootloader.elf 160,668 bytes
0b9b21346c9ccc29d6c8bd6684eaee2676fca1ac705a9e456ab3269dcd91980f  bootloader.bin 130,120 bytes
```

`bootloader.bin` is an audited build dependency only. It is not a USB-ROM stage
and must not be written to NAND or launched as the v142 application.

## RAM-only live contract (separate explicit authorization required)

1. Confirm the current USB identity and ensure no experimental payload is
   running. Use the validated ROM → DDR → hwstub 4.3 chain if a fresh physical
   reset is required.
2. Read and compare all 12,692 protected recovery bytes, then park the exact
   recovery stub at `0x82000000`.
3. Upload and read-compare all 1,145,716 bytes of `rockbox.x5` at `0x80004000`;
   enter only at `0x80004000`.
4. In Dev `0525:a4aa`, require mounted TF1, 122,191,872 sectors, valid sector0
   and FAT32. Do not issue `sdprobe` and do not write a test file.
5. Enter DAC `0525:a4b6` once so the recorder queue is initialized. For the
   first run do not start playback or recording.
6. Switch specifically DAC → Files `0525:a4af`. Through read-only X5M2 require
   `exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0`.
7. Require TF1's exact capacity and valid read-only sector0 through MSC; TF2
   remains the expected empty second LUN. Only after WSL checks pass may the
   device be detached for a native Windows read-only mount check.
8. Return Files → Dev; require TF1 remount, capacity and sector0 again.
9. Request controlled hwstub recovery immediately and compare all 12,692
   protected bytes with the pre-launch and audited stub.
10. Stop on a missing ACK, zero-byte TF1, I/O error, lost UI/USB, unexpected
    file creation, recovery mismatch or any need for destructive storage work.

A later active-recorder transition requires another explicit authorization and
must validate the finalized WAV header/size before Files ownership. It is not
part of the first gate.

## Explicit exclusions

- v141 DMAC work remains documentation-blocked and is absent.
- Dev top-level mkdir/fs-put remains broken and belongs only to separately
  modeled/reviewed v143.
- No `factory.x5`/factory-v5 bundle is included or authorized.
- No NAND read/write/erase/program/flash, formatting, raw FAT mutation,
  `sdprobe`, `fast-on`, 192-kHz stream or DMAC experiment is permitted.
- v142 does not broaden v125's audio claims and is not called stable/accepted
  until the live Files/remount/recovery contract passes.
