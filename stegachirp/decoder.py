"""Decode a secret message out of audio samples."""

import math

from .codec import (
    bytes_from_bits,
    carrier_samples,
    chirp_samples,
    parse_frame,
)
from .constants import (
    AMPLITUDE,
    FREQ_HIGH,
    FREQ_LOW,
    MAX_PAYLOAD,
    SAMPLE_RATE,
    SAMPLES_PER_BIT,
)


def _goertzel(samples: list[float], target_freq: float) -> float:
    """Single-bin Goertzel — gives the magnitude at one frequency in O(N)."""
    n = len(samples)
    k = int(0.5 + (n * target_freq) / SAMPLE_RATE)
    w = (2.0 * math.pi / n) * k
    coeff = 2.0 * math.cos(w)
    q0 = q1 = q2 = 0.0
    for s in samples:
        q0 = coeff * q1 - q2 + s
        q2 = q1
        q1 = q0
    return math.sqrt(q1 * q1 + q2 * q2 - coeff * q1 * q2)


def _preamble_offset(samples: list[float]) -> int:
    """Find the start of the bitstream by sliding the chirp template across.

    We use a simple correlation: sum the absolute value of the difference
    between the chirp envelope and the input. Lowest difference = best match.
    """
    template = chirp_samples()
    n = len(template)
    if len(samples) < n:
        raise ValueError("audio shorter than one chirp preamble")
    best = -1
    best_pos = 0
    step = SAMPLES_PER_BIT  # scan at bit-rate resolution
    for i in range(0, len(samples) - n, step):
        energy = sum(abs(samples[i + j] - template[j]) for j in range(n))
        # We want LOW energy (small difference). Track the minimum.
        if best < 0 or energy < best:
            best = energy
            best_pos = i
    return best_pos + n  # bits start AFTER the preamble


def _classify_bit(samples: list[float]) -> int:
    """Return 0 or 1 by comparing Goertzel energy at the two FSK tones."""
    e_low = _goertzel(samples, FREQ_LOW)
    e_high = _goertzel(samples, FREQ_HIGH)
    return 1 if e_high > e_low else 0


def decode_samples(
    samples: list[float],
    *,
    sample_rate: int = SAMPLE_RATE,
) -> bytes:
    """Recover the original message bytes from a stegachirp buffer.

    Raises ValueError if the preamble, magic, length, or CRC don't match.
    """
    if sample_rate != SAMPLE_RATE:
        raise ValueError(
            f"only {SAMPLE_RATE} Hz is supported (got {sample_rate})"
        )
    if not samples:
        raise ValueError("empty audio buffer")

    bit_start = _preamble_offset(samples)
    bits: list[int] = []
    pos = bit_start
    # 4-byte header (MAGIC) + 1-byte length + payload (≤ MAX_PAYLOAD) + 2-byte CRC
    max_bits = (4 + 1 + MAX_PAYLOAD + 2) * 8
    while pos + SAMPLES_PER_BIT <= len(samples) and len(bits) < max_bits:
        window = samples[pos : pos + SAMPLES_PER_BIT]
        bits.append(_classify_bit(window))
        pos += SAMPLES_PER_BIT

    blob = bytes_from_bits(bits)
    return parse_frame(blob)


def decode_wav(path: str) -> bytes:
    """Convenience wrapper: read a WAV file, return the decoded message."""
    from .wav import read_wav
    samples, _ = read_wav(path)
    return decode_samples(samples)
