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

Gate: attach → read known value → verify correct. **Passed live 2026-12-28** with v0.3.1: attached and read the camera.

## Phase 2 — Write path + first features ✓ code complete

| Task | File | Status |
|---|---|---|
| SessionManager attach/detach | `core/process/session_manager.py` | ✓ |
| Write service + builders | `core/services/` | ✓ |
| Camera search by class name | `core/memory/camera_finder.py` | ✓ |
| FOV + Distance | `core/features/auto_farm/pov_feature.py`, `core/memory/camera_math.py` | ✓ |
| Engine speed/turn rate | `ui/features_panel.py` (write-on-change) | ✓ stub |
| Missile turn rate engine | `core/features/missile_turn_rate/engine.py` | ✓ |

Gate: change POV in-game → see effect. The method works live in `tools/zoom.py --fov` (2026-12-28). **The app's own code is tested against a fake game only.** v0.3.1 and older write to +80, which is wrong: do not use their POV.

## Phase 3 — Full Qt UI ✓ code complete

| Task | File | Status |
|---|---|---|
| Main window | `ui/main_window.py` | ✓ |
| Session panel (connects by itself) | `ui/session_panel.py` | ✓ |
| Camera panel | `ui/camera_panel.py` | ✓ |
| Diagnostics | `ui/debug_window.py`, `ui/log_buffer.py` | ✓ |
| Features panel | `ui/features_panel.py` | ✓ |
| GamePack editor | `ui/game_pack_editor/editor.py` | ✓ |

Gate: full workflow from UI without touching terminal. Covered by `tests/test_ui.py` with a fake game; **not tested live**.

## Phase 4 — New features + porting

**Deferred.** Focus: SkyClient DX11 only.

## Blockers

1. **Live test** of the app's FOV and Distance on Windows. Checklist in `windows-testing-guide.md`.

2. **Real GamePack**, for everything except FOV and Distance. The mock has no offsets, so those features do nothing.
   Many of their bodies are also `[I]` reconstructions and would need work even with real offsets.

## Not released

Everything after v0.3.1 (camera search, FOV at +224/+244, Distance, pack bases, detach restore, new window and
Diagnostics) is in the source only until a new tag is built. `_VERSION` in `ui/main_window.py` is `0.4.0-dev`.

## Notes

- `_aob_native.pyd` is committed (`bf15c05`, 16MB). `build.yml` has no explicit flag for it, so whether the exe
  contains it is unchecked. Without it attach logs a warning and continues; FOV and Distance do not need it.
