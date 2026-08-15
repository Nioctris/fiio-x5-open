# usb-mode-selector-v104

RAM-only low-level EP1 OUT diagnostic. Never flash to NAND.

v104 extended the read-only `X5M2` EP0 snapshot with endpoint counters and
registers. Live testing proved that the mass-storage class had armed EP1 OUT
but the 31-byte CBW was trapped in a 512-byte DMA mode-1 receive:
`out_busy=1`, `out_length=512`, `OUTPKTRDY=1`, `out_complete_count=0`.

Offline verification: `PORT VERIFICATION PASSED`; entry `0x80004000`; MIPS32
soft-float; no undefined or NAND mutation symbols.

Hashes are in `SHA256SUMS`.
