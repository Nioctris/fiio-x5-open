# USB audio and LCD bus probe v37

This RAM-only image builds on v36's reset-safe EP0 and read-only telemetry. It
adds a bounded electrical-visibility probe before the panel is selected:

- PC9 remains high while SLCD sends command patterns `0x55` and `0xaa`.
- `LPCDR=0x7ff` temporarily slows the bus so software can observe BUSY and pad
  changes; `LPCDR=0x0d` is restored before panel initialization.
- `lcd_bus_probe` packs raw PC transition bits, write count `2` in bits 20..23,
  BUSY-seen in bit 31, and timeout in bit 30.
- PE1 trigger state is explicitly cleared before PWM/static tests and saved in
  bit 3 of `bl_static_high_mux`.
- LCD DMA remains disabled and no descriptor address is installed.
- No NAND program or erase path is used.

`read-x5-diag.py` prints both the raw snapshot and a decoded summary for the
LCD probe, PE1 backlight output and PF0 panel-power output.

`source-port-v37.patch` is the complete 24-file source delta against Rockbox
commit `c35271a3f060dc16e63786d5cf34510774910e39`. It was applied to a clean
archive, then used for fresh application and bootloader builds; the full port
verifier passed on those reproduced binaries without compiler warnings.

Run v37 directly; it contains v36's complete reset fix. Use v36 only as the
isolation fallback if this configured-bus reset test fails:

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 `
  <LOCAL_PATH> diagnose `
  <LOCAL_PATH>
```

```text
2e1586c203103fe0a8617b62d8ae314d7009be83d2f6d8023283c61a87dd394f  rockbox.elf
ee50f0c4d8099167c0bb25805928d9e88e4d9682e134c684e15ee70d133c7ca0  rockbox.x5
2afa5c91ab4b4865a6a42318662bdaf236bac818c8626d0300c48f7b64514cd4  rockbox.zip
a13be74f0c9db9f35b90759c237d9b9bfb9cdf1143579fbf6a3dc1249a29a844  source-port-v37.patch
```
