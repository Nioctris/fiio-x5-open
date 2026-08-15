# usb-mode-selector-v105

RAM-only CBW-length candidate. Never flash to NAND.

v105 arms BOT command receives for the actual 31-byte CBW instead of the
512-byte allocation buffer. Live testing reached SCSI INQUIRY and exposed a
second JZ4760 USB DMA defect: aligned bulk-IN data and CSWs arrived shifted by
four bytes, so the host rejected the CSW and reset before READ CAPACITY.

Offline verification: `PORT VERIFICATION PASSED`; entry `0x80004000`; MIPS32
soft-float; no undefined or NAND mutation symbols.

Hashes are in `SHA256SUMS`.
