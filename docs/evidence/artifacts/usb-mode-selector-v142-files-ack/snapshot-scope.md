# Source snapshot scope

The production behavior delta is only `apps/fiiox5_usb_ui.c`. The patch's old
side is the immutable v119 UI snapshot inherited by the recorder-enabled v125
lineage; the pre-fix compiled UI object was byte-identical to immutable v125.

`source-current/` also records the exact effective v125-critical configuration,
USB-audio/microframe, monitor/system and host/verifier inputs used by the final
clean build. These files are included to prevent the dirty working tree's
dormant v127-v140 experiments from being mistaken for linked v142 behavior.

The complete object proof is `v125-object-equivalence.txt`: 615 common objects,
only `apps/fiiox5_usb_ui.o` differs. `postbuild-audit.log` additionally rejects
final direct24/PLL/MCLK/BCLK/OSS24/DMAC diagnostic symbols.

Unrelated repository files, dormant experimental headers, historical artifacts,
build intermediates, external music files and all TF1 contents are outside this
snapshot. The package contains no factory loader and no recovery blob.
