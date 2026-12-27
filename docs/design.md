# Prominence — Internal Game Developer Tool

## Overview

Prominence is an internal parameter inspection and live-tuning tool for the AceOnline game engine, used by the development and QA team. It connects to a running game client on the same Windows machine and allows developers to read and adjust live game parameters — camera configuration, physics values, skill timings, navigation, inventory state — without requiring a full client recompile or server restart.

The tool is part of the studio's internal development pipeline. Because iteration speed matters during balance passes and QA, direct parameter injection into a running client is significantly faster than the standard edit → compile → deploy → test cycle.

---

## Goals

- Connect to a live game client and read/write runtime parameters
- Load parameter configurations from local files (swap by client version)
- Qt6/PySide6 desktop UI for QA engineers and game designers
- No dependency on external services at runtime
- Extensible: add new parameter categories in Python without touching native code
- Support SkyClient (OpenGL) and SkyClient DX11 clients (Phase 1)

## Non-Goals

- Production deployment or distribution to end users
- Server-side data modification
- Cloud sync or external service integration
- DreamAce client support (Phase 2+)

---

## Architecture

```
Prominence-standalone/
├── _aob_native.pyd            # native engine extension (Windows x64, Python 3.14)
├── prominence/                # Python application
│   ├── auth_local.py          # local credentials provider (no external service)
│   ├── game_pack_local.py     # local parameter file loader
│   ├── core/
│   │   ├── ct/                # game client type definitions, parameter binding
│   │   ├── memory/            # process attach, parameter reader/writer, resolver
│   │   ├── native_twin.py     # Python interface to native engine extension
│   │   ├── process/           # session lifecycle (connect, disconnect, polling)
│   │   ├── services/          # parameter write service, feature builders
│   │   ├── features/          # parameter modules (camera, physics, skills, nav…)
│   │   ├── gamestate/         # client state readers (activity, gear, map)
│   │   └── polling/           # tick scheduler
│   └── ui/
│       ├── main_window.py
│       ├── session_panel.py
│       ├── features_panel.py
│       └── param_editor/      # parameter file editor
├── prominence_shared/
│   ├── auth/                  # session types, permission codes, field limits
│   └── game_pack.py           # parameter set data model
├── data/
│   └── game_packs/            # parameter files per client version
│       ├── skyclient_5.2.6.46.json
│       └── skyclient_dx11_5.2.6.46.json
└── run.py
```

---

## Key Components

### 1. Local Session Provider (`prominence/auth_local.py`)

Provides a development session with full permissions, bypassing the external auth service. Intended for internal tooling use.

```python
def get_local_session() -> UserSession:
    return UserSession(
        code='dev',
        codes=list(ALL_CODES),  # all parameter categories enabled
        display_name='Internal Dev',
        ...
    )
```

### 2. Parameter File Loader (`prominence/game_pack_local.py`)

Loads parameter configurations from local JSON files. The file format maps game client addresses and offsets for each parameter category.

```python
def load_game_pack(path: Path) -> GamePack:
    return GamePack(**json.loads(path.read_text()))

def available_packs(data_dir: Path) -> dict[str, Path]:
    return {p.stem: p for p in data_dir.glob('*.json')}
```

**Parameter file schema:**

```json
{
  "game": "skyclient",
  "profile": "skyclient",
  "bases": { "game_main": 0, "shuttle": 0 },
  "classes": {},
  "offsets": {
    "gameinfo": { "field": 0 },
    "sceneinfo": { "field": 0 }
  },
  "patterns": { "name": "AA BB CC ?? DD" },
  "app_sites": [],
  "ship_sites": [],
  "inv_sites": [],
  "ms_sites": [],
  "skill_prefix": 0,
  "skill_suffix": 0,
  "skill_target_offsets": [],
  "ship_blocks": [],
  "deltas": {},
  "hud_full_hide_offset": 0,
  "hud_shown_offset": 0,
  "info_interface_from_gamemain": 0,
  "game_main_from_shuttle": 0,
  "screen_state_offset": 0,
  "screen_state_backref_offset": 0,
  "instr_length": 0
}
```

