# AETHER Archiver

A native ARM64 Android lossless archiver. The compression and decompression engine is written in Rust and called from Kotlin through JNI.

## What it does

- Creates .aeth archives from one or multiple selected files.
- Restores the original files into a folder selected through Android's Storage Access Framework.
- Verifies restored data with CRC-32 before reporting success.
- Keeps file I/O local to the device.
- Has no root requirement and no network permission.

## Compression engine

AETHER CM v1 is an experimental adaptive context-mixing codec:

- Eight separately allocated hashed context-counter tables: partial-byte/order-0, orders 1–4, order-6, a sparse context, and a word/identifier context.
- A ninth prediction source tracks repeated byte sequences and predicts the next byte.
- A per-bit-position adaptive mixer combines the nine predictions.
- A 33-point adaptive probability map calibrates the mixed estimate.
- A 32-bit binary arithmetic coder encodes the bitstream.
- Counters and mixer weights update online from each decoded/encoded bit.

The Android build limits a single uncompressed bundle to 48 MiB to keep peak memory use bounded on phones. The archive format has a 20-byte header containing the AETH signature, version, original payload length, and CRC-32, followed by the arithmetic-coded payload. The decoded bundle stores file names and file contents.

## Build

The aether-android GitHub Actions workflow runs Rust round-trip tests, cross-compiles the aarch64-linux-android native library, builds the debug APK, and uploads the aether-android-arm64-debug artifact.

## Notes

This is a new experimental codec implementation, not a drop-in implementation of ZIP, Zstandard, or the earlier standalone AETHER CM code sketch. It is lossless: it never discards input data, but it cannot guarantee that every input becomes smaller. Already-compressed and high-entropy files may produce archives slightly larger than the originals. Compression ratio and speed still need benchmarking against established codecs before making performance claims.
