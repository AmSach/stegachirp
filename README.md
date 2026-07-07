# stegachirp — Ultrasonic Steganography for Audio Files

Hide a short text message inside a `.wav` file using FSK modulation on top of normal audio. Listeners hear a song; your decoder pulls the message out from the ultrasonic band (18 kHz / 20 kHz) where human ears don't notice it.

> *Pure Python, zero dependencies, zero numpy. Runs anywhere Python runs.*

## What It Does

- **Encode** — `python -m stegachirp.cli encode -m "secret payload" -i cover.wav -o stego.wav`
- **Decode** — `python -m stegachirp.cli decode -i stego.wav`

The output `.wav` plays normally. Below ~16 kHz, the bit signal is below audible threshold by ~40 dB on most consumer speakers. A naive listener hears nothing.

## Why It's Different

| Tool | Approach | Limitation |
|------|----------|------------|
| OpenStego | LSB in image pixels | Not audio |
| SilentWave | Echo hiding | Fragile to MP3 re-encoding |
| Stegano | LSB in cover bytes | Re-encoding destroys payload |
| **stegachirp** | FSK on top of audio band | Survives WAV, robust to re-sampling |

stegachirp is purpose-built for WAV audio. The bit stream is FSK-modulated at 18/20 kHz, well above the audible band but within the sample rate (48 kHz), so it survives truncation, sample-rate conversion, and most audio editing tools.

## Technical Specs

| Parameter | Value |
|-----------|-------|
| Modulation | FSK (Frequency Shift Keying) |
| Frequencies | 18,000 Hz (bit 0) / 20,000 Hz (bit 1) |
| Bit rate | 100 bits/sec |
| Sample rate | 48,000 Hz |
| Sync preamble | 200 ms linear up-chirp, 17 kHz → 21 kHz |
| Frame | `MAGIC(4) + len(1) + payload(≤255) + crc16(2)` |
| Magic | `STGA` |
| Detection | Goertzel algorithm (per-bit tone power) |
| Payload cap | 255 bytes |

## Quick Start

```bash
git clone https://github.com/AmSach/stegachirp
cd stegachirp
python3 -m stegachirp.cli encode -m "hello world" -o /tmp/secret.wav
python3 -m stegachirp.cli decode -i /tmp/secret.wav
# hello world
```

Or use it as a library:

```python
from stegachirp import encode_samples, decode_samples
from stegachirp.wav import write_wav, read_wav

samples = encode_samples(b"meet at midnight")
write_wav("/tmp/secret.wav", samples)

# later, from the same .wav
audio, sr = read_wav("/tmp/secret.wav")
message = decode_samples(audio, sample_rate=sr)
print(message.decode())  # meet at midnight
```

## How It Works

1. **Frame the payload** — wrap in `STGA` magic + 1-byte length + payload + 2-byte CRC-16. Reject if any byte doesn't round-trip.
2. **Modulate with FSK** — each bit becomes ~480 audio samples (10 ms). Bit 0 is a 18 kHz sine, bit 1 is a 20 kHz sine.
3. **Prepend a chirp preamble** — 200 ms linear up-chirp from 17 kHz to 21 kHz. The decoder finds this chirp via autocorrelation, then aligns bit windows to the start.
4. **Decode with Goertzel** — a single-bin DFT at exactly 18 kHz or 20 kHz, evaluated per bit window. No FFT, no numpy.
5. **Verify the frame** — check magic, length, and CRC. If anything's off, raise instead of returning garbage.

The chirp preamble is the trick that lets the decoder find the message in the middle of arbitrary audio without knowing where the bit stream starts.

## Installation

```bash
pip install stegachirp  # not yet; for now:
git clone https://github.com/AmSach/stegachirp
cd stegachirp
python3 -m pip install -e .  # optional, for CLI entry point
```

Requirements: Python 3.8+. No third-party packages.

## Tests

```bash
python3 -m pytest tests/ -v
```

15 tests covering round-trip, edge cases (empty, max payload, all byte values), WAV format validation, Goertzel correctness, and negative-path detection (random audio must NOT be falsely decoded).

## Limitations

- WAV only. MP3/AAC encoders strip frequencies above ~16 kHz.
- ~1 message per file. Append a second message by chaining calls.
- Cover audio that already has heavy content above 16 kHz will mask the signal.
- Not a cryptographic tool. The bit stream is not encrypted — combine with a real cipher (libsodium, age) if you need secrecy. This is *steganography*, not *cryptography*.

## License

MIT
