# SD factory Rockbox v5 plan

Date: 2026-07-24

## Purpose

Package the exact live-qualified v142 `rockbox.x5` as a new RAM-only stock
X-Boot `factory.x5`, following the accepted v3 factory-loader algorithm and v4
layout precedent. This responds to the user's explicit request to place v142 on
TF1. It does not install or alter NAND.

## Single integration delta

Relative to v4, change only the embedded Rockbox size and SHA-256 to exact v142.
Keep recovery source `0x8011c000`, the first 4-KiB aligned address after v142's
exclusive end `0x8011bb74`. Keep all loader control flow, bounded MSC1 stop,
PD20..PD25 isolation, PF7-low integrity/copy window, PF7-high handoff, recovery
destination/hash and cache/jump order unchanged. Source comments may be updated
without compiled effect.

## Offline gates

- exact immutable v142 and audited recovery input size/hash pins;
- host SHA vectors and wrong-input refusal;
- independent XOR decode/roundtrip, exact zero padding and non-overlap;
- MIPS32 LE/O32 soft-float entry/segment/relocation/undefined/NAND audits;
- v4→v5 source and disassembly comparison;
- prove the only compiled instruction change is the Rockbox length immediate;
- clean package manifest, no bytecode, independent package review;
- new immutable `artifacts/sd-factory-rockbox-v5/` only.

## Deployment gate

After package GO, preserve/hash the existing card state if present, ensure no
competing trigger name exists, copy the reviewed `factory.x5` transactionally,
flush/unmount, reattach read-only and verify exact size/hash. The user has
requested this TF1 copy. Copying is not authorization for a cold factory launch.

## Later cold-launch gate

Separate explicit authorization is required. TF2 must be physically absent.
Require autonomous TF1 capacity/FAT32/mount, read-only sector0, prompt exact
recovery, and normal stock boot after card removal. No playback, recording,
`sdprobe`, card write, NAND operation or unrelated experiment belongs in the
first cold run.
