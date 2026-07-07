"""StegaChirp — embed secret messages inside audio files using ultrasonic FSK.

The signal lives at 18 kHz / 20 kHz, so the message is inaudible to most adults
and invisible to casual listeners. A short chirp preamble locks the receiver
onto the bit stream; CRC-16 protects against bit errors.
"""

from .encoder import encode_wav, encode_samples
from .decoder import decode_wav, decode_samples
from .wav import read_wav, write_wav

__version__ = "0.1.0"
__all__ = [
    "encode_wav",
    "encode_samples",
    "decode_wav",
    "decode_samples",
    "read_wav",
    "write_wav",
]
