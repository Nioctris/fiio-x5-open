# v140 package/reproducibility review

## Verdict

**PASS for immutable offline publication.**

The staged payload hashes, image size, ZIP-member equality, normal ELF entry
and soft-float ABI, undefined-symbol audit, destructive-NAND-symbol audit,
focused source snapshot reconstruction and v139→v140 object comparison all
match their retained evidence. The source snapshot deliberately remains
focused rather than claiming a full-tree rebuild export.

The manifest is regenerated after adding these reviews and verified both in the
stage and in the temporary artifact sibling immediately before the same-filesystem
atomic rename. `FILES.txt` exactly enumerates every regular file except
`SHA256SUMS`; the SHA manifest excludes itself.

## Freshness qualification

The exact payload targets are current:

```text
make -C build/usb-mode-selector-v140-bclk-on -q \
  rockbox.elf rockbox.bin rockbox.x5 rockbox.zip
make -C build/usb-mode-selector-v140-bclk-on-bootloader -q \
  bootloader.elf bootloader.bin
```

Broad default `make -q` returns 1 in both directories at `CC tools/scramble`.
This is retained as a caveat and is not represented as a clean top-level make
result. No payload rebuild occurs during publication.

## Residual hard gate

The package is offline-only, unlaunched and not hardware-authorized. It makes
no waveform, analog/audio, DMA/FIFO, UAC, storage or 192-kHz claim and must not
be used without separate explicit physical-reset one-shot authorization.
