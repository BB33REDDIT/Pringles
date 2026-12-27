"""sound_recv.py — acoustic receiver for arbitrary UTF-8 messages.

    python sound_recv.py --wav out.wav     decode a file from sound-send
    python sound_recv.py --listen 15       listen on the mic for 15s

Parameters match sound-send; the DSP is reused from ../receivers.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "receivers"))
from acoustic_decoder import FS, F_C, SAMPLES_PER_SYMBOL, capture_from_mic, decode_signal
from decode_wav import read_wav_mono


def main() -> None:
    ap = argparse.ArgumentParser(description="Decode an acoustic message.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--wav", metavar="PATH", help="decode a WAV from sound-send")
    src.add_argument("--listen", type=float, metavar="SECONDS", help="record from the mic")
    args = ap.parse_args()

    signal = read_wav_mono(args.wav) if args.wav else capture_from_mic(FS, args.listen)
    frames = decode_signal(signal, FS, SAMPLES_PER_SYMBOL, F_C)

    if not frames:
        print("No message decoded.")
        return
    for ok, payload in frames:
        tag = "OK " if ok else "CRC-FAIL"
        print(f"[{tag}] {payload.decode('utf-8', errors='replace')}")


if __name__ == "__main__":
    main()
