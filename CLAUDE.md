# Prominence Standalone

Reconstructed standalone version of Prominence v3.5.12 (AceOnline cheat tool). Original source was lost; recovered from Nuitka-compiled binary. Runs without subscription server. Windows x64 only.

## Run

```
pip install PySide6
python run.py
```

Requires: CPython 3.14, Windows x64, SkyClient.exe running.

## Confidence notation

Code files use `[C]` = confirmed from binary decompile, `[I]` = inferred/stub. Never change `[C]` values without RE evidence.

## Critical constraints

- `prominence/core/memory/_aob_native.pyd` — Rust/PyO3 binary, **never modify, never import directly at module level on macOS** (Win32 only). The Python layer calls it via `native_twin.py`.
- `prominence/core/memory/q_a.py` — `ctypes.WinDLL('kernel32')` at module top — Windows only, do not import on macOS.
- `data/game_packs/*.json` — gitignored except the mock. Real files contain game offsets; never commit.
- All [C] numeric constants in `camera_reader.py`, `pov_projection.py` etc. are from binary decompile — do not change.

## Architecture

```
run.py                          Entry point → MainWindow.run()
prominence/
  auth_local.py                 Hardcoded session, all entitlements, no server
  game_pack_local.py            Load GamePack from local JSON (bypass Ed25519)
  core/
    process/session_manager.py  SessionManager: attach/detach to game process
    memory/
      reader.py                 MemoryReader: NtReadVirtualMemory
      resolver.py               resolve_address(session, entry) → int | None
      camera_reader.py          _CamCfg per-profile camera offsets [C]
      q_a.py                    Win32WriteProcessMemory primitives [C]
      q_b.py                    Write policy gate (is_allowed) [C]
      _aob_native.pyd           Rust AOB scanner — finds game_main base [DO NOT MODIFY]
    ct/profiles/                p_b=skyclient, p_c=skyclient_dx11, p_d=dreamace
    services/
      builders.py               build_X_write_service(session) factories
      write_service.py          Win32WriteService protocol
    features/
      auto_farm/
        pov_feature.py          PovFeature: collapse/restore projection + set_fov [MAIN FEATURE]
        pov_projection.py       SavedProjection: read/collapse/restore camera proj [C offsets]
        pov_write.py            Low-level write helper
      missile_turn_rate/engine.py   MissileTurnRateEngine (tick-based)
      skill_cooldown/engine.py      SkillCooldownEngine (tick-based)
      pet_reattack/engine.py        PetReattackEngine (tick-based)
      teleport/                     t_a..t_g teleport logic [partial stubs]
  ui/
    main_window.py              QMainWindow, menu bar, wires session↔features
    session_panel.py            Profile + pack selector, Attach/Detach button
    features_panel.py           Feature toggles + 100ms tick loop
    game_pack_editor/editor.py  GamePack JSON editor dialog
data/
  game_packs/
    skyclient_dx11_5.2.6.46.json   MOCK (all zeros) — replace with real capture
```

## POV feature (priority)

The main feature. Uses hardcoded [C] camera offsets — no GamePack offsets needed for the write chain itself. Only needs `game_main` base address (found by AOB scan via `_aob_native` using GamePack patterns).

Write chain for `skyclient_dx11`:
```
session._bases['game_main']          ← AOB scan result (needs real GamePack)
  + cam_slot_from_gm (-240)
  → read_ptr64 → cam_slot
      + proj_x (224) → write f32 (save/restore)
      + proj_y (244) → write f32 → COLLAPSED_PROJ_Y = -4.371139e-08 (zoom)
      + view   (80)  → write f32 (FOV degrees, from UI slider)
```

See `.claude/pov-write-chain.md` for full detail.

## GamePack status

`data/game_packs/skyclient_dx11_5.2.6.46.json` has zero offsets. To get real values: intercept HTTPS from original Prominence v3.5.12 to `daat-admin-web.vercel.app/api/v1/game-pack`. Response body is the GamePack JSON (strip `signature` field before saving). See `.claude/gamepack-schema.md`.

## Phase status

- Phase 1 (memory pipeline): ✓ code complete
- Phase 2 (write path + first features): ✓ code complete
- Phase 3 (Qt UI): ✓ code complete
- Gates: not tested — need Windows + game running + real GamePack

## Working conventions

- Target: SkyClient DX11 (`profile_key='skyclient_dx11'`, `SkyClient.exe`)
- DreamAce driver path (`driver_reader.py`) is out of scope
- Phase 4 (new features/porting) deferred
- Commit format: `type(scope): description` (feat/fix/merge)
