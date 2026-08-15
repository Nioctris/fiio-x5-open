# Full RAM payload verification

Date: 2026-07-19

After v115 exposed that the parked recovery stub had only been sample-verified,
`x5-research/jzboot.py` was hardened host-side. Every payload loader now reads
and compares every byte before call/jump:

- `stub-load-call`;
- `stub-load-run`;
- `stub-load`;
- `stub-load-recovery-run`.

The common verifier reads 64-byte chunks, reports the exact first mismatching
offset and handles transaction-ID wrap without using zero. The old 64 KiB
sample-offset checks were removed. `verify-port.py` rejects their return and
requires every loader to use the full verifier.

## Live read-only validation

While v116 recovery hwstub `fee1:dead` was active:

```text
stub-load artifacts/usb-mode-selector-v116/rockbox.x5 --address 0x80004000
uploaded and fully verified 1134676 bytes ... (not executed)
wall time: 17.438 s

stub-load utils/hwstub/stub/jz4760b/build/hwstub.bin --address 0x82000000
uploaded and fully verified 12692 bytes ... (not executed)
```

The image was deliberately not executed in this validation. A complete v116
port verification including the new host invariant ended with
`PORT VERIFICATION PASSED`.

This is a host safety improvement and does not consume a firmware candidate
version. It writes only the requested RAM ranges and never touches NAND.
