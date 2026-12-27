# module: prominence_shared.auth.entitlement_types
# RE source: runtime.dll, module init VA 0x183ec8e30, slot annotated 902 lines
# Confidence: [C] all class/method names, field names, status constants confirmed
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


ACTIVE    = 'ACTIVE'     # [C]
ENDED     = 'ENDED'      # [C]
SCHEDULED = 'SCHEDULED'  # [C]


@dataclass
class EntitlementItem:  # line 10 [C]
    key: str                     # [C]
    kind: str                    # [C] one of ACTIVE / ENDED / SCHEDULED
    game: str                    # [C]
    features: list[str]          # [C]
    expires_at: datetime | None  # [C]
    items: list                  # [C]


@dataclass
class Entitlements:  # line 21 [C]
    active: list[EntitlementItem]  # [C]
    ended: list[EntitlementItem]   # [C]

    def held(self) -> list[EntitlementItem]:  # line 26 [C]
        return [i for i in self.active if i.kind == ACTIVE]  # [I]

    def ended_items(self) -> list[EntitlementItem]:  # line 29 [C] (original name: ended)
        return self.ended  # [I]
