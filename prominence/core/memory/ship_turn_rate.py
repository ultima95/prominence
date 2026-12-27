# module: prominence.core.memory.ship_turn_rate
# RE source: runtime.dll, cli_out/write_funcs/ship_cfg.annot.c,
#            ship_read.annot.c, ship_write_targets.annot.c
# Confidence: [C] all numeric literals confirmed; TurnCfg field names [I]
from __future__ import annotations

import dataclasses
from typing import Any

# Numeric constants [C] from extracted/numeric_offsets_findings.txt + decompile
DEG       = 57.2957763671875  # float32 180/pi [C]
_MIN_BONUS = -0.95             # [C]
_SANE_LO   = 0.2               # [C]
_SANE_HI   = 20.0              # [C]
_BOOST_MUL = 1.05              # [C]
_NORMAL_MUL = 0.98             # [C]

STATES = ('normal', 'boost')   # [C]


@dataclasses.dataclass
class TurnState:  # [C] fields inferred from decompile; exact names [I]
    normal: float = 0.0
    boost:  float = 0.0


@dataclasses.dataclass
class TurnCfg:  # [I] fields inferred; offsets come from GamePack/profile at runtime
    normal_offset: int = 0   # [I]
    boost_offset:  int = 0   # [I]
    additive:      bool = True  # [I]
    covers_states: tuple[str, ...] = STATES  # [I]


@dataclasses.dataclass
class WriteOp:  # [I] generic write operation wrapper used across feature subsystem
    address: int
    value:   float
    write_f32: bool = True  # [I] turn rates written as f32


# Profile-keyed configs; actual offsets delivered by GamePack at runtime [C note]
# Hardcoded offsets not present in runtime.dll for turn rates [C]
_CFG_BY_PROFILE: dict[str, TurnCfg] = {}  # populated at session attach


def read(reader: Any, cfg: TurnCfg) -> TurnState:  # [C] function exists; body [I]
    normal = reader.read_f32(cfg.normal_offset)  # [I]
    boost  = reader.read_f32(cfg.boost_offset)   # [I]
    return TurnState(normal=normal, boost=boost)


def write_targets(session: Any, cfg: TurnCfg, bonuses: Any) -> list[WriteOp]:  # [C]
    # Builds WriteOp list from TurnCfg offsets + bonuses. [C]
    # Clamps to _SANE_LO.._SANE_HI; applies additive bonus. [I] exact clamp logic
    ops: list[WriteOp] = []
    for state in cfg.covers_states:
        offset = cfg.normal_offset if state == 'normal' else cfg.boost_offset
        bonus_val = getattr(bonuses, state, 0.0) if bonuses else 0.0  # [I]
        base = session.memory.read_f32(offset)  # [I]
        if cfg.additive:
            new_val = base * (1.0 + max(_MIN_BONUS, bonus_val))
        else:
            new_val = base + bonus_val
        new_val = max(_SANE_LO, min(_SANE_HI, new_val))
        ops.append(WriteOp(address=offset, value=new_val))
    return ops
