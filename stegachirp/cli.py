"""Command-line interface for stegachirp."""

import argparse
import sys

from . import __version__
from .decoder import decode_wav
from .encoder import encode_wav


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stegachirp",
        description="Hide a secret message in an audio file using ultrasonic FSK.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    enc = sub.add_parser("encode", help="embed a message in a WAV file")
    enc.add_argument("-m", "--message", required=True, help="secret message to hide")
    enc.add_argument("-o", "--output", required=True, help="output WAV path")

    dec = sub.add_parser("decode", help="extract a message from a WAV file")
    dec.add_argument("-i", "--input", required=True, help="input WAV path")

    parser.add_argument(
        "--version", action="version", version=f"stegachirp {__version__}"
    )
    args = parser.parse_args(argv)

    try:
        if args.command == "encode":
            n = encode_wav(args.message.encode("utf-8"), args.output)
            print(f"encoded {len(args.message)} bytes into {n} samples -> {args.output}")
        else:
            msg = decode_wav(args.input)
            sys.stdout.buffer.write(msg)
            sys.stdout.buffer.write(b"\n")
    except (ValueError, OSError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
