# v142 Files-ACK plan

Date: 2026-07-24

## Scope

Use the accepted v125 behavior baseline and change only the recorder's
exclusive-storage lifecycle. Keep v141 reserved and blocked for the separate
DMAC documentation gate. Do not change Dev filesystem behavior, factory
loading, storage drivers, USB descriptors/PIDs, audio formats/clocks, LCD,
DMAC, PLL, MCLK, BCLK, OSS or NAND code.

## Required behavior

The recorder queue remains registered for system broadcasts because it can own
an SD-backed WAV. On `SYS_USB_CONNECTED` it must:

1. prevent START/STOP state publication and private queue posting from racing
   Files;
2. make any private command that will be consumed by the disconnect wait reach
   a terminal state;
3. stop, drain, finalize, fsync and close any active WAV;
4. acknowledge the exact `event.data` sequence only after releasing storage;
5. perform no recorder disk access until `SYS_USB_DISCONNECTED`.

## Offline gates

- reconstruct and audit the effective v125 build;
- focused idle/active/START-race/finalization-failure model and structural test;
- normal and bootloader builds in new versioned directories;
- full port verifier, ZIP/image equality, entry/ABI/undefined/NAND audits;
- prove direct24/PLL/MCLK/BCLK/OSS24/DMAC diagnostics are absent;
- compare every object with the v125 reconstruction;
- independent source rereview before immutable packaging;
- independent package/manifest review before any hardware request.

## Live gate (not authorized by this plan)

RAM-only only: park and hash the full recovery stub, upload/read back the full
v142 image, prove healthy Dev TF1, initialize DAC/recorder without recording,
switch DAC to Files, require `exclusive_requested=1`,
`exclusive_enabled=1`, `acks_remaining=0`, read capacity/sector0 through MSC,
return Files to Dev and prove remount/sector0, then recover and compare all
12,692 protected bytes. A separately authorized active-recording transition
may follow only after the idle contract passes.

No card write, factory bundle, Dev mkdir work, `sdprobe`, NAND operation or DMAC
experiment belongs in v142.
