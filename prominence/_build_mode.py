# module: prominence._build_mode
# RE source: runtime.dll, file 0x4c68502+
# Confidence: [C] SIGNER_SHA256 value confirmed from binary; mode string [C]
from __future__ import annotations

# [C] SHA-256 of the DER-encoded signer certificate (self-signed)
# Subject CN = Issuer CN = "Prominence Local Release Testing"
# Validity: 2026-08-14 → 2029-08-14
SIGNER_SHA256 = 'B9E5AA09A0A16B5F63FE0073D781AD13DC99C973558D7986306D63E48AF14C5E'  # [C]

# [C] mode string; runtime logs mode=release
HARDENED_RELEASE = True  # [C/I]
MODE = 'release'         # [C]
