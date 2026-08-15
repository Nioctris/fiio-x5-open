# Provenance and immutable-order note

The focused `source-current/` snapshot intentionally captures the current source
and canonical ledger **before** the immutable artifact copy. It therefore says
that no v139 artifact exists and packaging is pending. That was true at snapshot
creation and is retained to make the source patch reconstruct exactly.

After an atomic, verified copy to `artifacts/usb-mode-selector-v139-oss24/`,
the mutable canonical ledger and analysis README are updated externally to
record the package. The artifact itself is not edited after its manifest is
created. This is an ordering/provenance fact, not a safety or live-result claim.
