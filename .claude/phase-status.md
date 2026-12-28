# Phase Status

## Phase 1 — Memory pipeline ✓ code complete

| Task | File | Status |
|---|---|---|
| MemoryReader (NtReadVirtualMemory) | `core/memory/reader.py` | ✓ |
| Address resolver | `core/memory/resolver.py` | ✓ |
| Auth bypass | `auth_local.py` | ✓ |
| GamePack local loader | `game_pack_local.py` | ✓ |
| native_twin wrapper | `core/native_twin.py` | ✓ |
| run.py entry | `run.py` | ✓ Qt launch |

Gate: attach → read known value → verify correct. **Not tested** (needs Windows + game).

## Phase 2 — Write path + first features ✓ code complete

| Task | File | Status |
|---|---|---|
| SessionManager attach/detach | `core/process/session_manager.py` | ✓ |
| Write service + builders | `core/services/` | ✓ |
| POV write (projection collapse) | `core/features/auto_farm/pov_feature.py` | ✓ |
| Engine speed/turn rate | `ui/features_panel.py` (write-on-change) | ✓ stub |
| Missile turn rate engine | `core/features/missile_turn_rate/engine.py` | ✓ |

Gate: change POV in-game → see effect. **Not tested**.

## Phase 3 — Full Qt UI ✓ code complete

| Task | File | Status |
|---|---|---|
| Main window | `ui/main_window.py` | ✓ |
| Session panel | `ui/session_panel.py` | ✓ |
| Features panel | `ui/features_panel.py` | ✓ |
| GamePack editor | `ui/game_pack_editor/editor.py` | ✓ |

Gate: full workflow from UI without touching terminal. **Not tested** (needs Windows + PySide6 + game).

## Phase 4 — New features + porting

**Deferred.** Focus: SkyClient DX11 only.

## Blockers

1. **Real GamePack** — `data/game_packs/skyclient_dx11_5.2.6.46.json` has zero offsets.
   Fix: network capture of original Prominence → `daat-admin-web.vercel.app/api/v1/game-pack`

2. **Windows test** — all code is Windows-only (ctypes Win32). Can't verify on macOS.

3. **game_main base** — requires `_aob_native.pyd` AOB scan which needs real GamePack patterns.
   POV feature is fully implemented but chain starts at game_main.
