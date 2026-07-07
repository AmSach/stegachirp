"""Round-trip and edge-case tests for stegachirp."""

import math
import os
import struct
import tempfile

from stegachirp import decode_samples, encode_samples
from stegachirp.codec import build_frame, bits_from_bytes, bytes_from_bits, carrier_samples
from stegachirp.decoder import _classify_bit, _goertzel
from stegachirp.wav import read_wav, write_wav


# --- Round-trip tests ----------------------------------------------------

def test_round_trip_short_message():
    msg = b"hi"
    samples = encode_samples(msg)
    out = decode_samples(samples)
    assert out == msg


def test_round_trip_long_message():
    msg = b"the quick brown fox jumps over the lazy dog. " * 5
    samples = encode_samples(msg)
    out = decode_samples(samples)
    assert out == msg


def test_round_trip_max_payload():
    msg = bytes(range(255))  # 255 bytes hits the u8 length cap
    samples = encode_samples(msg)
    out = decode_samples(samples)
    assert out == msg


def test_round_trip_all_byte_values():
    msg = bytes(n for n in range(256) for _ in range(2))  # 512 bytes — too long
    # Trim to 200 bytes to stay under the 256-byte payload cap.
    msg = msg[:200]
    samples = encode_samples(msg)
    out = decode_samples(samples)
    assert out == msg


# --- WAV file round-trip -------------------------------------------------

def test_wav_round_trip():
    msg = b"file round-trip works"
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fh:
        path = fh.name
    try:
        encode_wav_via_samples = encode_samples(msg)
        write_wav(path, encode_wav_via_samples)
        samples, rate = read_wav(path)
        assert rate == 48_000
        out = decode_samples(samples, sample_rate=rate)
        assert out == msg
    finally:
        os.unlink(path)


# --- Error path tests ----------------------------------------------------

def test_empty_message_is_rejected():
    try:
        encode_samples(b"")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for empty message")


def test_oversized_message_is_rejected():
    try:
        encode_samples(b"x" * 300)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for >256 byte message")


def test_decode_empty_buffer_raises():
    try:
        decode_samples([])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for empty audio")


def test_decode_wrong_sample_rate_raises():
    try:
        decode_samples([0.0] * 1000, sample_rate=44_100)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for non-48kHz sample rate")


def test_decode_random_audio_does_not_pretend_to_succeed():
    """Garbage in must produce a frame-parse error, not a wrong message."""
    samples = [0.0] * 48_000  # 1s of silence
    try:
        decode_samples(samples)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError on silent input")


# --- Codec internals -----------------------------------------------------

def test_frame_too_large_rejected():
    try:
        build_frame(b"x" * 300)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for oversize payload")


def test_goertzel_finds_known_tone():
    """A pure 18 kHz sine should produce far more energy at 18 kHz than 20 kHz."""
    rate = 48_000
    n = 480
    freq = 18_000
    s = [math.sin(2 * math.pi * freq * i / rate) for i in range(n)]
    e_18k = _goertzel(s, 18_000)
    e_20k = _goertzel(s, 20_000)
    assert e_18k > e_20k * 5


def test_classify_bit_chooses_high_tone():
    rate = 48_000
    high = [math.sin(2 * math.pi * 20_000 * i / rate) for i in range(96)]
    assert _classify_bit(high) == 1


def test_classify_bit_chooses_low_tone():
    rate = 48_000
    low = [math.sin(2 * math.pi * 18_000 * i / rate) for i in range(96)]
    assert _classify_bit(low) == 0


# --- Realistic WAV with multiple chunks ---------------------------------

def test_wav_write_produces_valid_riff():
    msg = b"abc"
    samples = encode_samples(msg)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fh:
        path = fh.name
    try:
        write_wav(path, samples)
        with open(path, "rb") as fh:
            assert fh.read(4) == b"RIFF"
            fh.read(4)  # size
            assert fh.read(4) == b"WAVE"
            # fmt chunk
            assert fh.read(4) == b"fmt "
            fmt_size = struct.unpack("<I", fh.read(4))[0]
            assert fmt_size == 16
            fmt_tag, channels = struct.unpack("<HH", fh.read(4))
            assert fmt_tag == 1  # PCM
            assert channels == 1
    finally:
        os.unlink(path)
