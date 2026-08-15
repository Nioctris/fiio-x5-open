# Local USB architecture brief

The implemented v117 MVP deliberately separates four concerns:

- UAC1 is PCM transport only;
- local Rockbox/PCM1792 gain is not exposed as a writable USB Feature Unit;
- HID Consumer Control carries source transport commands but no volume/mute;
- vendor HID Feature reports carry transactional metadata outside PCM.

A native Windows companion should use GSMTC for the currently selected media
session and hidapi for the vendor collection. Browser-wide metadata needs a
narrow-permission extension plus native messaging; WebHID is optional and
requires a user permission gesture. Artwork should not be added to the 64-byte
EP0 protocol without a separately bounded bulk transport and memory/UI review.

The current implementation remains local-first and offline-capable. Network or
cloud library integration belongs in a separate host/accessory layer and must
not become a prerequisite for basic DAC audio or physical media controls.
