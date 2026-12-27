import hashlib
import os
import struct
import time

MAGIC = b"SND1"
_MASK = 0xFFFFFFFF


def _rotl(x, n):
    return ((x << n) | (x >> (32 - n))) & _MASK


def _quarter(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & _MASK; s[d] ^= s[a]; s[d] = _rotl(s[d], 16)
    s[c] = (s[c] + s[d]) & _MASK; s[b] ^= s[c]; s[b] = _rotl(s[b], 12)
    s[a] = (s[a] + s[b]) & _MASK; s[d] ^= s[a]; s[d] = _rotl(s[d], 8)
    s[c] = (s[c] + s[d]) & _MASK; s[b] ^= s[c]; s[b] = _rotl(s[b], 7)


def _block(key, counter, nonce):
    const = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
    state = const + list(struct.unpack("<8I", key)) + [counter] + list(struct.unpack("<3I", nonce))
    w = state[:]
    for _ in range(10):
        _quarter(w, 0, 4, 8, 12); _quarter(w, 1, 5, 9, 13)
        _quarter(w, 2, 6, 10, 14); _quarter(w, 3, 7, 11, 15)
        _quarter(w, 0, 5, 10, 15); _quarter(w, 1, 6, 11, 12)
        _quarter(w, 2, 7, 8, 13); _quarter(w, 3, 4, 9, 14)
    return b"".join(struct.pack("<I", (w[i] + state[i]) & _MASK) for i in range(16))


def _xor(key, nonce, counter, data):
    out = bytearray()
    i = 0
    while i < len(data):
        ks = _block(key, counter, nonce)
        for j in range(64):
            if i + j >= len(data):
                break
            out.append(data[i + j] ^ ks[j])
        i += 64
        counter = (counter + 1) & _MASK
    return bytes(out)


def _key(passphrase):
    return hashlib.sha256(passphrase.encode("utf-8")).digest()


def encrypt(passphrase, msg):
    nonce = hashlib.sha256(struct.pack("<Q", time.time_ns() & 0xFFFFFFFFFFFFFFFF) + os.urandom(8)).digest()[:12]
    return nonce + _xor(_key(passphrase), nonce, 0, MAGIC + msg)


def decrypt(passphrase, blob):
    if len(blob) < 16:
        return None
    plain = _xor(_key(passphrase), blob[:12], 0, blob[12:])
    if plain[:4] != MAGIC:
        return None
    return plain[4:]


if __name__ == "__main__":
    assert _key("abc") == hashlib.sha256(b"abc").digest()
    b = encrypt("pw", "héllo 🔒".encode("utf-8"))
    assert decrypt("pw", b).decode("utf-8") == "héllo 🔒"
    assert decrypt("bad", b) is None
    print("sound_crypto self-check passed.")
