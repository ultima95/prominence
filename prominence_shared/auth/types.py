# module: prominence_shared.auth.types
# RE source: runtime.dll, module init VA 0x183f7c100, constants base 0x185492b40
# Confidence: [C] all class names/lines, field names confirmed by Nuitka slot decode (232KB annotated)
#             [I] field types, ordering, method bodies
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


# Sentinel version string [C]
_VERSION_ZERO = '0.0.0'


@dataclass
class BadgeHolding:  # line 20 [C]
    badge_display: Any = None   # [C] field name
    badge_progress: Any = None  # [C] field name


@dataclass
class UserSession:  # line 27 [C]
    # Field names all confirmed [C]; ordering [I]
    code: str = ''
    codes: list[str] = field(default_factory=list)
    can: Any = None                              # [C] permission object
    beta_codes: list[str] = field(default_factory=list)
    badges: list[Any] = field(default_factory=list)
    event_badges: list[Any] = field(default_factory=list)   # [C]
    display_name: str = ''
    client_time_at_login: Optional[datetime] = None          # [C]
    actions: Any = None                                      # [C]
    blocks: Any = None                                       # [C]
    campaign_id: Optional[str] = None                        # [C]
    can_enter: Any = None                                    # [C]
    claimable: bool = False                                  # [C]
    claimed: bool = False                                    # [C]
    clamp_referral_count: int = 0                            # [C]
    created_at: Optional[datetime] = None                   # [C]
    earned_at: Optional[datetime] = None                    # [C]
    earned_minutes: int = 0                                  # [C]
    events: list[Any] = field(default_factory=list)         # [C]
    _all_perms_inc_parents: Any = field(default=None, repr=False)  # [C]

    def __post_init__(self) -> None:  # line 51 [C]
        # [I] computes _all_perms_inc_parents from codes
        pass


@dataclass
class RedeemedItem:  # line 78 [C]
    code: str = ''    # [C]
    display: str = '' # [C]


@dataclass
class LicenseRedemption:  # line 87 [C]
    # [I] fields
    code: str = ''
    display: str = ''


@dataclass
class Notification:  # line 96 [C]
    body: str = ''               # [C]
    category: str = ''           # [C]
    created_at: Optional[datetime] = None  # [C]
    # [I] other fields
    campaign_id: Optional[str] = None  # [C]
    can_enter: Any = None              # [C]
    claimable: bool = False            # [C]


@dataclass
class NotificationFeed:  # line 114 [C]
    # [I] fields
    notifications: list[Notification] = field(default_factory=list)
    counts: Any = None


@dataclass
class NotificationCounts:  # line 123 [C]
    # [I] fields
    total: int = 0
    unread: int = 0


@dataclass
class ReferralStatus:  # line 130 [C]
    # [I] fields
    code: Optional[str] = None
    clamp_referral_count: int = 0  # [C]


@dataclass
class ReferralApplied:  # line 137 [C]
    added_days: int = 0      # [C]
    added_minutes: int = 0   # [C]
    added_months: int = 0    # [C]
    added_label: str = ''    # [C]
