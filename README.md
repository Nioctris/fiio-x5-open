# Rockbox for the FiiO X5 (first generation)

This is a fork of [shaggitza/fiio-x5-open](https://github.com/shaggitza/fiio-x5-open)
that turns the research port into a player for daily use. Rockbox runs from RAM:
the stock firmware loads it from a memory card, and the player's internal NAND is
never written. Without the card, or without holding **Shortcuts** at power-on,
the player starts its stock firmware as usual.

Work happens on the `x5` branch. `main` mirrors the original repository.

## What works

Checked on one player with stock firmware 2.7:

- local playback with the stock clock settings, confirmed at 44.1 kHz; 48, 88.2
  and 96 kHz are enabled too;
- both card slots;
- asynchronous USB DAC (UAC2, 16-bit, up to 96 kHz), no audio lost in
  50 minutes with a Linux PC; also works with an Android phone and with
  Windows 11, without installing a driver;
- a DAC screen with level meters, a menu on a held center button and recording of
  the USB stream;
- the display, a full frame in 14 ms;
- USB modes Files, Charging, DAC and Dev;
- power off (hold Power), reboot (hold Shortcuts and Power), and control of USB charging and input current.

## What does not work yet

- 24-bit output, 176.4 and 192 kHz, S/PDIF output;
- detecting headphones or an unplugged USB cable;
- plugins, which are disabled for this target;
- installation in NAND, which is not planned.

## Building and installing

[`x5-research/BUILD.md`](x5-research/BUILD.md) covers the toolchain and the build.
The result has to be wrapped into `factory.x5`: use
[`x5-research/sd-factory-loader-v5`](x5-research/sd-factory-loader-v5) and update
the image size, its SHA-256 and the recovery stub's location for your build. Copy
`factory.x5` and the complete `.rockbox` directory **from the same build** to the
first card, then hold **Shortcuts** while turning the player on.

There are no ready-made packages of this fork yet. The files in
[`release/`](release/) are the original author's and older than the list above.

[`CHANGELOG.md`](CHANGELOG.md) lists the changes, and
[`x5-research/HARDWARE.md`](x5-research/HARDWARE.md) describes the hardware.

Everything below is the original author's README. Its status notes describe their
last version, not this fork.

---

# FiiO X5 Research Clone

> An AI-assisted, public research snapshot for the first-generation FiiO X5.

This repository collects the source, tools, experiments, evidence, and
selected compiled examples used to investigate a Rockbox-based port for the
FiiO X5 with the Ingenic JZ4760B. It is aimed at people who own this player
and want to reproduce or extend the research on their own hardware.

This is deliberately a **standalone public research clone**, not an upstream
Rockbox fork, a synchronized mirror, an official Rockbox project, a FiiO
firmware replacement, or a general-purpose music-player distribution. It is
not affiliated with Rockbox or FiiO, and it makes no promise to track upstream
Rockbox or to provide a supported end-user release.

## Project origin: openly AI-assisted

The X5-specific implementation and research record were developed with AI as
a primary engineering assistant. AI was used extensively for planning, code
and patch generation, reverse-engineering notes, test design, log analysis,
release packaging, privacy review, and documentation. This is stated
explicitly rather than presented as conventional human-only authorship.

The human operator supplied the hardware, chose and authorized experiments,
reviewed changes and evidence, and made the final publication decisions. The
imported Rockbox code retains its upstream authorship and licensing. AI
assistance is not a correctness guarantee: inspect the source, hashes,
contracts, and hardware procedure before running anything.

## What this repository contains

- the FiiO X5 target configuration and Rockbox-based source;
- ROM, hwstub, USB transport, diagnostics, verification, and focused tests;
- reverse-engineering notes and sanitized live evidence;
- chronological candidate/build status in
  [`x5-research/BUILD_STATUS.md`](x5-research/BUILD_STATUS.md);
- selected, hashed compiled examples in [`release/`](release/);
- a reviewed SD-factory trial in
  [`docs/TRY_SD_FACTORY.md`](docs/TRY_SD_FACTORY.md);
- a bounded, read-only NAND data-page capture procedure in
  [`docs/DUMP_NAND_READONLY.md`](docs/DUMP_NAND_READONLY.md).

The public release intentionally excludes AI session data, `.pi` and
`.pi-subagents` directories, private host metadata, one-time tokens, generated
build trees, and unreviewed raw payloads. FiiO stock firmware and historical
raw NAND captures are not required to build the source and are not included in
this public staging set.

The current build and hardware procedures are written for native Linux. Some
retained evidence files preserve the original Windows/WSL commands and host
context because they are historical experiment records; use the current
procedures above rather than copying commands from those old logs.

## Current scope

The hardware work is experimental and narrowly qualified. The evidence covers
RAM execution and selected live paths, including an accepted 48 kHz UAC2 path,
a selected S24 transport path, Files/Dev storage experiments, and one
reviewed autonomous SD-factory launch. It does **not** establish a permanent
installation, general stability, repeated cold-boot reliability, bit-perfect
audio, 192 kHz, DSD, recording, TF2/dual-card support, or safe storage writes.

The canonical status, accepted scope, rejected candidates, hashes, and
remaining blockers are in `x5-research/BUILD_STATUS.md`. Do not infer a new
capability from a filename or from a successful build alone.

## Start here

1. Read [`PUBLIC_RELEASE.md`](PUBLIC_RELEASE.md) for the publication boundary
   and safety rules.
2. Read [`X5_PROJECT.md`](X5_PROJECT.md) for the project context.
3. Read [`x5-research/BUILD.md`](x5-research/BUILD.md) and
   [`x5-research/LIVE_BRINGUP.md`](x5-research/LIVE_BRINGUP.md) before any
   hardware work.
4. Check the exact candidate contract and hash in
   [`x5-research/BUILD_STATUS.md`](x5-research/BUILD_STATUS.md).
5. For the reviewed SD route, use only
   [`docs/TRY_SD_FACTORY.md`](docs/TRY_SD_FACTORY.md).
6. For a bounded NAND read, use only
   [`docs/DUMP_NAND_READONLY.md`](docs/DUMP_NAND_READONLY.md).

## Build the source

Use the verified Rockbox MIPS soft-float toolchain externally. Keep generated
output out of the source tree:

```sh
export PATH=/opt/rockbox-toolchain/bin:$PATH
./tools/configure --target=fiiox5 --type=normal
make -j"$(nproc)"
```

The build produces a candidate; it does not prove that the candidate is safe
or hardware-qualified. Run the applicable verifier and focused tests before
considering a launch. A normal build requires the target cross-compiler; the
public staging audit environment did not have `mipsel-elf-gcc` available.

## Compiled examples

`release/README.md` describes each selected output and its exact status. The
important distinction is:

- `rockbox-*.zip` is the `.rockbox` runtime tree;
- `rockbox-*.x5` is a RAM-transport payload for the matching reviewed host
  procedure;
- `release/sd-factory-v5/factory.x5` is the one specific SD/X-Boot wrapper;
- an arbitrary `.x5` must never be renamed to `factory.x5`.

For the SD example, copy only the exact reviewed `factory.x5` to the root of
TF1, keep TF2 absent, hold the upper-left **Shortcuts** key while applying
power/USB, perform read-only checks first, and recover promptly to hwstub.
The complete sequence and return-to-stock procedure are in
[`docs/TRY_SD_FACTORY.md`](docs/TRY_SD_FACTORY.md).

## Read-only NAND research

The repository includes a pinned helper and volatile DDR→hwstub stage so a
researcher can reproduce the bounded X-Boot page capture through hwstub. The
procedure reads pages `0x400..0x5ff` twice and compares the results. It does
not program or erase NAND, and it is not a complete backup: OOB, bad-block
reconstruction, and full ECC handling are outside its scope.

Read [`docs/DUMP_NAND_READONLY.md`](docs/DUMP_NAND_READONLY.md) in full. Never
replace its helper with an unreviewed binary, and never use a stock updater or
a write/erase command while investigating NAND.

## Hardware safety boundary

This project is RAM-first and recovery-first:

- never flash, program, erase, or format NAND or a card for an experiment;
- never run `x5.fw`, `sys.bin`, or an unreviewed updater package;
- preserve a verified ROM recovery path before launching a candidate;
- verify USB VID:PID, payload hash, load address, and recovery state every time;
- do not treat a missing USB identity as evidence about SD or NAND;
- stop when the observed identity or descriptor differs from the contract.

The host tools can upload RAM, switch USB modes, and in some paths write
removable storage. They are not automatically invoked by a build and must not
be run blindly against an unspecified device.

## Reproducibility and contributions

Research claims should include the candidate version, exact change, build and
artifact paths, hashes, offline checks, live identity, hardware authorization,
and remaining limitations. Add that record to `x5-research/BUILD_STATUS.md`.
Keep `.pi` session data, local paths, credentials, device identifiers, and
unreviewed binaries out of commits.

Contributions that improve the X5 evidence, safety checks, documentation, or
reproducibility are welcome. Generic Rockbox fixes belong upstream; this
repository is not intended to replace the upstream Rockbox project.

## Licensing and disclaimer

Rockbox source files retain their upstream notices. Review `COPYING` and the
per-file notices for Rockbox, codecs, documentation, and third-party assets
before redistributing modified source or binaries. This repository does not
grant rights to FiiO firmware or other vendor material.

Everything here is provided for hardware research, without warranty. You are
responsible for your device, your cards, your host system, and every command
you run.
