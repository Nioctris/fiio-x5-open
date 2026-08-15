# v133 immutable-artifact provenance exception

After `artifacts/usb-mode-selector-v133/` was created and its declared
`SHA256SUMS` verified, a read-only package audit imported
`source-current/x5-research/x5-control.py`. Python created this undeclared
bytecode cache beneath the immutable artifact:

```text
source-current/x5-research/__pycache__/x5-control.cpython-312.pyc
SHA-256: 5c113a8b9a7eb8dd22c92c43533091263fa5368307732d53d20a2a5cffe1f4d5
size: 41,606 bytes
mtime: 2026-07-22 14:44:08.780293763 +0300
```

The original manifest has 66 declared entries while the directory now has 67
non-manifest files. All 66 declared entries still verify. The exact launched
payload remains `rockbox.x5` SHA-256
`110e16bf141e33ab47c7764b30c1592621f20c5af6568b85f14c68df82dabbcc`; it was
fully read-compared before RAM jump. The strict live record and recovery hashes
are separately recorded in `artifact-provenance-exception-evidence.txt`.

Do **not** delete the cache, regenerate the manifest, or modify the artifact:
versioned artifacts are immutable once reviewed/launched. This is a documented
provenance exception, not a payload or live-evidence failure. Future artifact
audits must set `PYTHONDONTWRITEBYTECODE=1` or import copies outside artifacts.
