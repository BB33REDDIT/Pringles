import argparse
import os
import sys

import sound_crypto

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "receivers"))
from acoustic_decoder import FS, F_C, SAMPLES_PER_SYMBOL, capture_from_mic, decode_signal
from decode_wav import read_wav_mono


def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--wav", metavar="PATH")
    src.add_argument("--listen", type=float, metavar="SECONDS")
    ap.add_argument("--key")
    args = ap.parse_args()

    signal = read_wav_mono(args.wav) if args.wav else capture_from_mic(FS, args.listen)
    frames = decode_signal(signal, FS, SAMPLES_PER_SYMBOL, F_C)

    if not frames:
        print("No message decoded.")
        return

    for ok, payload in frames:
        if not ok:
            print("[CRC-FAIL] corrupted in transit")
            continue
        if args.key:
            data = sound_crypto.decrypt(args.key, payload)
            if data is None:
                print("[KEY-FAIL] wrong key, or the message wasn't encrypted")
                continue
        else:
            data = payload
        print(f"[OK ] {data.decode('utf-8', errors='replace')}")


if __name__ == "__main__":
    main()
