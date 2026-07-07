"""Minimal 16-bit PCM mono WAV reader and writer."""

import struct

from .constants import SAMPLE_RATE


def write_wav(path: str, samples: list[float], sample_rate: int = SAMPLE_RATE) -> None:
    """Write a mono 16-bit PCM WAV."""
    pcm = bytearray()
    for s in samples:
        clipped = max(-1.0, min(1.0, s))
        pcm.extend(struct.pack("<h", int(clipped * 32_767.0)))

    byte_rate = sample_rate * 2  # mono × 16-bit
    num_channels = 1
    bits_per_sample = 16
    block_align = num_channels * bits_per_sample // 8  # 2 bytes
    fmt_chunk_size = 16

    with open(path, "wb") as fh:
        # RIFF header
        fh.write(b"RIFF")
        fh.write(struct.pack("<I", 36 + len(pcm)))  # file size - 8
        fh.write(b"WAVE")
        # fmt subchunk
        fh.write(b"fmt ")
        fh.write(struct.pack(
            "<I",  # chunk size
            fmt_chunk_size,
        ))
        fh.write(struct.pack(
            "<HHIIHH",  # audio format, num channels, sample rate, byte rate, block align, bits per sample
            1,                  # PCM
            num_channels,
            sample_rate,
            byte_rate,
            block_align,
            bits_per_sample,
        ))
        # data subchunk
        fh.write(b"data")
        fh.write(struct.pack("<I", len(pcm)))
        fh.write(pcm)


def read_wav(path: str) -> tuple[list[float], int]:
    """Read a mono 16-bit PCM WAV. Returns (samples, sample_rate)."""
    with open(path, "rb") as fh:
        riff = fh.read(4)
        if riff != b"RIFF":
            raise ValueError(f"not a RIFF file (got {riff!r})")
        fh.read(4)  # file size
        wave = fh.read(4)
        if wave != b"WAVE":
            raise ValueError(f"not a WAVE file (got {wave!r})")

        sample_rate = 0
        pcm = b""

        while True:
            header = fh.read(8)
            if len(header) < 8:
                break
            sub_id, sub_size = struct.unpack("<4sI", header)
            if sub_id == b"fmt ":
                fmt = fh.read(sub_size)
                # audio_format, num_channels, sample_rate, byte_rate, block_align, bits_per_sample
                audio_format, num_channels, sample_rate, _byte_rate, _block, _bits = struct.unpack(
                    "<HHIIHH", fmt[:16]
                )
                if audio_format != 1:
                    raise ValueError(f"unsupported audio format {audio_format} (only PCM=1)")
                if num_channels != 1:
                    raise ValueError(f"only mono supported (got {num_channels} channels)")
            elif sub_id == b"data":
                pcm = fh.read(sub_size)
                break
            else:
                fh.read(sub_size)  # skip unknown subchunk

    if sample_rate == 0 or not pcm:
        raise ValueError("WAV is missing fmt or data subchunk")

    samples: list[float] = []
    for i in range(0, len(pcm), 2):
        s = struct.unpack("<h", pcm[i:i + 2])[0]
        samples.append(s / 32_768.0)
    return samples, sample_rate
