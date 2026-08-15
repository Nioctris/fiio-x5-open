# SFHI container notes

All integers observed so far are little-endian.

## Header

The header occupies sectors `0x00` through `0x03`; the catalog starts at file
offset `0x800`.

| Offset | Size | Meaning |
|---:|---:|---|
| `0x000` | 4 | Magic, ASCII `SFHI` |
| `0x004` | 4 | Unknown (`0x07f00000` in X5 FW2.6) |
| `0x008` | 4 | Unknown/version (`4` in X5 FW2.6) |
| `0x010` | 12 | Build timestamp, `YYYYMMDDhhmm` |
| `0x01c` | 4 | Number of catalog entries |
| `0x020` | 4 | Unknown (`2`) |
| `0x030` | 8 | Model text (`x5`) |
| `0x1fc` | 4 | Marker `aa 55 aa 55` |

## Catalog record

Each record is 64 bytes. Records are contiguous and stop before the first record
that does not describe a valid payload.

| Record offset | Size | Meaning |
|---:|---:|---|
| `+0x00` | 56 | NUL-terminated path, ASCII with backslash separators |
| `+0x38` | 4 | Payload start sector |
| `+0x3c` | 4 | Payload length in bytes |

Payload byte offset is `sector * 512`. Payloads are padded with zeroes to the next
sector boundary. In X5 FW2.6, 567 records occupy `0x800..0x95bf`; the first payload
starts at sector `0x104` (`0x20800`).

The final four bytes are an Ingenic package check over every preceding byte. It
uses the standard CRC-CCITT (`0x1021`) 256-entry table, but retains a 32-bit state
and indexes with state bits 8..15. X5 FW2.6 stores `0x14912698`; all stock images
validate exactly.

## `sys.bin`

`sys.bin` is bytewise XOR-obfuscated with a repeating 172-byte key. Key byte `i`
is prime number `i` (counting 2 as prime zero), reduced modulo 256. For example,
the key begins `02 03 05 07 0b 0d ...` and ends with prime 1021 reduced to `fd`.

Applying the same transform decodes or re-encodes the image. The decoded X5 FW2.6
image begins with plausible little-endian MIPS32 instructions. This observation
was independently recovered from the ciphertext's strong 172-byte autocorrelation
and the modal value of each position in that period.
