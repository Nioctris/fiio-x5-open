# Research: Library and audiobook synchronization for an intermittently connected USB DAP

## Summary

Build the Windows companion around a transport-independent manifest/commit protocol, with Audiobookshelf (ABS) as the preferred audiobook control plane and Navidrome/OpenSubsonic as a useful music/file catalog fallback. ABS models book-level progress, listening sessions, chapters, and personal bookmarks directly; Subsonic models bookmarks against individual media entries and therefore needs companion-side aggregation when a book consists of multiple files.

The MVP should use the already validated **Files** USB mass-storage path (`0525:a4af`) and copy immutable, hash-addressed files into a staging area before publishing one commit marker. Treat a future X5 Dev transfer implementation as a second transport for the same protocol—not as an MVP dependency—and do not assume that the current Dev monitor supports generic file writes.

> Research limitation: the child runtime did not provide the requested `web_search` or content-fetch tools. The official URLs below are known primary documentation locations but could not be freshly fetched or version-checked in this run. Endpoint names and version assumptions therefore require a verification pass before implementation.

## Findings

1. **Audiobookshelf is the better semantic match for audiobooks.** Its API exposes library items, expanded metadata/chapters, user media progress, bookmarks, and playback/listening sessions. The progress model includes book/item identity, current time, duration, percentage, completion, and update timestamps, which maps naturally to a DAP checkpoint. Use bearer-token authentication and preserve the ABS item ID as the canonical remote ID. [ABS API introduction](https://api.audiobookshelf.org/) [ABS server API docs](https://api.audiobookshelf.org/#introduction) [ABS documentation](https://www.audiobookshelf.org/docs/)

2. **ABS session synchronization is richer than merely writing a final position.** A companion can open/track a playback session and periodically synchronize elapsed/current time, then close it; this is preferable when accurate listening history matters. For the first offline MVP, however, upload a final progress/checkpoint and bookmark delta after reconnect, because an intermittently connected DAP cannot maintain a live server session. Verify the exact current routes and required fields for progress and session sync against the deployed ABS version before coding. [ABS API](https://api.audiobookshelf.org/)

3. **OpenSubsonic/Subsonic offers broad catalog compatibility but weaker book-level semantics.** Core calls provide album/song metadata plus `stream`, `download`, and `getCoverArt`. Bookmark operations (`getBookmarks`, `createBookmark`, `deleteBookmark`) attach a millisecond position and optional comment to a media entry. A multi-file audiobook is normally represented as an album plus songs/tracks, so the companion must store `{album/book ID, track ID, intra-track position}` and translate that to a bookmark on the active track. [OpenSubsonic API](https://opensubsonic.netlify.app/docs/) [OpenSubsonic bookmarks](https://opensubsonic.netlify.app/docs/endpoints/bookmarks/) [Subsonic API](http://www.subsonic.org/pages/api.jsp)

4. **Do not use scrobbles as resume state.** Subsonic `scrobble` communicates playback/submission events and is suitable for history, not a precise durable audiobook cursor. Use bookmarks for resume and optionally scrobble completed/played tracks. Server capability negotiation (`ping`, API version, and OpenSubsonic extensions) must precede sync because Navidrome compatibility and extension support vary by release. [OpenSubsonic scrobble](https://opensubsonic.netlify.app/docs/endpoints/scrobbling/) [Navidrome Subsonic compatibility](https://www.navidrome.org/docs/developers/subsonic-api/)

5. **Normalize server models into one companion-side schema.** Recommended minimum objects:
   - `Work`: stable `source`, `remote_id`, title, authors, narrators, series, description, language, published year, cover reference.
   - `Track`: stable remote ID, order/disc, title, duration_ms, source URL, size, MIME/codec, source validator (ETag/Last-Modified if available), SHA-256 after download.
   - `Chapter`: work-relative `start_ms`, `end_ms`, title, and optional track-relative mapping.
   - `Checkpoint`: work ID, track ID, position_ms, total work offset_ms, duration_ms, completed, device sequence, base server revision, observed timestamp, and explicit action (`advance`, `seek`, `restart`, `finish`).
   - `Bookmark`: stable local UUID, work/track, position, title/note, created/modified timestamp, and tombstone.

6. **Use canonical, player-friendly cover and metadata artifacts rather than server-specific blobs.** Keep original audio whenever supported; emit UTF-8 JSON manifest metadata and a baseline (non-progressive) JPEG cover such as `cover.jpg`, bounded to a tested size (proposed 600×600, sRGB, no EXIF dependency). ABS can supply book metadata, chapters, and cover endpoints; OpenSubsonic supplies cover IDs usable with `getCoverArt`. Preserve original server metadata in a namespaced JSON field, but make the X5 rely only on the canonical subset. The Subsonic response model defines `coverArt`, duration, content type, suffix, bit rate, track/disc, album, artist, and IDs. [OpenSubsonic response models](https://opensubsonic.netlify.app/docs/responses/) [ABS API](https://api.audiobookshelf.org/)

7. **A resumable transfer should be content-verified, transactional, and independent of USB transport.** Proposed files on TF1:

   ```text
   /.x5sync/
     device.json
     state.json
     incoming/<transfer-id>/manifest.json
     incoming/<transfer-id>/chunks/<file-id>/<chunk-index>.part
     commits/<generation>.json
   /Audiobooks/<safe-work-dir>/...
   ```

   `manifest.json` is canonical UTF-8 JSON with a schema version, generation, previous generation, relative paths, byte sizes, whole-file SHA-256, chunk size, ordered chunk SHA-256 values, and metadata payload hash. Use 4 MiB chunks initially. The companion probes existing chunks, writes only missing/invalid chunks, flushes them, reconstructs a `.partial` destination, verifies whole-file SHA-256, renames it into place, and writes the commit record **last**. Ignore any generation without a valid commit. SHA-256 is standardized by NIST. [NIST Secure Hash Standard, FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)

8. **Mass storage needs host-controlled consistency rules.** With Files mode, Windows owns the FAT filesystem; Rockbox must not concurrently modify it. The companion should wait for the volume, use ordinary file I/O, flush file handles, close all handles, and request safe removal/ejection before telling the user to unplug or switch modes. FAT does not supply a database transaction, so the commit-last convention and startup cleanup of orphan `.partial` files are mandatory. Windows volume/device discovery and ejection should use documented SetupAPI/Configuration Manager or storage IOCTL facilities rather than drive-letter assumptions. [Microsoft volume management](https://learn.microsoft.com/en-us/windows/win32/fileio/volume-management) [Microsoft `FSCTL_LOCK_VOLUME`](https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-fsctl_lock_volume) [Microsoft `IOCTL_STORAGE_EJECT_MEDIA`](https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-ioctl_storage_eject_media)

9. **The Dev transport should implement the same transaction, not a parallel sync design.** A future protocol can expose framed commands over the existing Dev USB identity (`0525:a4aa`): `HELLO`, `GET_STATE`, `BEGIN`, `HAVE_CHUNKS`, `PUT_CHUNK`, `VERIFY_FILE`, `COMMIT`, `ABORT`, and `GET_EVENTS`. Each request needs protocol version, transfer ID, monotonically increasing request sequence, payload length, and payload SHA-256; each response echoes transfer/sequence and returns a stable status code. Device-side writes must remain restricted to TF1 and must never expose NAND paths or helpers. The existing validated generic transfer path is Files (`0525:a4af`); Dev file transfer is a proposed feature requiring a separate safety review and implementation.

10. **Conflict resolution must distinguish ordinary progress from intentional rewind/restart.** Store a sync base on both sides. If only one side changed since that base, accept it. If both changed:
    - explicit `restart` or `finish` actions beat inferred positions;
    - otherwise choose the checkpoint with the later trusted modification time when clock quality is known;
    - if time is untrusted, the MVP chooses the greater work-relative position, preserves the losing checkpoint in a conflict log, and asks before applying a backward move;
    - never infer completion from percentage alone; use a configured end threshold plus a finish event;
    - merge bookmarks as a set by UUID, with tombstones; when importing server bookmarks that lack UUIDs, derive an identity from source item, rounded position, creation time, and title.

    This policy prevents a stale offline DAP from rewinding a newer server cursor while still permitting an explicit “start over.” The unresolved edge case is genuine cross-device rewind without an explicit action; retain both values rather than silently discarding one.

11. **Use source validators for downloads but cryptographic hashes for device truth.** HTTP range requests and validators can resume companion-side server downloads where the server supports them; do not assume every ABS/Subsonic download endpoint supports ranges. Once bytes reach the companion, SHA-256 chunk and file hashes become authoritative. A remote ID, file size, ETag, or modified time alone is insufficient to prove equal content.

12. **The Windows companion can be small and deterministic.** Suggested modules are `ABSAdapter`, `OpenSubsonicAdapter`, normalized SQLite catalog/event store, planner, hash/chunk cache, `MassStorageTransport`, future `DevTransport`, and a CLI/service UI. Store API tokens with Windows Credential Manager/DPAPI, not in manifests or on TF1. Perform planning while online, transfer when the matching device UUID appears, then ingest playback events and push progress when networking returns. [Microsoft Credential Locker](https://learn.microsoft.com/en-us/windows/apps/develop/security/credential-locker)

## Proposed MVP

### Scope

1. **Source:** Audiobookshelf first; read catalog/item metadata, cover, audio files, chapters, and current progress. Add OpenSubsonic as phase 2 behind the normalized adapter.
2. **Transport:** Files mass storage only, using the validated v106 baseline and Windows safe-eject flow.
3. **Media:** Copy-through of already supported audio codecs; no transcoder in v1. Generate canonical `work.json`, `cover.jpg`, and one library-level `index.json`.
4. **Resume:** One work-level checkpoint plus current track/intra-track position. X5 appends playback events to `/.x5sync/events/<device-seq>.json`; companion imports and acknowledges them in the next committed generation.
5. **Integrity:** 4 MiB chunk SHA-256, whole-file SHA-256, immutable generation manifests, commit-last publication.
6. **Conflict:** one-side-changed wins; concurrent ordinary progress chooses furthest work offset and logs conflict; explicit restart/finish wins; bookmarks union with tombstones.
7. **Safety:** TF1 only, never NAND; no writes while Rockbox and Windows both believe they own the volume.

### Testable protocol v1

`device.json`:

```json
{
  "protocol": "x5sync/1",
  "deviceId": "uuid",
  "capabilities": ["sha256", "events-v1"],
  "currentGeneration": 17,
  "lastDeviceEventSeq": 42
}
```

Manifest file entry:

```json
{
  "id": "sha256:...",
  "path": "Audiobooks/Author/Book/01.mp3",
  "size": 12345678,
  "sha256": "...",
  "chunkSize": 4194304,
  "chunks": ["...", "...", "..."]
}
```

Playback event:

```json
{
  "schema": "x5sync-event/1",
  "deviceId": "uuid",
  "seq": 43,
  "workId": "abs:library-item-id",
  "trackId": "abs:file-id",
  "positionMs": 38120,
  "workOffsetMs": 1838120,
  "durationMs": 28800000,
  "action": "advance",
  "completed": false,
  "baseServerRevision": "abs:lastUpdate-value",
  "observedAt": "2026-07-20T12:00:00Z",
  "clockTrusted": false
}
```

Commit record:

```json
{
  "protocol": "x5sync/1",
  "generation": 18,
  "previousGeneration": 17,
  "manifestSha256": "...",
  "createdAt": "2026-07-20T12:05:00Z"
}
```

The player accepts generation 18 only if the commit parses, its manifest hash matches, every required file exists at the declared path, and size/hash checks pass (full verification on first import; cached verification may be used later only with a device-maintained trusted record).

### Acceptance tests

1. Interrupt transfer after every chunk boundary; reconnect and prove only missing/invalid chunks are recopied.
2. Interrupt after destination rename but before commit; prove generation 17 remains active.
3. Corrupt one byte in a chunk and one byte in a finalized file; prove both are rejected by their respective hashes.
4. Replay a duplicate `PUT_CHUNK` or playback event; prove idempotence by transfer ID/chunk index and device ID/sequence.
5. Create server-only, device-only, and concurrent progress changes; verify the stated policy and conflict log.
6. Test explicit restart against a later stale high-water mark; restart must win and remain auditable.
7. Add/edit/delete bookmarks on both sides; verify set merge and tombstones without resurrection.
8. Use non-ASCII and Windows-reserved characters in metadata; verify UTF-8 preservation and deterministic safe paths.
9. Remove USB without safe eject during staging; remount and prove committed library remains readable.
10. Attempt absolute paths, `..`, symlinks/reparse points, oversized lengths, and NAND-like targets through Dev protocol; all must be rejected before write.
11. Verify cover decode for missing, oversized, CMYK, progressive, and corrupt images; canonical output must be bounded baseline JPEG or a default cover.
12. Round-trip a multi-file book at a track boundary and prove ABS work progress and Subsonic per-track bookmark translations stay within a defined tolerance (proposed ±1 second).

## Architecture decision matrix

| Area | Audiobookshelf | Navidrome/OpenSubsonic | Decision |
|---|---|---|---|
| Audiobook identity | First-class library item/book | Usually album + songs | ABS first |
| Resume | Item progress and sessions | Bookmark on media entry | Normalize to work + track cursor |
| Bookmarks | User/book-oriented | Entry-oriented, position in ms | UUID/tombstone local layer |
| Chapters | Book metadata can expose chapters | Usually track boundaries/tags | Canonical chapter list |
| Cover | Item cover endpoint | `getCoverArt` | Normalize to baseline JPEG |
| Downloads | Item/file API; exact behavior version-dependent | `download`/`stream` | Cache, hash, then transfer |
| Offline history | Session/progress sync | Bookmark + optional scrobble | Append-only X5 event journal |
| Compatibility risk | Rapid API evolution/version coupling | Broad but uneven server implementation | Capability/version probe |

## Sources

- Kept: [Audiobookshelf API](https://api.audiobookshelf.org/) — primary API reference for items, progress, bookmarks, sessions, files, and covers.
- Kept: [Audiobookshelf documentation](https://www.audiobookshelf.org/docs/) — official project documentation and deployment context.
- Kept: [OpenSubsonic API](https://opensubsonic.netlify.app/docs/) — official community specification for modern Subsonic-compatible APIs.
- Kept: [OpenSubsonic bookmark endpoints](https://opensubsonic.netlify.app/docs/endpoints/bookmarks/) — authoritative bookmark position semantics.
- Kept: [Navidrome Subsonic API compatibility](https://www.navidrome.org/docs/developers/subsonic-api/) — official server-specific compatibility information.
- Kept: [Subsonic API](http://www.subsonic.org/pages/api.jsp) — original API contract and parameter semantics.
- Kept: [NIST FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) — primary SHA-256 standard.
- Kept: [Microsoft volume management](https://learn.microsoft.com/en-us/windows/win32/fileio/volume-management) — official Windows volume handling reference.
- Kept: [Microsoft volume lock](https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-fsctl_lock_volume) and [storage eject](https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-ioctl_storage_eject_media) — official safe handoff primitives.
- Dropped: blogs and third-party sync products — not primary evidence and unnecessary for the protocol decision.

## Gaps and residual risks

- **High:** Exact current ABS endpoint paths, request methods, auth details, download/range behavior, and progress/session payloads were not freshly verified because web tools were unavailable. Pin a supported ABS server version and generate adapter contract tests from its live API/docs before implementation.
- **High:** The current X5 Dev monitor is not established as a generic TF1 file-transfer channel. Dev transport is design-only and requires separate implementation, bounds/path validation, power-loss testing, and NAND-safety review.
- **Medium:** FAT flush/eject behavior and rename durability must be measured on the actual card/Windows stack; commit-last limits damage but cannot guarantee media durability after unsafe unplug.
- **Medium:** Navidrome/OpenSubsonic multi-file audiobook and bookmark behavior needs a live interoperability fixture across the minimum supported Navidrome version.
- **Medium:** Codec/container and embedded-cover limits of the intended Rockbox UI are not enumerated here; the MVP should reject unsupported media or add a separately tested transcoding profile.
- **Low:** A greater-position concurrent merge can override a legitimate unmarked rewind. The losing checkpoint is retained, and an explicit restart event is the supported deterministic remedy.

## Review findings

- **blocker:** `Windows companion / ABSAdapter` — do not implement against the endpoint examples from memory; verify and pin the deployed ABS API contract first.
- **high:** `X5 Dev transport (proposed)` — no evidence that current Dev firmware safely supports arbitrary TF1 writes; keep it out of MVP.
- **high:** `/.x5sync/` — path confinement, length limits, and NAND exclusion are mandatory for any device-side writer.
- **medium:** `/.x5sync/commits/` — commit-last plus hashes is necessary; unsafe removal remains a residual physical-media risk.
- **medium:** `progress merge` — silent last-write-wins is unsuitable; preserve a base revision, explicit actions, and a conflict audit record.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Concrete architecture, MVP, protocol records, 12 acceptance tests, path-specific severity findings, and residual risks are documented in x5-next/library-audiobook-sync.md."
    }
  ],
  "changedFiles": [
    "<REDACTED_RESEARCH_RECORD>",
    "<REDACTED_RESEARCH_RECORD>"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [
    {
      "command": "web_search/fetch official sources",
      "result": "not-run",
      "summary": "Required web tools were unavailable in this child runtime; source URLs could not be freshly verified."
    }
  ],
  "validationOutput": [
    "Output written to the authoritative requested path.",
    "No product source or build artifacts were edited.",
    "Brief includes official-source URLs, explicit tooling caveat, MVP scope, wire/storage records, conflict policy, and acceptance tests."
  ],
  "residualRisks": [
    "ABS API details require a fresh official-doc/live-server verification pass before implementation.",
    "X5 Dev generic TF1 transfer is unimplemented and unvalidated; Files mass storage is the only proposed MVP transport.",
    "Actual FAT durability and supported codec/cover constraints require hardware tests."
  ],
  "noStagedFiles": true,
  "diffSummary": "Research artifacts only; no repository product files changed.",
  "reviewFindings": [
    "blocker: Windows companion / ABSAdapter - verify and pin exact ABS API routes and payloads before coding.",
    "high: X5 Dev transport - generic TF1 writing is not currently established; exclude from MVP.",
    "high: /.x5sync/ - enforce TF1-only path confinement and reject traversal/NAND targets.",
    "medium: progress merge - retain base revisions, explicit restart/finish actions, and conflict audit data."
  ],
  "manualNotes": "The runtime configuration omitted web_search and fetch tools. Citations are official documentation locations known to the researcher but were not freshly fetched or version-checked."
}
```
