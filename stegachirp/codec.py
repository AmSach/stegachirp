"""Bit-level framing: preamble, header, payload, CRC."""

from .constants import (
    BIT_DURATION,
    CRC_INIT,
    CRC_POLY,
    FREQ_HIGH,
    FREQ_LOW,
    MAGIC,
    MAX_PAYLOAD,
    PREAMBLE_CHIRP_DURATION,
    PREAMBLE_CHIRPS,
    SAMPLE_RATE,
    SAMPLES_PER_BIT,
)


def crc16(data: bytes) -> int:
    """CCITT-FALSE CRC-16. Returns 16-bit unsigned integer."""
    crc = CRC_INIT
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ CRC_POLY) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def build_frame(payload: bytes) -> bytes:
    """Wrap payload in [MAGIC | len(u8) | payload | crc16(le)]."""
    if not payload:
        raise ValueError("payload is empty")
    if len(payload) > MAX_PAYLOAD:
        raise ValueError(f"payload too large: {len(payload)} > {MAX_PAYLOAD}")
    body = MAGIC + bytes([len(payload)]) + payload
    body += crc16(body).to_bytes(2, "little")
    return body


def parse_frame(blob: bytes) -> bytes:
    """Recover payload from a framed byte stream. Raises on any mismatch."""
    if len(blob) < len(MAGIC) + 1 + 2:
        raise ValueError("frame too short")
    if blob[: len(MAGIC)] != MAGIC:
        raise ValueError("bad magic")
    length = blob[len(MAGIC)]
    end = len(MAGIC) + 1 + length
    if len(blob) < end + 2:
        raise ValueError("truncated frame")
    payload = blob[len(MAGIC) + 1 : end]
    crc_bytes = blob[end : end + 2]
    expected = crc16(MAGIC + bytes([length]) + payload)
    got = int.from_bytes(crc_bytes, "little")
    if got != expected:
        raise ValueError(f"crc mismatch: expected {expected:04x}, got {got:04x}")
    return payload


def bits_from_bytes(data: bytes) -> list[int]:
    """MSB-first bit list. First bit transmitted is the high bit of byte 0."""
    out: list[int] = []
    for byte in data:
        for i in range(7, -1, -1):
            out.append((byte >> i) & 1)
    return out


def bytes_from_bits(bits: list[int]) -> bytes:
    """Inverse of bits_from_bytes; pads to a whole byte if needed."""
    if len(bits) % 8 != 0:
        # pad with zeros on the right (LSB side) — we never expect partial
        # bytes from a healthy frame, but be defensive.
        bits = bits + [0] * (8 - len(bits) % 8)
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for j in range(8):
            byte = (byte << 1) | (bits[i + j] & 1)
        out.append(byte)
    return bytes(out)


def chirp_samples() -> list[float]:
    """Four linear up-chirps (16 kHz -> 22 kHz) used as a frame preamble."""
    n = int(SAMPLE_RATE * PREAMBLE_CHIRP_DURATION)
    out: list[float] = []
    f0, f1 = 16_000.0, 22_000.0
    for _ in range(PREAMBLE_CHIRPS):
        for i in range(n):
            t = i / SAMPLE_RATE
            # Linear instantaneous frequency
            inst = f0 + (f1 - f0) * (i / n)
            # Phase is the integral of 2*pi*f
            phase = 2.0 * 3.141592653589793 * (f0 * t + 0.5 * (f1 - f0) * t * t / PREAMBLE_CHIRP_DURATION)
            out.append(0.8 * (inst / 22000.0) * _sin(phase))
    return out


def _sin(x: float) -> float:
    """math.sin is fine; this wrapper just keeps the local namespace tidy."""
    import math
    return math.sin(x)


def carrier_samples(bit: int, amplitude: float) -> list[float]:
    """SAMPLES_PER_BIT samples of a single FSK bit."""
    freq = FREQ_HIGH if bit else FREQ_LOW
    out: list[float] = []
    for i in range(SAMPLES_PER_BIT):
        t = i / SAMPLE_RATE
        out.append(amplitude * _sin(2.0 * 3.141592653589793 * freq * t))
    return out


def frame_duration_seconds(num_bytes: int) -> float:
    """Approximate duration of a single encoded frame in seconds."""
    total_bits = num_bytes * 8
    return (len(chirp_samples()) / SAMPLE_RATE) + (total_bits * BIT_DURATION)
