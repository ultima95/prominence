# Security Model and Bypasses

## XOR key `_k._D` [C]

32-byte key confirmed from binary `.rdata`:
```python
_D = bytes([0x93,0x96,0x17,0xc2,0x65,0x20,0x2d,0x8e,
            0xa6,0x4d,0xe0,0x47,0x86,0xf7,0xac,0xae,
            0x25,0x2a,0xd4,0x57,0x41,0x10,0x26,0xa1,
            0x8b,0x74,0x1a,0xd2,0x23,0xe9,0x72,0x2d])
```

Used by `q_b` to XOR-decode purpose strings at runtime (obfuscation). All purpose constants in `q_b.py` are the decoded values (`agear_pov`, `engine_speed`, etc.). Standalone version stores them decoded directly — the XOR step is not needed.

## Build mode `_build_mode.py` [C]

```python
SIGNER_SHA256 = 'B9E5AA09A0A16B5F63FE0073D781AD13DC99C973558D7986306D63E48AF14C5E'
MODE = 'release'
```

`SIGNER_SHA256` = SHA-256 of the signer certificate used to sign GamePack responses with Ed25519. The original `prominence_shared.auth.a_a.verify_game_pack()` checks this certificate before accepting a GamePack from the server.

**Bypass in standalone:** `game_pack_local.load_game_pack()` loads JSON directly and never calls `verify_game_pack()`. Certificate and signature field are irrelevant.

## Auth bypass (`auth_local.py`)

Original flow:
```
Client → POST /api/v1/auth → JWT → UserSession (time-limited, server-validated)
RefreshWorker → polls /api/v1/refresh every N minutes
```

Standalone bypass:
```python
get_local_session() → UserSession(code='dev', codes=ALL_CODES, ...)
RefreshWorker.run() → returns local session immediately, no network
```

## `l_a.py` — log encryption (not used in standalone)

Original tool encrypts `.plog` files with ChaCha20 + RSA-OAEP + HMAC. Standalone replaces this with plain `logging.StreamHandler`. `logging_setup.py` imports `l_a` but standalone overrides the handler before any log records are written.

The `l_a` module is included as-is (read-only RE source) but its `EncryptedLogHandler` is never activated.