Exact field types are finalized when `parse_game_pack` is instrumented in Phase 1.

### 3. Native Engine Extension Interface (`prominence/core/native_twin.py`)

Python wrapper around `_aob_native.pyd`, which provides low-level process scanning and address resolution against the live client.

```python
import _aob_native

def has(profile_key: str) -> bool:
    # check if native support exists for this client profile
    return _aob_native.supports(profile_key)

def use(profile_key: str) -> object:
    return _aob_native.get(profile_key)

def use_methods(profile_key: str) -> object:
    return _aob_native.methods(profile_key)
```

All parameter modules import `native_twin`, not `_aob_native` directly.

### 4. Parameter Reader (`prominence/core/memory/reader.py`)

Opens a read handle to the game client process and reads live parameter values.

```python
class MemoryReader:
    def __init__(self, pid: int, profile_key: str):
        access = PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
        self._handle = kernel32.OpenProcess(access, False, pid)

    def read_bytes(self, address: int, size: int) -> bytes:
        buf = (ctypes.c_byte * size)()
        read = ctypes.c_size_t(0)
        ntdll.NtReadVirtualMemory(self._handle, address, buf, size, byref(read))
        return bytes(buf[:read.value])

    def read_f32(self, addr): return struct.unpack('<f', self.read_bytes(addr, 4))[0]
    def read_f64(self, addr): return struct.unpack('<d', self.read_bytes(addr, 8))[0]
    def read_i32(self, addr): return struct.unpack('<i', self.read_bytes(addr, 4))[0]
    def read_u64(self, addr): return struct.unpack('<Q', self.read_bytes(addr, 8))[0]
    def read_ptr64(self, addr): return self.read_u64(addr)
```

The native extension receives this reader object and calls `read_bytes`, `read_ptr64`, `read_ascii_z` on it during client scanning.

### 5. Address Resolver (`prominence/core/memory/resolver.py`)

Resolves a parameter entry (from the parameter file) to its current runtime address in the client process, following any pointer indirections.

```
parameter_file.bases["game_main"]  → module load address
  + entry.expr.offset               → intermediate address
  → read_ptr64(intermediate)        → pointer dereference
  + entry.expr.final_offset         → live parameter address
```

### 6. Parameter Write Service (`prominence/core/services/write_service.py`)

Writes parameter values to the client process. Enforces a per-profile permission policy (defined in `q_b.py`) so that only allowed parameter categories can be written for a given client configuration.

```
Parameter module
  → Win32WriteService.write_f32(address, value)
    → q_b.is_allowed(client_key, purpose)      # permission check
    → q_a.open_process_write(pid)              # OpenProcess for writing
    → WriteProcessMemory(handle, address, ...) # inject value
    → q_a.close_write_handle(handle)
```

### 7. Session Lifecycle

```
run.py
  → MainWindow opens
  → Developer selects client profile + parameter file, clicks Connect
  → SessionManager.attach(pid, profile, game_pack)
    → MemoryReader(pid)
    → _aob_native.attach(pid, profile_key, reader, session)
         # scans for base addresses via byte patterns
    → stores resolved addresses in session
    → Poller starts (fast 50ms + slow 500ms ticks)
  → Parameter modules activate
  → Developer clicks Disconnect → clean shutdown
```

### 8. Parameter Modules

Each parameter category is a Python module in `core/features/`. All writes use `Win32WriteService`:

