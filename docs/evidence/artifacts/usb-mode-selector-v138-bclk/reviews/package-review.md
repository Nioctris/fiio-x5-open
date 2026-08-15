# v138 BCLK-divider-only package review

Date: 2026-07-22

## Verdict

**PASS for immutable offline packaging only. This is not authorization to launch
v138 on hardware.**

## Independently checked

- All six staged payloads byte-match the named normal/bootloader build outputs.
  `rockbox.x5` is 1,151,912 bytes and SHA-256
  `772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca`.
- ZIP test passes and `.rockbox/rockbox.x5` byte-compares with standalone
  `rockbox.x5`.
- v137→v138 application object delta is exactly `pll172-diag-fiio-x5.o` and
  `debug-fiio_x5.o`; all bootloader objects and USB/PCM/audiohw objects match.
- Linked `AIC_I2SDIV` writes are only target `/2` at `0x800908c0` and saved
  `/4` restore at `0x800909a4`. STPBK/MCLK state is sampled before and after;
  failed paths stay fail-silent and do not restore BCLK/GPIO.
- Focused BCLK preflight/decoder/model/structural/compiled/parser tests,
  `make -q`, and `verify-port.py` passed. ELF entry/ABI/undefined/NAND audits
  pass. Recovery and DDR-stage dependencies are explicitly pinned in
  `DEPENDENCIES.txt`.
- `source-current/` is intentionally declared a focused audited snapshot; the
  complete delta over that snapshot includes the material BCLK parser-test
  change. It is not falsely presented as a full standalone source-tree export.

## Scope retained

No hardware, USB, storage, TF-card or NAND operation occurred. This package
proves no electrical BCLK/MCLK waveform, analog mute, AIC/DMA/UAC, audio,
192-kHz or bit-perfect behavior. A future run still requires explicit user
approval, physical reset, empty cards/disconnected analog outputs, full RAM
readback, one ARM/GO only and immediate exact protected recovery.
