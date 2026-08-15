# SD factory Rockbox v5 analysis

Date: 2026-07-24

Status: final build/reviews and transactional TF1 deployment passed. One
explicitly authorized cold X-Boot run with TF2 absent then passed autonomous
Files/Dev TF1 mount, exact recovery and normal stock return; independent live-result
review returned PASS for that narrow scope.

Inputs:

```text
v142 rockbox.x5  1,145,716 B  23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1
recovery hwstub     12,692 B  e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

Final build: `build/sd-factory-rockbox-v5-final/`.

```text
factory-loader.elf       84ea0765acce58a3eff75a7d697c4c1d613d8e0deb7e4ed6a67b8521138525ae
factory-loader.bin       1870fa20cff3c397d1fc8835c6cefaa9c485bde13c388e409a27db56b68883a7
factory-bundle.dec.bin   51a5b2f9e8d8e95bd098dc8bb33e5b53e48595db72506c3cecae22fa218eb9af
factory.x5               ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc
```

The decoded/encoded bundle is 1,171,860 bytes. v142 occupies
`0x80004000..0x8011bb74`, followed by 1,164 zero bytes; recovery occupies
`0x8011c000..0x8011f194` and is copied/verified at `0x82000000`.

Relative to v4, compiled disassembly changes exactly one instruction: the
Rockbox length immediate. Loader binaries differ in 34 bytes total: two
immediate bytes plus the 32-byte payload digest. All MMIO/control/recovery/cache
instructions remain identical.

See `PLAN.md`, `source-review.md`, `oracle.md`, `package-review.md`,
`final-package-gate.md`, `deployment-result-review.md`, `live-result-review.md`,
and
`../sd-factory-rockbox-v5-deploy/`. Factory cold X-Boot behavior remains
unqualified. The immutable artifact README intentionally preserves its
package-time pre-deployment status; canonical ledgers and deployment evidence
record the later copy and `../sd-factory-rockbox-v5-live/` records the accepted
first cold run. Repeated cold robustness remains unqualified.
