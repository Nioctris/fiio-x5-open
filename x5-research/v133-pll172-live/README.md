# v133 exact-baseline unloaded PLL172 live result

Date: 2026-07-22

Status: **ACCEPTED at the narrowly attested unloaded, detached-consumer PLL172
scope; exhausted; DO NOT RELAUNCH.**

This does not accept 192-kHz USB, dividers/BCLK, AIC/DAC/DMA, playback, audio
quality, or bit-perfectness.

## Exact immutable payload

`artifacts/usb-mode-selector-v133/rockbox.x5`

```text
size:    1,150,312 bytes
SHA-256: 110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc
```

The image was uploaded to `0x80004000`, every byte was read-compared, and then
jumped RAM-only. The stale `build/usb-mode-selector-v133/` was not used; it is
the v132-identical 1,150,120-byte image.

## Cold gate and one-shot sequence

- User performed the required physical ROM/power reset. The resulting ROM
  identity was `601a:4760`.
- Validated 16 KiB DDR/hwstub stage SHA-256:
  `bf37699aa81b9b40df5610cc2dd1818908213f5970a461595d6793e99bc0e372`.
- ROM → DDR → hwstub produced hwstub 4.3.0/JZ4760(B). The raw cold snapshot and
  a second read-only hwstub prelaunch sample both gave CPPCR1 `0x480900c5`
  (`PLL1EN=1`, `PLL1S=1`, `LOCK=1`, `PLL1OFF=0`).
- Audited recovery was parked at `0x82000000`; all 12,692 bytes compared to
  SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
- Only Dev `0525:a4aa` enumerated. `PONG tick=7768`; LCD was `ready=1`,
  `fast=0`, 49 updates and zero failures.
- Exactly one late preflight returned
  `first=480900c5 second=480900c5 exact=1`; strict host parsing returned
  `accepting=1`.
- Exactly one ARM returned token `<TOKEN>`; exactly one matching GO returned
  `PLL172 QUEUED one-shot worker-delay=500ms`. No retry was issued.

## Strict terminal evidence

After the required wait, the bounded terminal status was:

```text
PLL172 TERMINAL valid=1 magic=50313732 version=1 seq=1 state=4 phase=12
inv=fffffff3 err=00000000 sum=9f410f56 words=63 livegen=3
```

The single `pll172-require-pass` retrieval returned all 63 words / 252 bytes:

```text
record SHA-256: b37e5358a18e9561b1b92e71d590b80a1e064bed4c5e3b94fa2ae772a3e15648
host acceptance: accepting=1, strict unloaded PLL172 PASS
before_cppcr1: 480900c5
target_cppcr1: 560e0084, polls=9782, qualification=3
rollback_cppcr1: 48090084, polls=9656, qualification=3
reset generations: arm=3, after=3, live=3
checksum: 9f410f56 stored/calculated, phase complement valid
```

The retained before/after CPCCR, I2S, AIC, DMA and GPIO snapshots pass every
strict restoration invariant (with documented volatile CPPCR1/CE bits masked).
The raw `before_cppcr1` condition is required by v133 host acceptance, closing
the v132 startup-state and preflight-to-worker evidence gap.

## Recovery

The controlled `hwstub` command returned to `fee1:dead`; hwstub 4.3.0/JZ4760(B)
enumerated normally. Pre-run, post-run, and audited recovery images are all
12,692 bytes and byte-identical:

```text
e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5
```

No NAND/card/audio/storage/selftest command was issued. v133's one authorization
is consumed regardless of the positive result.

## Independent review and provenance note

`live-result-review.md` and `live-result-oracle.md` independently accept the
attested scope; `final-closure-review.md` and `final-closure-oracle.md` approve
the reconciled canonical closure. Saved transcripts attest the sequence; they
cannot cryptographically prove the human reset gesture or absence of an
unlogged host command.

The immutable artifact README remains its original pre-run document. A package
audit later created one undeclared Python `__pycache__` file inside its focused
source snapshot. The exact payload and all 66 declared manifest entries remain
verified; the artifact is not modified or re-manifested. Details are in
`artifact-provenance-exception.md` and
`artifact-provenance-exception-evidence.txt`.

Any next experiment must use a new version and independently review its single
stage. The immediate next isolation order remains MCLK with BCLK stopped, then
BCLK divider, OSS24, local DMA, and only later UAC.
