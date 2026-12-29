# Address Resolution System

## Types (all [C] from binary)

```python
class ValueType(Enum):   # read/write type
    FLOAT, DOUBLE        # f32, f64
    DWORD, INT32         # i32
    QWORD, INT64         # i64/u64
    BYTE, WORD           # u8, u16
    POINTER              # ptr64
    STRING, ARRAY, UNKNOWN

@dataclass
class AddressExpr:
    base: str                     # base expression key (e.g. '_GAMEMAIN', '_SHUTTLE')
    offsets: tuple[int, ...]      # pointer chain: follow each offset in sequence
    module: str | None            # if set: module-relative address

    def is_module_relative() → bool   # module is not None

@dataclass
class CheatEntry:
    key: str                      # entry identifier
    value_type: ValueType
    expr: AddressExpr | None

    def has_pointer_chain() → bool   # expr is not None and len(offsets) > 0
```

## Address expression base tags [C from builtin_entries.py]

| Tag | Meaning |
|---|---|
| `_GAMEMAIN` | Relative to `game_main` base |
| `_SHUTTLE` | Relative to `shuttle` base |
| `_GP_POV` | POV-related GamePack offset |
| `_GP_SCENE` | Scene info GamePack offset |
| `_GP_VITAL` | Vitals GamePack offset |
| `_GP_GAME` | Gameinfo GamePack offset |
| `_IFACE` | Interface offset |
| `_POV` | Direct POV offset |
| `_A`, `_B` | Generic base A/B |

## `resolver.resolve_address(session, entry) → int | None`

```python
# 1. Get base from session._bases using entry.expr.module_base
base = session._bases.get(module_base, None)   # e.g. game_main addr

# 2. Apply first offset
addr = base + expr.offset

# 3. If pointer chain: follow pointers
if entry.has_pointer_chain():
    addr = session._reader.read_ptr64(addr) + expr.final_offset

# 4. Return None if addr == 0 (null)
```

## `resolver.read_value(session, entry) → object | None`

Resolves address then dispatches to reader by ValueType:
```python
FLOAT   → reader.read_f32(addr)
DOUBLE  → reader.read_f64(addr)
INT32/DWORD → reader.read_i32(addr)
QWORD   → reader.read_u64(addr)
INT64   → reader.read_i64(addr)
WORD    → reader.read_u16(addr)
BYTE    → reader.read_u8(addr)
POINTER → reader.read_ptr64(addr)
```

## Important: POV does NOT use this resolver

`PovFeature` finds the camera by class name with `camera_finder` and uses the offsets in `camera_math` (see `.claude/pov-write-chain.md`). The resolver/CheatEntry system is for GamePack-driven features (vitals, sceneinfo, skill cooldown addresses, etc.) which all need a real GamePack.

## `q_m.running()` — always returns False

`_AC_SERVICE_NAMES = ()` — anticheat service names not recovered from binary [I].
SCM query loops over an empty list → returns None → `running()` returns False.
So it is not a real check. `camera_finder._AC_SERVICES` has its own list and stops the POV feature if one of them is running.
