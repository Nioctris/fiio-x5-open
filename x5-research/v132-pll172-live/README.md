# v132 strict-evidence unloaded PLL172 live result

Date: 2026-07-22

Status: **SAFE PRECONDITION REFUSAL / INCONCLUSIVE; EXHAUSTED; DO NOT RELAUNCH**.

Authorized payload: `artifacts/usb-mode-selector-v132/rockbox.x5`, 1,150,120
bytes, SHA-256
`0c66f6b3471fdc78083085a173af953aa724410821af1b24e4f02a08aeb9edf6`.

## Exact run

- Both card slots were empty and analog outputs disconnected.
- Pre-run `fee1:dead` was hwstub 4.3.0/JZ4760(B). All 12,692 parked
  recovery bytes matched the audited stub exactly, SHA-256
  `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
- All 1,150,120 payload bytes were uploaded and read-verified before the
  RAM-only jump to `0x80004000`.
- Only Dev `0525:a4aa` enumerated. Baseline ping returned `PONG tick=54299`;
  LCD reported `ready=1`, `fast=0`, 40 updates and zero failures.
- Exactly one `pll172-arm` command was issued. It returned
  `PLL172 REFUSED err=00000020` (`PLL172_ERR_PLL`).
- No token was issued. Therefore no GO, status, strict retrieval or retry was
  attempted. No PLL/AIC/DMA/GPIO diagnostic write occurred.
- Controlled `hwstub` recovery succeeded. All pre/post/audited 12,692 bytes
  compared exactly and retained the audited SHA-256.

## Read-only retained evidence

After recovery, one read-only extraction of `0x81fff000..0x81fff0fc` produced a
valid 63-word/252-byte terminal REFUSED record, SHA-256
`fdc4d3d972572dd64ddc43306a0e89142c3fa366ec48960000f33925d1e3721d`:

```text
state=REFUSED phase=TERMINAL token=0 error=0x20
phase_inverse=OK checksum=0x76d767a3 calculated=0x76d767a3 OK
```

A read-only post-recovery CPPCR1 sample was `0x48090006`: both `PLL1EN` (bit 7)
and `PLL1S` (bit 6) were zero and `PLL1OFF` was set. This exactly explains the
fail-closed precondition. By contrast, v130 began from inherited
`before_cppcr1=0x480900c5`, where both required bits were set.

## Verdict

v132 safely discriminated startup state rather than PLL transition behavior. It
does not accept or reject unloaded PLL172 and does not supersede v130's strong
retained PASS evidence. v132's single authorization is consumed and it must not
be relaunched.

Any successor must be a new version and require a physical ROM/power-reset
bring-up immediately before the full-byte-verified launch, plus a read-only
CPPCR1 preflight showing the expected enabled/stable inherited state. It must
otherwise preserve the exact v132 binary behavior and one-shot recovery rules.
