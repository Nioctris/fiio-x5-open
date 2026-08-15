# Files exclusive-storage regression diagnosis

Date: 2026-07-24

Status: diagnosed; no destructive storage operation and no successful music
write occurred. Exact running SD payload version could not be identified.

## Read-only evidence

In Dev `0525:a4aa`, TF1 was healthy:

- `122191872` sectors;
- sector 0 readable, signature `55aa`;
- FAT32 detected;
- `<microSD0>` mounted;
- `storage_present(0)=1`;
- no SD initialization/read error.

After the DAC screen had initialized the persistent recorder queue, switching
to Files `0525:a4af` exposed zero-byte LUNs. The X5M2 diagnostic reported:

```text
exclusive_requested=1
exclusive_enabled=0
acks_remaining=1
```

Windows also recorded disk Event ID 154 failures at LBA 0. Physical USB
reconnect did not correct the state. This is not evidence of card loss: the
same card immediately remained readable and mounted in Dev.

Source inspection found `queue_init(&usb_recorder_queue, true)` in
`apps/fiiox5_usb_ui.c`, but the recorder thread had no `SYS_USB_CONNECTED`
case and sent no `SYS_USB_CONNECTED_ACK`. The USB core enables exclusive raw
storage only after every broadcast recipient acknowledges the exact sequence;
the one missing recorder ACK exactly explains the X5M2 state.

The card root did not contain `factory.x5`, `rockbox.x5`, `x5.fw`, `sys.bin`,
`.rockbox/rockbox-info.txt` or `.rockbox/config.cfg`, so the running payload
could not be assigned a version honestly. The bug applies to recorder-enabled
lineage, including the v125 baseline selected for the correction.

## Dev upload result

Two requested FLAC files were extracted and CRC-checked on the host, but Dev
returned `EINVAL` for top-level `Music` creation and for `fs-put` startup. The
failure happened before payload data transfer; no music bytes were written to
TF1. That separate namespace/device-path defect remains v143 work and is not
part of v142.

Temporary usbipd ownership changes were reversed. Files was restored to native
Windows `Not shared`; the final Dev attachment was detached from WSL.
