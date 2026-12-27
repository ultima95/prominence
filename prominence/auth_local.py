from __future__ import annotations

import datetime

from prominence_shared.auth.codes import ALL_CODES
from prominence_shared.auth.types import UserSession


def get_local_session() -> UserSession:
    return UserSession(
        code='dev',
        codes=list(ALL_CODES),
        can=None,
        beta_codes=[],
        badges=[],
        event_badges=[],
        display_name='Internal Dev',
        client_time_at_login=datetime.datetime.now(datetime.timezone.utc),
        actions=None,
        blocks=None,
        campaign_id=None,
        can_enter=None,
        claimable=False,
        claimed=False,
        clamp_referral_count=0,
        created_at=None,
        earned_at=None,
        earned_minutes=0,
        events=[],
    )
