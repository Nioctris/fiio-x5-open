## Review

### Ranked blockers

1. **Blocker — High: cancellation/error completions re-arm a transfer that the driver deliberately cancelled.**  
   `firmware/usbstack/usb_audio.c:2053-2057` and `:2151-2155` call `usb_drv_recv_nonblocking()` for every nonzero completion status. The JZ driver uses status `-1` specifically when cancelling busy endpoints (`firmware/target/mips/ingenic_jz47xx/usb-jz4760.c:1779-1802`), including before `SET_CONFIGURATION` (`firmware/usbstack/usb_core.c:1023-1025`).  
   If streaming alt 1 is still active, the callback re-arms EP OUT immediately. Configuration teardown then frees `rx_buffer` at `firmware/usbstack/usb_audio.c:1912-1915`, creating a window where an active endpoint retains the freed buffer. It also defeats cancellation semantics and reports expected lifecycle cancellation as `statuserr`. This is a regression from v121, whose status-error path did not re-arm.

2. **Blocker — High: malformed/incomplete microframe groups are still committed as audio.**  
   At `firmware/usbstack/usb_audio.c:2076-2080`, a group whose packet count is not eight increments `bad_microframe_groups` but is unconditionally passed to `usb_audio_commit_hs_group()`. Thus a seven-packet group becomes a shortened “1-ms” ring entry, while a nine-packet low-rate group can become a longer entry.  
   Capacity overflow is also not group-fatal: `:2119-2125` increments `bad_packets` but neither poisons the group nor increments its packet count. At 96 kHz, a misgrouped ninth 48-byte packet is dropped from the 416-byte buffer, leaving `hs_group_packets == 8`; the corrupted group can then be committed without `badgroup` increasing. This makes playback timing and telemetry inconsistent under exactly the boundary/error cases the coalescer must handle.

3. **Blocker — Attestation gap: offline tests do not exercise compiled coalescer behavior.**  
   `x5-research/test_usb_audio_uac2_compiled.py:127-129` checks only that the compiled buffer symbol is 416 bytes. Its descriptor checks at `:149-184` manually manufacture Python fixtures rather than invoke or otherwise attest the compiled descriptor function.  
   `x5-research/verify-port.py:1109-1157` mainly searches source fragments. There are no behavioral cases for initial partial frames, frame wrap, seven/eight/nine packets, overflow poisoning, status cancellation, stop/restart, or re-arm lifetime. Consequently, `PORT VERIFICATION PASSED` does not attest the two failing behaviors above.

4. **Blocker — Packaging process: v122 is built but absent from the mandatory ledger.**  
   `build/usb-mode-selector-v122/` contains a complete image and verifier output, but `x5-research/BUILD_STATUS.md:112-114` still describes v122 only as a proposal. No immutable `artifacts/usb-mode-selector-v122/` package or README exists. The repository policy requires every built candidate, including rejected ones, to be recorded before packaging.

### Correct

- **Scope isolation:** v121 snapshots of `usb_core.c`, `usb_audio_def.h`, `usb.c`, and `usb_core.h` remain byte-identical. Compiled v121/v122 objects for PCM DMA, PCM1792 and HID are hash-identical.
- **Descriptors:** `usb_audio.c:1064-1105` selects HS `52 B / bInterval=1` and FS `388 B / bInterval=1` from the requested descriptor speed. `usb_core.c:823-829` correctly inverts the speed for `OTHER_SPEED_CONFIG`.
- **Controller configuration:** `usb-jz4760.c:1149-1155` and `:1694-1704` program current-speed OUTMAXP, while allocation retains 388 bytes, below the physical 512-byte EP FIFO.
- **Capacity and memory:** nominal HS maximum is correctly bounded at `8 × 52 = 416` bytes. v122 adds 448 bytes of BSS; `audiobufend` remains `0x81fff000`, below recovery at `0x82000000`. ELF entry is `0x80004000`, O32 soft-float, with no undefined or NAND-mutation symbols.
- **Identity/tooling:** fresh PID `0525:a4b3` is consistently used by firmware, X5 Link, Windows checker and MSC diagnostics.
- **Build consistency:** `make -q` succeeds, ZIP embeds the exact standalone image, and 39 codecs are present.

### Notes and residual risks

- The MUSB frame register is sampled during callback, not latched with packet arrival (`usb_audio.c:2051`, `usb-jz4760.c:1750-1753`). On-target evidence is still needed that interrupt latency cannot attribute a boundary packet to the next frame.
- No evidence yet shows the target can sustain 8,000 PIO completions/re-arms per second.
- v121 live acceptance covers only 48 kHz PCM and recovery. The other three rates and X5 Link remain live-unqualified.
- No hardware operations or edits were performed.

### Verdict

**Do not package and do not launch current v122.** Fix cancellation re-arm and invalid-group handling, add behavioral attestation for the compiled state machine, rebuild in a fresh output, update the ledger, and then re-review before packaging.