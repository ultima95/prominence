# Write Pipeline

## Flow: UI → memory write

```
FeaturesPanel toggle/slider
  → build_X_write_service(session)         builders.py
      → q_b.is_allowed(profile_key, purpose)  write policy gate
      → Win32WriteService(client_key, pid_provider, purpose)
  → ws.write_f32/f64/i32(address, value)   write_service.py
      → q_a.open_process_write(client_key, pid, purpose)
          → q_b.is_allowed() again          second gate
          → OpenProcess(PROCESS_VM_WRITE | PROCESS_VM_OPERATION, pid)
      → q_a.write_f32/f64/i32(handle, address, value)
          → WriteProcessMemory(handle, address, &value, size)
      → q_a.close_write_handle(handle)      CloseHandle
```

Handle is opened and closed on every write (not cached). This is the original behavior.

`Win32WriteService` logs failed writes and does not raise, so a normal return does not prove the value was written. `PovFeature._written` reads it back.

**Unset addresses:** `features_panel._resolve_offset` returns None when the offset or `game_main` is 0. Keep that guard: `game_main + 0` is a live pointer in the exe, and writing there would likely crash the game.

## Write purposes — allowed per profile [C from q_b.py]

| Purpose constant | skyclient | skyclient_dx11 | dreamace |
|---|---|---|---|
| `agear_pov` | ✓ | — | — |
| `agear_projection` | — | ✓ | ✓ |
| `weapon_shots` | ✓ | ✓ | ✓ |
| `missile_blast` | ✓ | ✓ | — |
| `missile_turn_rate` | ✓ | ✓ | — |
| `engine_speed` | ✓ | ✓ | — |
| `engine_turn_rate` | ✓ | ✓ | ✓ |
| `skill_cooldown` | ✓ | ✓ | ✓ |
| `pet_reattack` | ✓ | ✓ | — |
| `teleport` | ✓ | — | — |

**Key:** `skyclient_dx11` uses `agear_projection` (not `agear_pov`). `CameraPanel._write_service` picks the right builder per profile; use it for anything that writes the camera.

## Write policy gates (q_b)

- `listed_purposes(client)` — base allowed set minus frozen/held
- `set_frozen_purposes(client, purposes)` — freeze a set at runtime (anticheat trigger)
- `set_base_holds(client, holds)` — hold a set (e.g. during gear change)
- `is_allowed(client, purpose)` — boolean; returns False if frozen/held

## Builder functions (builders.py)

```python
build_pov_write_service(session)              # purpose: agear_pov
build_camera_projection_write_service(session) # purpose: agear_projection  ← use for DX11
build_engine_speed_write_service(session)      # purpose: engine_speed
build_engine_turn_rate_write_service(session)  # purpose: engine_turn_rate
build_weapon_shots_write_service(session)      # purpose: weapon_shots
build_missile_blast_write_service(session)     # purpose: missile_blast
build_missile_turn_rate_write_service(session) # purpose: missile_turn_rate
build_skill_cooldown_write_service(session)    # purpose: skill_cooldown
build_pet_reattack_write_service(session)      # purpose: pet_reattack
build_fast_travel_write_service(session)       # purpose: teleport
```

All return `None` if session is None, profile_key missing, or purpose not allowed.
