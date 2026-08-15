# v138 immutable package provenance

On 2026-07-22 the reviewed offline stage was atomically moved to
`artifacts/usb-mode-selector-v138-bclk/` after its pre-copy manifest verified.
The post-copy `sha256sum -c SHA256SUMS` verification passed for all **88/88**
manifested files.

```text
772c01ca53ee43c4585f164950990443ade56cc175aa644cf2cd2d294973e8ca  rockbox.x5
95a8f8e2e9737bd2268f116976fa38411308c62f008d7d1f2377db9c068c7dbf  rockbox.zip
de1c10990318cbb3b9f725af7bf78a999c20a46cbbb428a6c5929665723adebf  FILES.txt
1ff677c625ea8f82d983c78cc556f23344b5a200e5e2c798cb356fc5baa9f31d  SHA256SUMS
```

The package's source snapshot accurately records its pre-copy state (manifests
and immutable copy pending). The current ledger records the completed atomic
copy; do not edit or re-manifest the artifact to reconcile that historical
ordering. This package was offline-only at creation and did not itself authorize
hardware.

## Subsequent live closure

A separately authorized physical-reset RAM-only run later completed exactly once.
The live evidence is `x5-research/v138-bclk-live/`: strict BCLK v1 PASS,
target/restored divider `1/3`, qualification `0x3f3f`, exact recovery and its
own 26/26-file manifest. Do not alter or re-manifest the immutable package to
replace its historical pre-launch wording.
