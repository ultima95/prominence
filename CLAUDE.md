# Prominence Standalone

Reconstructed standalone version of Prominence v3.5.12 (AceOnline cheat tool). Original source was lost; recovered from Nuitka-compiled binary. Runs without subscription server. Windows x64 only.

## Run

```
pip install PySide6
python run.py
```

Requires: CPython 3.14, Windows x64, SkyClient.exe running. See `.claude/windows-testing-guide.md` for full setup + GamePack capture steps.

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

GamePack JSON goes **next to the exe** in `game_packs\` (compiled) or `data\game_packs\` (source). Filename doesn't matter — any `.json` appears in the dropdown. See `.claude/windows-testing-guide.md`.

## Critical constraints

- `prominence/core/memory/_aob_native.pyd` — Rust/PyO3 16MB binary, committed to repo. **Never modify.** Calls `ObfuscatedPattern.materialize()` from Python-side GamePack to get AOB bytes, then scans game memory. Finds `game_main` and `shuttle` base addresses.
- `prominence/core/memory/q_a.py` and `reader.py` — `ctypes.WinDLL('kernel32'/'ntdll')` at module top. Windows only; importing on macOS crashes.
- `data/game_packs/*.json` — gitignored. Real files contain game offsets; never commit. Place next to exe instead.
- All `[C]` numeric constants (camera offsets, XOR key, write purposes, SIGNER_SHA256) are from binary decompile — do not change without RE evidence.
- `driver_reader.py` / `driver_service.py` — out of scope. SkyClient DX11 (`anticheat=False`) does not need the driver. `q_m.running()` always returns False (`_AC_SERVICE_NAMES = ()`).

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
    memory/
      reader.py                 MemoryReader: NtReadVirtualMemory (Windows only)
      resolver.py               resolve_address(session, entry) → int | None
      camera_reader.py          _CamCfg per-profile camera offsets [C]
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
        pov_feature.py          PovFeature — MAIN FEATURE (no GamePack needed)
        pov_projection.py       SavedProjection: collapse/restore camera proj [C]
        pov_write.py            Low-level resolve+write helper
      missile_turn_rate/engine.py   MissileTurnRateEngine (tick-based, 100ms)
      skill_cooldown/engine.py      SkillCooldownEngine (tick-based)
      pet_reattack/engine.py        PetReattackEngine (tick-based)
      teleport/t_a..t_g             Teleport logic — t_c bodies stub [I]
  ui/
    main_window.py              QMainWindow, menu bar, wires session↔features
    session_panel.py            Profile + pack selector, Attach/Detach, signals
    features_panel.py           Feature toggles + 100ms QTimer tick loop
    game_pack_editor/editor.py  GamePack JSON editor dialog (Browse/Load/Save)
data/
  game_packs/
    skyclient_dx11_5.2.6.46.json   MOCK (all zeros) — replace after network capture
```

## POV feature (priority, no GamePack needed for offsets)

Write chain for `skyclient_dx11` (all offsets [C]):
```
session._bases['game_main']       ← AOB scan result (needs real GamePack patterns)
  + cam_slot_from_gm (-240)
  → read_ptr64 → cam_slot
      + proj_x (224) → save + restore on disable
      + proj_y (244) → write COLLAPSED_PROJ_Y = -4.371139e-08  (zoom effect)
      + view   (80)  → write f32 degrees (FOV slider)
```

Write purpose: `agear_projection` (not `agear_pov`) for `skyclient_dx11`. See `.claude/pov-write-chain.md`.

## Write policy (q_b) — key facts

`skyclient_dx11` allows: `agear_projection`, `weapon_shots`, `missile_blast`, `missile_turn_rate`, `engine_speed`, `engine_turn_rate`, `skill_cooldown`, `pet_reattack`. NOT `agear_pov`, NOT `teleport`. See `.claude/write-pipeline.md`.

## GamePack status

Mock file `data/game_packs/skyclient_dx11_5.2.6.46.json` has zero offsets → `game_main` = 0 → POV write silently fails. Fix: network-capture real GamePack from original Prominence, place as `game_packs\<name>.json` next to the exe. See `.claude/windows-testing-guide.md` and `.claude/gamepack-schema.md`.

## Phase status

- Phase 1 (memory pipeline): ✓ code complete
- Phase 2 (write path + first features): ✓ code complete
- Phase 3 (Qt UI): ✓ code complete
- Phase 4 (new features/porting): deferred
- Gates: not tested — blocked on real GamePack + Windows test

## Knowledge files (`.claude/`)

| File | Covers |
|---|---|
| `pov-write-chain.md` | Camera pointer chain, collapse/restore, code path |
| `gamepack-schema.md` | JSON schema ([C] vs [I]), hardcoded offsets, loader |
| `phase-status.md` | Per-phase done/missing, blockers |
| `write-pipeline.md` | UI→q_a flow, allowed purposes per profile, builder list |
| `session-attach-flow.md` | Attach sequence, Session fields, MemoryReader API |
| `feature-engines.md` | Tick engines, teleport status table |
| `profiles-and-auth.md` | Profile table, auth bypass, write codes, native_twin |
| `address-resolver.md` | CheatEntry/AddressExpr/resolver, q_m always-False note |
| `security-model.md` | XOR key, SIGNER_SHA256, auth bypass, log encryption |
| `windows-testing-guide.md` | Setup, GamePack capture, test checklist, troubleshooting |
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

**New feature:** engine → builder → q_b purpose (if new) → features_panel wiring. See `.claude/adding-features.md`.

**Target:** SkyClient DX11 (`profile_key='skyclient_dx11'`, `SkyClient.exe`). DreamAce out of scope. Phase 4 deferred.
