# module: prominence.core.gamestate.activity
# RE source: runtime.dll, module init VA 0x18197d2d0
# Confidence: [C] all enum values, function names, BLOCKED_STATES/NO_SHIP_STATES names confirmed
from __future__ import annotations

import sys

if sys.version_info >= (3, 11):
    from enum import StrEnum
else:
    from enum import Enum
    class StrEnum(str, Enum):  # type: ignore[no-redef]
        pass


class ActivityState(StrEnum):  # line 9 [C]
    CLOSING_GAME       = 'closing_game'       # [C]
    CUTSCENE           = 'cutscene'            # [C]
    GEAR_SELECTION     = 'gear_selection'      # [C]
    IN_PT              = 'in_pt'               # [C] in party
    LOADING            = 'loading'             # [C]
    LOGIN_SCREEN       = 'login_screen'        # [C]
    PLAY_SOLO          = 'play_solo'           # [C]
    SELECTING_CHANNEL  = 'selecting_channel'   # [C]
    UNKNOWN            = 'unknown'             # [C]


# Frozensets used by q_b/session modules [C] — exact members [I]
BLOCKED_STATES: frozenset[ActivityState] = frozenset({
    ActivityState.LOADING,
    ActivityState.LOGIN_SCREEN,
    ActivityState.SELECTING_CHANNEL,
    ActivityState.CLOSING_GAME,
    ActivityState.CUTSCENE,
    ActivityState.GEAR_SELECTION,
})  # [I] exact set; names confirmed [C]

NO_SHIP_STATES: frozenset[ActivityState] = frozenset({
    ActivityState.LOADING,
    ActivityState.LOGIN_SCREEN,
    ActivityState.SELECTING_CHANNEL,
    ActivityState.CLOSING_GAME,
})  # [I] exact set; names confirmed [C]


def state_label(state: ActivityState) -> str:  # line 20 [C]
    return state.value.replace('_', ' ').title()  # [I]


def parse_in_party(raw: int) -> ActivityState:  # line 24 [C]
    if raw:  # [I]
        return ActivityState.IN_PT
    return ActivityState.PLAY_SOLO


def resolve_player_state(session: object) -> ActivityState:  # line 52 [C]
    # [I] reads game memory via session reader to determine current activity state
    raise NotImplementedError  # [I]
