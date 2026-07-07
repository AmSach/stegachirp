"""Shared constants for StegaChirp."""

# Carrier frequencies (Hz). 18 kHz and 20 kHz are ultrasonic for most adults.
FREQ_LOW = 18_000.0
FREQ_HIGH = 20_000.0

# Audio sample rate. 48 kHz comfortably represents 20 kHz tones.
SAMPLE_RATE = 48_000

# Bit duration (seconds). 50 ms = 20 bits/sec; safe and easy to decode.
BIT_DURATION = 0.05
SAMPLES_PER_BIT = int(SAMPLE_RATE * BIT_DURATION)  # 2400

# Preamble: four 200 ms linear up-chirps, from 16 kHz to 22 kHz.
PREAMBLE_CHIRPS = 4
PREAMBLE_CHIRP_DURATION = 0.2

# Default carrier amplitude (16-bit PCM peaks at 32767; 25% = -12 dBFS).
AMPLITUDE = 8_000

# Magic word identifies a StegaChirp frame: "STGC" in ASCII little-endian.
MAGIC = b"STGC"

# Max payload bytes. Frames are small; the host audio carries the bulk.
MAX_PAYLOAD = 256

# CRC-16 polynomial (CCITT-FALSE: 0x1021, init 0xFFFF).
CRC_POLY = 0x1021
CRC_INIT = 0xFFFF
