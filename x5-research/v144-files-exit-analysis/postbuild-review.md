# v144 Files local-exit post-build review

Date: 2026-07-25

Verdict: **GO for offline packaging only.** This does not authorize hardware,
card writes, a factory bundle, or a live claim. Packaging must use only
`build/usb-mode-selector-v144-files-exit/` and
`build/fiiox5-bootloader-v144-files-exit-b/`; it must explicitly exclude the
mistaken normal build in `build/fiiox5-bootloader-v144-files-exit/`.

## Review

- **Correct — v142 control method and object scope:** the first comparison to
  the dated final v142 build showed the expected generated-version noise. The
  same-day control rebuilt an effective-v142 source tree with the same GCC
  9.5.0 normal/bootloader configurations; both control and v144 `autoconf.h`
  files compare byte-identical. Its `apps/gui/usb_screen.o` SHA-256
  `43eede42143a559689f6ec0cec42e45badbaa3bb627894c0a4feb005401829a5`
  is also byte-identical to the original
  `build/usb-mode-selector-v142-files-ack-final/apps/gui/usb_screen.o`, which
  anchors the reconstructed control to the accepted v142 build rather than
  merely to current prose. The same-day comparisons report 615/615 common
  application objects with only `apps/gui/usb_screen.o` changed and 126/126
  common bootloader objects with zero changes
  (`build/usb-mode-selector-v144-files-exit/v142-control-v144-object-equivalence.txt:1-7`,
  `build/fiiox5-bootloader-v144-files-exit-b/v142-control-v144-object-equivalence.txt:1-6`).
  This is a sound way to remove the `RBVERSION` date drift seen in the direct
  old-build comparison while retaining an exact accepted-v142 anchor.

- **Correct — source scope:** the effective v142-to-v144 patch changes only the
  X5 Files raw-input branch, exact predicate call, on-screen Back/center text,
  and the new inline predicate header
  (`build/usb-mode-selector-v144-files-exit/source-v142-effective-to-v144.patch:1-81`).
  It does not change the recorder, USB manager, storage, descriptors, audio or
  bootloader source. The linked-object result independently confirms that
  scope.

- **Correct — compiled Back/Select release constants:** production accepts only
  equality with `BUTTON_BACK | BUTTON_REL` and
  `BUTTON_SELECT | BUTTON_REL` (`apps/gui/fiiox5_usb_exit.h:10-14`). The target
  constants are Select `0x2`, Back `0x8`, and release `0x02000000`. Compiled
  disassembly loads `0x02000000`, derives `0x02000008` and `0x02000002`, and
  compares equality before the single `usb_set_mode()` call
  (`build/usb-mode-selector-v144-files-exit/usb_screen-v142-to-v144.dis.diff:230-244,358-372`).
  The focused compiled test derives constants from the actual Rockbox headers
  and rejects press, repeat, combinations, wheel and system events
  (`x5-research/test_v144_files_exit.py:36-113`).

- **Correct — ACK, asynchronous teardown and save ordering:** the UI sends the
  exact sequence ACK before drawing and entering the input loop, and the
  conditional mode save remains after `handle_usb_events()` returns
  (`apps/gui/usb_screen.c:315-344`). The loop returns only for the real
  `SYS_USB_DISCONNECTED`, latches one request and delegates to `usb_set_mode()`
  (`apps/gui/usb_screen.c:91-133`). The recorder still finalizes/closes before
  its exact ACK and then waits for disconnect (`apps/fiiox5_usb_ui.c:295-331`).
  The corrected four-position model and v142 regression both pass; the full
  verifier also reports the Files raw predicate/lifecycle gate passed.

- **Correct — build and safety gates:** both intended build directories are
  up-to-date. The application entry is `0x80004000`; the bootloader entry is
  `0x80e04034`; both are ELF32 little-endian MIPS32/o32 soft-float. Both have
  zero undefined symbols and no destructive NAND symbol. ZIP-embedded
  `.rockbox/rockbox.x5` is byte-identical to the standalone image. The complete
  verifier ends `PORT VERIFICATION PASSED`
  (`build/usb-mode-selector-v144-files-exit/postbuild-audit.log:13-58,76-89`,
  `build/usb-mode-selector-v144-files-exit/verify-port.log:118-137`).

- **Correct — warnings are inherited:** the normal build has the same six
  unused-function warning messages as final v142; the bootloader has the same
  seven (the normal six plus `wheel_sample`). There are no new warning or error
  classes (`build/usb-mode-selector-v144-files-exit/build.log:139-165`,
  `build/fiiox5-bootloader-v144-files-exit-b/build.log:105-129`).

- **Note — mistaken build directory:**
  `build/fiiox5-bootloader-v144-files-exit/configure.log:1-4` says `Normal build
  selected`; it contains `rockbox.elf`, not `bootloader.elf`. It is isolated in
  its own output directory and was not used by the verifier, hashes, bootloader
  object comparison or audit. Excluding the entire directory from packaging
  and using only the `-b` directory is sufficient; do not rename or substitute
  files from it.

- **Note — documentation must catch up during packaging:** no v144 artifact
  exists, and the plan/analysis still correctly deny hardware authorization
  (`x5-research/v144-files-exit-analysis/PLAN.md:58-70`,
  `x5-research/v144-files-exit-analysis/README.md:5-6`). However,
  `x5-research/BUILD_STATUS.md:26` still says no v144 build exists. The mandatory
  ledger, current-state summary and artifact README must be updated in the
  packaging turn with these offline results and hashes. This is documentation
  debt, not a reason to rebuild the verified binaries.

- **Note — requested root inputs/tooling:** repository-root `plan.md` and
  `progress.md` were absent. The reviewer runtime also advertised unavailable
  `intercom`; no supervisor-dependent action was claimed or required.

## Validation

- `python3 x5-research/test_v144_files_exit.py` — passed,
  `V144_FILES_EXIT_OK`.
- `python3 x5-research/test_v142_files_ack.py` — passed.
- `PATH=/opt/rockbox-toolchain/bin:$PATH python3 x5-research/verify-port.py
  --source . --app-build build/usb-mode-selector-v144-files-exit --boot-build
  build/fiiox5-bootloader-v144-files-exit-b` — passed,
  `PORT VERIFICATION PASSED`.
- Independent SHA-256 object enumeration — 615 vs 615, only
  `apps/gui/usb_screen.o` changed; 126 vs 126, zero bootloader changes.
- Independent `readelf`/`nm`/ZIP comparison/make-q audit — passed.
- Warning-message comparison against final v142 normal and bootloader logs —
  exact inherited sets.
- `git diff --cached --name-only` — empty.

## Residual risks

- Back and center behavior, the post-remount settings write, TF1 integrity and
  exact recovery remain live-unqualified; the packaging verdict must not be
  presented as a hardware result.
- A package gate must explicitly reject the mistakenly normal-configured
  `build/fiiox5-bootloader-v144-files-exit/` directory and record hashes only
  from the intended app and `-b` bootloader directories.
- The build ledger currently understates progress and must be corrected in the
  packaging turn before calling v144 packaged/current.
