# v137 immutable-artifact documentation exception

Date: 2026-07-22

Post-copy audit verified all 71 declared files in
`artifacts/usb-mode-selector-v137-mclk/SHA256SUMS`; `FILES.txt` matches those
71 paths, and the artifact contains only the additional self-excluded
`SHA256SUMS` manifest file. No bytecode, cache or symlink exists.

A low-severity prose typo remains immutable in
`reviews/package-review.md`: it says “70 manifest entries” although the final
manifest has 71 after the final review record and final stage audit were added.
It does not affect the payload, membership, hashes, stage audit, package review
verdict, offline scope or hardware authorization. Do not alter or re-manifest
the artifact. This external note and `BUILD_STATUS.md` are the canonical
clarification.
