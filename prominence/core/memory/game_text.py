# module: prominence.core.memory.game_text
# RE source: runtime.dll, module init VA 0x181bc8af0
# Confidence: [C] all function names confirmed
from __future__ import annotations

import unicodedata


def clean(text: str) -> str:  # line 9 [C]
    return text.strip().replace('\x00', '')  # [I]


def A3(raw: bytes) -> str:  # line 12 [C] internal decoder
    for enc in ('utf-16-le', 'utf-8', 'latin-1'):  # [I]
        try:
            return raw.split(b'\x00\x00')[0].decode(enc) if enc == 'utf-16-le' else raw.split(b'\x00')[0].decode(enc)
        except (UnicodeDecodeError, ValueError):
            continue
    return raw.decode('latin-1', errors='replace')  # [I]


def decode(raw: bytes, encoding: str = 'utf-8') -> str:  # line 19 [C]
    nul = raw.find(b'\x00')
    data = raw[:nul] if nul >= 0 else raw
    return data.decode(encoding, errors='replace')  # [I]


def ascii_fold(text: str) -> str:  # line 28 [C]
    return unicodedata.normalize('NFKD', text).encode('ascii', errors='ignore').decode('ascii')  # [I]


def read(reader: object, addr: int, max_len: int = 256) -> str | None:  # line 32 [C]
    try:
        raw = reader.read_bytes(addr, max_len)  # [I]
        return decode(raw)
    except Exception:
        return None