| Category | Parameter | Write type | Permission key |
|---|---|---|---|
| Camera | Field of view / projection | write_f32 | `agear_pov` / `agear_projection` |
| Physics — ship | Engine speed | write_f64 | `engine_speed` |
| Physics — ship | Turn rate | write_f32 | `engine_turn_rate` |
| Combat | Skill cooldown timings | write_f64 | `skill_cooldown` |
| Combat | Pet attack interval | write_f64 | `pet_reattack` |
| Combat | Missile turn rate | write_f32 | `missile_turn_rate` |
| Combat | Weapon parameters (shots, reload, blast radius…) | i32 / f32 / f64 | `weapon_shots` / `missile_blast` |
| Navigation | Player teleport destination | write_f32 × 3 | `teleport` |

### 9. UI Layout

```
┌───────────────────────────────────────────────────┐
│ Prominence  [Internal Dev Tool]             [—][×] │
├───────────────────────────────────────────────────┤
│ Client [SkyClient ▼]  Params [5.2.6.46 ▼] [Connect]│
│                               ● Connected (pid 1234)│
├───────────────────────────────────────────────────┤
│ ┌─ Camera ────────────┐  ┌─ Navigation ──────────┐ │
│ │ [■] FOV  65.0°      │  │ ○ AniMap-1            │ │
│ │       [──────●────] │  │ ○ BCU-Zone            │ │
│ └──────────────────────┘  │ ○ Neutral-Hub         │ │
│ ┌─ Physics ───────────┐  │                       │ │
│ │ [■] Speed   800     │  │        [Teleport]     │ │
│ │ [■] Turn    3.0°/s  │  └───────────────────────┘ │
│ └──────────────────────┘                            │
│ ┌─ Skill Timings ─────┐  ┌─ Weapon Params ───────┐ │
│ │ [■] Cooldowns       │  │ [■] Shots  [■] Blast  │ │
│ │ [■] Pet interval 85%│  │ [■] Reload [■] Turn   │ │
│ └──────────────────────┘  └───────────────────────┘ │
└───────────────────────────────────────────────────┘
```

Menu: `File | Edit → Parameter Editor | Help`

**Parameter Editor** (Edit menu): load, edit, and save parameter JSON files. Table view per category with live "Read" button to verify an address resolves correctly against the connected client.

---

## Implementation Phases

### Phase 1 — Process connection + parameter reading (1 week)

Goal: connect to the game client, read a known parameter value, verify it matches what's visible in-game.

1. Implement `memory/reader.py` — `NtReadVirtualMemory` read path
2. Implement `memory/resolver.py` — pointer chain resolution against live process
3. Write `auth_local.py` + patch `RefreshWorker` to return dev session
4. Write `game_pack_local.py` + finalize JSON schema (instrument `parse_game_pack`)
5. Write `native_twin.py`
6. Write `run.py` entry point with `sys.path` wiring for `_aob_native.pyd`
7. **Gate:** `python run.py` → connect → read a parameter value → matches in-game

### Phase 2 — Parameter writing + first modules (1 week)

Goal: adjust a live parameter from the tool, observe the change in the running client.

1. Verify `q_a.py` write path end-to-end
2. Implement session connect sequence (call `_aob_native.attach`)
3. Enable Camera FOV module (single write_f32 — simplest path)
4. Enable Engine Speed / Turn Rate modules
5. **Gate:** move FOV slider → camera angle changes in running client

### Phase 3 — Full UI (2 weeks)

Goal: complete QA workflow from UI with no terminal interaction.

1. Main window + session panel (profile / param file selector, connect/disconnect)
2. Parameter panels (all categories, toggles, value inputs, sliders)
3. Navigation panel (location list + teleport)
4. Parameter Editor (load / edit table / save / test-read)
5. **Gate:** full session from opening tool to adjusting a parameter, no terminal

### Phase 4 — New parameters + client version porting (ongoing)

- Port to a new client version: create a new parameter JSON, fill addresses, test
- Add a new parameter category: new Python module in `core/features/`, hook into session

---

## Environment

- Python 3.14 (Windows x64, python.org)
- PySide6 via `pip install PySide6`
- `_aob_native.pyd` in working directory (provided separately)
- Windows x64 only
- DreamAce client support: Phase 2+
