# USB audio plus stock LCD byte timing v32

This RAM-only image keeps the successful post-USB LCD sequence from v31 and
adds the exact one-microsecond setup and hold delays observed in stock firmware
around every SLCD command and data byte. The stock routines wait for BUSY,
delay, write, delay, and wait again; command bytes additionally hold `PC18` low
across that sequence.

The panel table runs at approximately 45 seconds after USB monitoring starts,
followed by the 120x120 red/green/blue PIO test pattern at approximately 50
seconds. No LCD hardware is touched before USB Audio is online.

The image passed `x5-research/verify-port.py` and exposes no NAND program or
erase symbol.

```powershell
wsl.exe -d Ubuntu-24.04 -u root -- python3 \
  <LOCAL_PATH> rockbox \
  <LOCAL_PATH>
```

```text
3f4d2cf126c534e53e2991fab63db734ff9b9baf73d71f1f9048e648a5958cf1  rockbox.elf
0717a05426e092cc4a789b7dbc57df95782f8ce86887356323f10886b1dc5445  rockbox.x5
f6da9a12d5b0d88059b0d83d1209b855590f578ca335555883b1855735c9eea3  rockbox.zip
```
