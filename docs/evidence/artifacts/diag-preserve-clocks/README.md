# RAM diagnostic build

Built for the first-generation FiiO X5 from the `fiiox5` Rockbox target.

- Load address and entry point: `0x80004000`
- `rockbox.x5` SHA-256:
  `9419354dc1cd2fc6b086e30b0db5b6244cf062accf9aec4bbc1eeb7e04538582`
- `rockbox.elf` SHA-256:
  `366215e11f03ab6d4df68cf969e82183def8277fc44a56a4c3cc3883a6bad366`

Diagnostic changes:

- preserve the stock IPL DDR and PLL configuration in `system_early_init()`;
- disable dynamic PLL0 changes for the X5 during bring-up;
- treat USB as already connected and do not configure the unverified xDuoo
  VBUS-detect GPIO mapping.

This image is for volatile RAM execution only. It must not be written to NAND.
