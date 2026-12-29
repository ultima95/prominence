# Prominence Standalone

Reconstructed standalone version of Prominence v3.5.12 (AceOnline cheat tool). Original source was lost; recovered from Nuitka-compiled binary. Runs without subscription server. Windows x64 only.

## Run

```
pip install PySide6
python run.py
```

Requires: CPython 3.14, Windows x64, SkyClient.exe running. See `.claude/windows-testing-guide.md` for full setup.

Tests (macOS or Windows, no game needed): `python3 -m unittest discover -s tests`. `test_ui.py` is skipped without PySide6.

## Confidence notation

Code files use `[C]` = confirmed from binary decompile, `[I]` = inferred/stub. Never change `[C]` values without RE evidence.

## Build

```powershell
# Source (dev)
pip install PySide6 && python run.py

# Compiled exe (CI)
git tag v0.1.0 && git push origin main --tags
# → GitHub Actions builds prominence-standalone.exe via Nuitka
```

GamePack JSON goes **next to the exe** in `game_packs\` (compiled) or `data\game_packs\` (source). Filename doesn't matter — any `.json` appears under Setup, Game pack. FOV and Distance need no pack. See `.claude/windows-testing-guide.md`.

## Critical constraints

- `prominence/core/memory/_aob_native.pyd` — Rust/PyO3 16MB binary, committed to repo. **Never modify.** Calls `ObfuscatedPattern.materialize()` from Python-side GamePack to get AOB bytes, then scans game memory. In the original this finds `game_main` and `shuttle`; here `attach()` never receives those addresses, so bases come from the pack.
- `prominence/core/memory/q_a.py` and `reader.py` — `ctypes.WinDLL('kernel32'/'ntdll')` at module top. Windows only; importing on macOS crashes.
- `data/game_packs/*.json` — gitignored. Real files contain game offsets; never commit. Place next to exe instead. Exception: the mock `skyclient_dx11_5.2.6.46.json` is tracked, so check it for real values before committing.
- All `[C]` numeric constants (camera offsets, XOR key, write purposes, SIGNER_SHA256) are from binary decompile — do not change without RE evidence.
- `driver_reader.py` / `driver_service.py` — out of scope. SkyClient DX11 (`anticheat=False`) does not need the driver. `q_m.running()` always returns False (`_AC_SERVICE_NAMES = ()`).
- No anti-cheat bypassing (owner's decision). `camera_finder` and `tools/probe.py` check for known anti-cheat services themselves and stop if one is running. Do not remove that check or add a way around it.

## Architecture

```
run.py                          Entry point → MainWindow.run()
prominence/
  auth_local.py                 Hardcoded session, all entitlements, no server
  game_pack_local.py            Load GamePack from local JSON (bypass Ed25519)
  _k.py                         32-byte XOR key [C] — decodes q_b purpose strings
  _build_mode.py                SIGNER_SHA256 [C], MODE='release'
  core/
    process/session_manager.py  SessionManager.attach/detach; Session dataclass
    process/find_process.py     find_pids(name) through the Windows API; no tasklist console flash
    memory/
      reader.py                 MemoryReader: NtReadVirtualMemory (Windows only)
      resolver.py               resolve_address(session, entry) → int | None
      camera_finder.py          Finds the live CCamera by class name (RTTI), no game_main
      camera_math.py            Camera offsets, FOV + distance formulas, camera validity check
      camera_reader.py          _CamCfg per-profile camera offsets [C] (backup path only)
      q_a.py                    Win32WriteProcessMemory primitives [C]
      q_b.py                    Write policy gate: is_allowed(client, purpose) [C]
      q_m.py                    Anticheat watcher — always False, service names [I]
      driver_reader.py          DriverReader stub — IOCTL codes not recovered [I]
      _aob_native.pyd           Rust AOB scanner [DO NOT MODIFY]
      native_twin.py            Python wrapper: has/use/use_methods → _aob_native
    ct/
      types.py                  ValueType, CheatEntry, AddressExpr [C]
      profiles/                 p_b=skyclient, p_c=skyclient_dx11, p_d=dreamace
      builtin_entries.py        CheatEntry factory + address tag constants [C]
    services/
      builders.py               build_X_write_service(session) factories
      write_service.py          Win32WriteService (open handle → write → close)
    features/
      auto_farm/
        pov_feature.py          PovFeature — MAIN FEATURE: FOV + distance
        pov_projection.py       SavedProjection: collapse/restore [C], not used by POV
        pov_write.py            Low-level resolve+write helper
      missile_turn_rate/engine.py   MissileTurnRateEngine (tick-based, 100ms)
      skill_cooldown/engine.py      SkillCooldownEngine (tick-based)
      pet_reattack/engine.py        PetReattackEngine (tick-based)
      teleport/t_a..t_g             Teleport logic — t_c bodies stub [I]
  ui/
    main_window.py              Window, Setup/Help menus, wires the panels, restores the view on close
    session_panel.py            Connects by itself (2 s poll), pack + profile choice, status text
    camera_panel.py             FOV + Distance rows, owns PovFeature, 100 ms tick
    features_panel.py           Everything else, folded away; disabled without real pack offsets
    debug_window.py             Diagnostics (F12): step checks, log, Copy report, Advanced
    log_buffer.py               Recent log lines from start-up on; safe to log from any thread
    widgets.py                  SliderRow, Fold, colours, stylesheet
    game_pack_editor/editor.py  GamePack JSON editor dialog (Browse/Load/Save)
data/
  game_packs/
    skyclient_dx11_5.2.6.46.json   MOCK, no offsets. FOV/Distance work with it
tests/                          unittest, fake game process
tools/                          Standalone scripts, not in the exe
  zoom.py + probe.py            Camera FOV, distance, pitch from a terminal
  pov.bat / pov.ps1             Shortcut for zoom.py --fov
  find_game_main.py / .ps1      Lists global object slots in the exe
```

## POV feature (needs no GamePack and no game_main)

```
camera_finder.find(pid)              ← background thread, class name CCamera (RTTI) gives the vtable
  1. the exe's own global pointers   fast, enough by itself
  2. all of the game's memory        only if 1 gives no clear answer and a box is ticked
  found: address + vtables
  failed: backup = read_ptr64(session._bases['game_main'] + cam_slot_from_gm (-240) [C])
  anti-cheat service running: stop, no backup
camera + 80   = view matrix (do NOT write) [C]
       + 208  = FOV in radians, + 212 = aspect, + 216 near, + 220 far — read-only
       + 224  = projection _11, + 244 = _22 — FOV writes both [C]
       + 264  = _33, + 280 = _43, + 284 = _44 — Distance writes all three

FOV:      y = 1 / tan(radians(fov_deg) / 2), x = y / aspect. Restore: recompute from +208/+212.
Distance: camera_math.slide(near, far, distance). Restore: distance 60.
```

COLLAPSED_PROJ_Y is 1/tan(90°), i.e. a 180° FOV: the original Prominence's Zoom mode. Not used here.

`session._bases` comes only from the pack's `bases` (non-zero values); the native scan returns none.

Write purpose: `agear_projection` (not `agear_pov`) for `skyclient_dx11`. See `.claude/pov-write-chain.md`.

Before every write the camera is re-checked: `read_lens` (sane FOV, aspect, matrix shape) and its
first 8 bytes against the vtables found by the search. A recreated camera is searched for again.
`tools/zoom.py` + `tools/probe.py` do the same without the app.

## Write policy (q_b) — key facts

`skyclient_dx11` allows: `agear_projection`, `weapon_shots`, `missile_blast`, `missile_turn_rate`, `engine_speed`, `engine_turn_rate`, `skill_cooldown`, `pet_reattack`. NOT `agear_pov`, NOT `teleport`. See `.claude/write-pipeline.md`.

## GamePack status

Mock file `data/game_packs/skyclient_dx11_5.2.6.46.json` has zero offsets, so everything except POV has no addresses. Real addresses need a real GamePack from original Prominence, placed as `game_packs\<name>.json` next to the exe. See `.claude/windows-testing-guide.md` and `.claude/gamepack-schema.md`.

## Phase status

- Phase 1 (memory pipeline): ✓ code complete
- Phase 2 (write path + first features): ✓ code complete
- Phase 3 (Qt UI): ✓ code complete
- Phase 4 (new features/porting): deferred
- Live (2026-12-28): attach and memory reads worked (v0.3.1), `tools/zoom.py --fov` worked
- Not yet tested live: the app's current FOV/Distance code, `zoom.py --pitch`
- Everything except FOV/Distance is blocked on a real GamePack; much of it is also stubs

## Knowledge files (`.claude/`)

| File | Covers |
|---|---|
| `pov-write-chain.md` | Camera search, offsets, FOV and distance formulas, code path |
| `gamepack-schema.md` | JSON schema ([C] vs [I]), hardcoded offsets, loader |
| `phase-status.md` | Per-phase done/missing, blockers |
| `write-pipeline.md` | UI→q_a flow, allowed purposes per profile, builder list |
| `session-attach-flow.md` | Attach sequence, Session fields, MemoryReader API |
| `feature-engines.md` | Tick engines, teleport status table |
| `profiles-and-auth.md` | Profile table, auth bypass, write codes, native_twin |
| `address-resolver.md` | CheatEntry/AddressExpr/resolver, q_m always-False note |
| `security-model.md` | XOR key, SIGNER_SHA256, auth bypass, log encryption |
| `windows-testing-guide.md` | Setup, test checklist, troubleshooting, GamePack capture |
| `re-annotation-conventions.md` | `[C]`/`[I]` format, header format, finding RE sources |
| `adding-features.md` | Step-by-step: engine → builder → q_b → UI wiring |

## Conventions

**Commits:** `type(scope): description` — types: `feat`, `fix`, `docs`, `ci`, `merge`

**RE annotation:** every file from binary decompile needs `# module:`, `# RE source:`, `# Confidence:` header. Mark every symbol `[C]` or `[I]` inline. Never silently change a `[C]` value. See `.claude/re-annotation-conventions.md`.

**Code style:**
- `_log = logging.getLogger(__name__)` per module
- Type hints on all public methods
- `except Exception as exc:` — never bare `except:`
- No comments unless WHY is non-obvious

**UI:** say in the window what is happening and what to do; never fail silently. Show nothing as usable that does not work. Log from any thread, but touch widgets only on the UI thread.

**New feature:** engine → builder → q_b purpose (if new) → features_panel wiring. See `.claude/adding-features.md`.

**Target:** SkyClient DX11 (`profile_key='skyclient_dx11'`, `SkyClient.exe`). DreamAce out of scope. Phase 4 deferred.
