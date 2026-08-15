# Early USB Audio diagnostic

- RAM load/entry: `0x80004000`
- `rockbox.x5` SHA-256:
  `60d875cb60be579d77542b9eac1f5604ec61f06273a66c9c9beee6b5b7de08f1`
- `rockbox.elf` SHA-256:
  `9f92878006e210b0e1d1550ea1ed2c945dd0db4b77523ce1cbdb6746a4b19555`

This build preserves the stock IPL DDR/PLL state, starts USB monitoring
immediately after `usb_init()`, and compiles USB Audio without USB mass
storage. It isolates USB enumeration from SD initialization and mounting.

RAM execution only. Do not write this image to NAND.
