# module: prominence.l_a
# RE source: runtime.dll, source path prominence\l_a.py
# module init VA 0x182572370; constant slots base 0x1853c5200 (160 slots)
# Confidence: [C] all function names, signatures, algorithms confirmed by Ghidra decompile
# Note: encrypt_record is blocked because RSA-3072 modulus n was not extracted in this recovery pass.
# Decryption of .plog plaintext also requires the RSA private key (not shipped).
from __future__ import annotations

import hashlib
import hmac
import secrets
import struct
from typing import Optional

# [C] Module-level constants (from decoded constant slots)
AO = b'PLOG\x01'                        # [C] magic header
AP = 3072                                # [C] RSA key size bits
A3 = AP // 8                             # [C] = 384 bytes (RSA block size)
AQ = 65537                               # [C] RSA public exponent e
# AG = 3072-bit RSA public key n [C] — not embedded here (too large; in binary constant slot 151)
AR: bytes = bytes.fromhex('96607e84b172030f')  # [C] sha256(n_bytes)[:8]
FILE_HEADER: bytes = AO + AR             # [C] = 504c4f470196607e84b172030f
A1 = 32                                  # [C] key length
A7 = 12                                  # [C] nonce length
AH = 64                                  # [C] HMAC-SHA256 output + key length
AA = 32                                  # [C]
AS = 1048576                             # [C] 1 MiB max record payload
AI = 32 + 8 + 12 + 384 + 32             # [C] = 468 bytes overhead per record
AJ = b'Prominence encrypted log record v1'  # [C] HMAC domain label (not stored in record)
AE = b'expand 32-byte k'                 # [C] ChaCha20 constant


def AK(seed: bytes, length: int) -> bytes:  # line 27 [C]
    out = bytearray()
    for i in range((length + 31) // 32):
        out.extend(hashlib.sha256(seed + i.to_bytes(4, 'big')).digest())
    return bytes(out[:length])


def AB(left: bytes, right: bytes) -> bytes:  # line 34 [C]
    return bytes(x ^ y for x, y in zip(left, right, strict=True))


def AT(message: bytes) -> bytes:  # line 37 [C] RSA-OAEP-SHA256 encrypt
    # Uses 3072-bit public key n (slot 151); e=65537; empty label; max 318 bytes input
    # Returns 384-byte ciphertext. [C] algorithm confirmed; n value not embedded here [I]
    raise NotImplementedError('RSA-OAEP requires public key n (not embedded in this recovery)')  # [I]


def A8(value: int, count: int) -> int:  # line 52 [C] 32-bit rotate
    count &= 31
    return ((value << count) | (value >> (32 - count))) & 0xffffffff


def A5(state: list[int], a: int, b: int, c: int, d: int) -> None:  # line 57 [C] ChaCha quarter-round
    state[a] = (state[a] + state[b]) & 0xffffffff; state[d] ^= state[a]; state[d] = A8(state[d], 16)
    state[c] = (state[c] + state[d]) & 0xffffffff; state[b] ^= state[c]; state[b] = A8(state[b], 12)
    state[a] = (state[a] + state[b]) & 0xffffffff; state[d] ^= state[a]; state[d] = A8(state[d], 8)
    state[c] = (state[c] + state[d]) & 0xffffffff; state[b] ^= state[c]; state[b] = A8(state[b], 7)


def AU(key: bytes, counter: int, nonce: bytes) -> bytes:  # line 68 [C] ChaCha20 block
    state = list(struct.unpack('<4I', AE))
    state += list(struct.unpack('<8I', key))
    state += [counter]
    state += list(struct.unpack('<3I', nonce))
    initial = state[:]
    for _ in range(10):
        A5(state, 0, 4, 8, 12); A5(state, 1, 5, 9, 13)
        A5(state, 2, 6, 10, 14); A5(state, 3, 7, 11, 15)
        A5(state, 0, 5, 10, 15); A5(state, 1, 6, 11, 12)
        A5(state, 2, 7, 8, 13); A5(state, 3, 4, 9, 14)
    state = [(state[i] + initial[i]) & 0xffffffff for i in range(16)]
    return struct.pack('<16I', *state)


def AV(key: bytes, nonce: bytes, data: bytes) -> bytes:  # line 88 [C] pure-Python ChaCha20
    out = bytearray()
    for offset in range(0, len(data), 64):
        counter = 1 + offset // 64
        block = AU(key, counter, nonce)
        chunk = data[offset:offset + 64]
        out.extend(AB(block[:len(chunk)], chunk))
    return bytes(out)


def AL(key: bytes, nonce: bytes, data: bytes) -> bytes:  # line 160 [C] ChaCha20 dispatcher
    if len(key) != 32:
        raise ValueError('ChaCha20 key must be 32 bytes')
    if len(nonce) != 12:
        raise ValueError('ChaCha20 nonce must be 12 bytes')
    nblocks = (len(data) + 63) // 64
    if nblocks > 0xffffffff:
        raise ValueError('Data too large for ChaCha20')
    try:
        import numpy as np
        return _AY_numpy(np, key, nonce, data, nblocks)  # [I] numpy path
    except ImportError:
        return AV(key, nonce, data)


def _AY_numpy(np, key: bytes, nonce: bytes, data: bytes, nblocks: int) -> bytes:  # line 113 [C/I]
    # numpy-vectorised ChaCha20 — body [I], algorithm same as AV
    return AV(key, nonce, data)  # [I] fallback; vectorised implementation not recovered


def encrypt_record(plaintext: bytes, sequence: int, previous_frame_hash: bytes) -> bytes:  # line 179 [C]
    # [C] Record format from plog_layout_verified.txt + la_function_map.txt
    # Overhead = 468 bytes: 32 (RSA-OAEP encrypted segment key) + 8 (u64 BE sequence) + 12 (nonce) + 384 (RSA output) + 32 (HMAC)
    # The 32-byte RSA-OAEP block carries the per-record ChaCha20+HMAC key (R).
    # Encryption needs the RSA-3072 public key modulus n (slot AG, constant slot 151), which was not extracted.
    raise NotImplementedError(
        'encrypt_record: RSA-3072 public key modulus n not embedded in this recovery — cannot complete OAEP encryption'
    )


def AZ(body: bytes, secret: bytes) -> tuple[int, bytes, bytes]:  # line 199 [C] HMAC verify + decrypt
    # secret = 64-byte R: R[:32] = ChaCha key, R[32:] = HMAC key [C]
    if len(secret) != 64:
        raise ValueError('secret must be 64 bytes')
    # body layout [C]: [u64 BE sequence][12-byte nonce][ciphertext][32-byte HMAC]
    # (This is the payload after the 32-byte RSA-OAEP block is stripped by the caller.)
    if len(body) < 8 + 12 + 32:
        raise ValueError('body too short')
    seq_bytes = body[:8]
    nonce = body[8:20]
    mac_expected = body[-32:]
    ciphertext = body[20:-32]
    mac_actual = hmac.new(secret[32:], seq_bytes + nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(mac_actual, mac_expected):
        raise ValueError('HMAC verification failed')
    plaintext = AV(secret[:32], nonce, ciphertext)
    sequence = int.from_bytes(seq_bytes, 'big')
    prev_hash = plaintext[:32]  # first 32 bytes of plaintext = previous_frame_hash [C]
    return sequence, prev_hash, plaintext[32:]
