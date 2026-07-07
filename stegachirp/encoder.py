"""Encode a secret message into audio samples."""

from .codec import bits_from_bytes, build_frame, carrier_samples, chirp_samples
from .constants import SAMPLE_RATE

DEFAULT_AMPLITUDE = 0.1  # normalized 0..1; inaudible at 18-20 kHz


def encode_samples(
    message: bytes,
    *,
    sample_rate: int = SAMPLE_RATE,
    amplitude: float = DEFAULT_AMPLITUDE,
) -> list[float]:
    """Return a mono float64 audio buffer carrying the encoded message.

    The buffer starts with the chirp preamble, then FSK-modulated frame bits,
    then silence. Use ``write_wav`` to save to disk.
    """
    if sample_rate != SAMPLE_RATE:
        raise ValueError(
            f"only {SAMPLE_RATE} Hz is supported (got {sample_rate})"
        )
    if not message:
        raise ValueError("message is empty")
    if not (0.0 < amplitude <= 1.0):
        raise ValueError("amplitude must be in (0, 1]")

    frame = build_frame(message)
    bits = bits_from_bytes(frame)
    amp = amplitude * 32_767.0  # convert 0..1 -> 16-bit peak scale

    out: list[float] = []
    out.extend(chirp_samples())
    for bit in bits:
        out.extend(carrier_samples(bit, amp))
    return out


def encode_wav(
    message: bytes,
    path: str,
    *,
    amplitude: float = DEFAULT_AMPLITUDE,
) -> int:
    """Encode a message and write it as a 48 kHz 16-bit PCM mono WAV.

    Returns the number of audio samples written.
    """
    from .wav import write_wav
    samples = encode_samples(message, amplitude=amplitude)
    write_wav(path, samples)
    return len(samples)
