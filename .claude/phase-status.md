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

1. **Real GamePack** — mock JSON has zero offsets → `game_main` = 0 → POV write fails silently.
   Fix: capture `GET /api/v1/game-pack` from original Prominence via Fiddler/mitmproxy.
   Place result as `game_packs/<name>.json` **next to the exe** (or `data/game_packs/` in source mode).
   Remove `"signature"` field. See `windows-testing-guide.md`.

2. **Windows test** — all code is Windows-only (ctypes Win32). Can't verify on macOS.

## No longer blocked

- **`_aob_native.pyd`** — committed to repo (`bf15c05`, 16MB). CI build includes it via `--include-data-files`.
