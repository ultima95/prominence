from __future__ import annotations

# module: prominence.core.services.gate_service
# init VA: 0x1824933b0
# Gate methods confirmed from string evidence; bodies [I]


def common_gates_pass(session) -> bool:
    # [I] checks multiple common preconditions before allowing a feature action
    if not getattr(session, 'attached', False):
        return False
    return True


def skill_tab_matches(session, skill_name: str) -> bool:
    # [I] checks active skill tab matches the given skill name
    active = getattr(session, 'active_skill_tab', None)
    return active == skill_name


def is_game_focused(session) -> bool:
    # [I] checks game window has focus
    return bool(getattr(session, 'game_focused', False))


def is_typing(session) -> bool:
    # [I] checks player is currently in a text input
    return bool(getattr(session, 'typing', False))


def is_aiming(session) -> bool:
    # [I] checks player is in aiming/targeting mode
    return bool(getattr(session, 'aiming', False))
