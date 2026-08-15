# Public-release privacy and provenance audit

Audit date: 2026-08-15

## Result

The source tree, selected research evidence, and a small reviewed set of
compiled Rockbox examples were staged from the current working tree without
modifying the research archive. The staging policy is an allowlist: source,
methodology, and explicitly reviewed examples are copied; private session
state, unreviewed payloads, stock firmware, NAND captures, downloaded packages,
and build trees are omitted.

No obvious passwords, API keys, bearer credentials, cookies, or PEM private-key
blocks were found in the audited text. This is not a claim that arbitrary
future files or unreviewed binary history are safe; the final release gate must
scan the exact staged commit and its reachable objects again.

## Retained evidence

Selected build logs, verification output, reviews, hashes, and research notes
are retained after replacing workstation paths and identities with markers such
as `<LOCAL_PATH>`, `<WINDOWS_PATH>`, `<USBIPD_PATH>`, `<TEMP_PATH>`, `<BUSID>`,
`<GUID>`, `<IP>`, `<HOST_NAME>`, `<USB_INSTANCE>`, `<HOST_MOUNT>`, `<DISK_SERIAL>`,
`<SERIAL>`, and `<TOKEN>`. Public USB VID:PID values and firmware hashes are retained when
they describe the experiment rather than the host.

## Exclusions

The following classes are intentionally absent from this staging tree:

- `.pi/` and `.pi-subagents/` session/runtime data;
- private Git reflogs, hidden agent refs, and session transcripts;
- stock FiiO firmware, extracted stock files, NAND/X-Boot captures, and raw
  card/device images;
- generated build trees, unreviewed launchable firmware/packages, source
  snapshots, and raw binary live captures (the reviewed examples under
  `release/` are the explicit exception);
- downloaded PDFs, Debian packages, bundled toolchains, and vendor archives
  without an explicit redistribution decision; the pinned read-only NAND helper
  and volatile recovery stage under `release/` are narrow reviewed exceptions;
- experimental one-time token files;
- destructive NAND/card-format tooling pending an independent safety review.

## Required pre-push checks

Before the first public push:

1. Review the staged file list and `git diff --cached --stat` manually.
2. Run a secret scanner over text, archives, and binary strings in the exact
   staged tree; distinguish documented OTP examples and upstream test keys from
   credentials.
3. Scan all reachable Git history after replacing this shallow working clone
   with a complete history or explicitly documenting the boundary.
4. Check every retained third-party file for a compatible license and preserve
   notices.
5. Confirm that `.pi/`, `.pi-subagents/`, build output, and raw research paths
   are blocked by portable ignore rules.
6. Build the target offline and run the repository's source/image verifier.
7. Confirm the destination repository, branch, visibility, and collaborator
   settings before pushing. Never use a mirror push or push hidden refs.

## Checks performed on this candidate

- Python `compileall` over `x5-research/` passed with no retained bytecode.
- Applicable source/model checks for v142, v144, v145, S24, prebuffer,
  microframe, SFHI, and X5 Link passed.
- Historical PLL v130-v140 checks were not treated as current-release tests;
  they require retired source contracts or omitted raw records. USB-dependent
  tests were not run without the optional host dependency.
- A normal fiiox5 build was attempted outside the tree, but this environment
  has no `mipsel-elf-gcc` toolchain. The selected compiled examples are copied
  from immutable, previously verified artifacts; no new build claim is made.
- The selected compiled files were hash-checked and scanned for workstation
  paths, host identifiers, credential markers, and NAND-mutation indicators;
  no such residual was found in their strings. The exact v5 factory wrapper is
  documented as a one-run, read-only-first example.
- No hardware command or payload launch was performed during staging.

This report is evidence of the staging procedure, not a substitute for the
final review of the exact commit that will be published.
