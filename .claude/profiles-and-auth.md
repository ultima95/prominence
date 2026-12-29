# Profiles and Auth

## Game profiles [C from binary]

| Profile key | File | Process | Renderer | AC | Driver |
|---|---|---|---|---|---|
| `skyclient` | `p_b.py` | `SkyClient.exe` | default (DX9) | False | False |
| `skyclient_dx11` | `p_c.py` | `SkyClient.exe` | `dx11` | False | False |
| `dreamace` | `p_d.py` | see p_d.py | DX9 | True | True |

`p_c = dataclasses.replace(p_b, key='skyclient_dx11', renderer='dx11', expected_client_version='5.2.6.46')`

`skyclient` and `skyclient_dx11` share the process name but not the camera offset (-136 / -240). The pack's `"profile"` picks the right one at attach; without a pack it is `skyclient_dx11` unless changed under Setup, Profile.

**Focus target: `skyclient_dx11`.** DreamAce driver path (`driver_reader.py`) is out of scope.

## GameProfile fields

```python
@dataclass
class GameProfile:
    key: str                            # 'skyclient_dx11'
    process_name: str                   # 'SkyClient.exe'
    anticheat: bool = False             # AC detection enabled
    blocks_python: bool = False         # DreamAce blocks Python injection
    expected_client_version: Optional[str] = None  # '5.2.6.46'
    renderer: Optional[str] = None      # 'dx11'
    reads_via_driver: bool = False      # driver read mode
```

## Auth bypass (`auth_local.py`)

Replaces server-issued `UserSession` with a hardcoded local one. All entitlements granted.

```python
get_local_session() → UserSession(
    code='dev',
    codes=list(ALL_CODES),    # all 15 write leaf codes from codes.py
    display_name='Internal Dev',
    ...
)
```

`RefreshWorker` is patched to return this session and never retry the server.
`Entitlements.held()` returns all items (no server check).

## Write leaf codes (auth/codes.py) [C]

The 15 codes confirmed from binary strings (also fixed in M13):
`agear_pov`, `agear_projection`, `missile_blast`, `missile_turn_rate`, `pet_reattack`,
`engine_speed`, `skill_cooldown`, `engine_turn_rate`, `weapon_shots`, `teleport`,
and 5 additional codes added in post-review fix M13.

## native_twin and _aob_native

`native_twin.py` wraps `_aob_native.pyd` (Rust/PyO3 15MB):
- `has(profile_key)` → `_aob_native.supports(profile_key)` — True for skyclient/dx11
- `use(profile_key)` → returns the `_aob_native` module directly
- `_aob_native.session_anticheat_allows_attach(pid, profile_key, host)` — anticheat gate

`_aob_native` only imports successfully on Windows (PE binary, kernel32 linkage).
On macOS: `ImportError` at `MemoryReader.__init__` time (guarded by `sys.platform != 'win32'` in reader.py).
