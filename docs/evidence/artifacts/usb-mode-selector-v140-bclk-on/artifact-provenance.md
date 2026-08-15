# v140 artifact provenance and immutable-order note

`source-current/` and `source-v139-to-v140.patch` were created from the
focused v139 source snapshot before this immutable artifact was published.
They intentionally retain the truthful pre-publication state: v140 was
offline-built, un-packaged and unlaunched. The retained patch application and
byte-for-byte reconstruction evidence bind that snapshot to the staged v140
inputs without claiming a whole-tree source export.

After independent source/protocol and package/reproducibility review passed,
the verified stage was copied to a temporary sibling under `artifacts/`, its
final manifest was rechecked, and it was atomically renamed to
`artifacts/usb-mode-selector-v140-bclk-on/`. Mutable canonical documents were
updated only after that seal. No file in this artifact may be changed after its
final `SHA256SUMS` verification.

This package is offline-only and unlaunched. It authorizes no hardware, USB,
player, storage, card or NAND operation, and establishes no waveform, analog,
audio, DMA/FIFO, UAC, storage or 192-kHz result.
