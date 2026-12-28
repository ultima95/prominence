# Feature Engines

## Tick-based engine pattern

Three engines run on a 100ms QTimer in `features_panel._tick()`:

```python
# FeaturesPanel.__init__
self._missile_engine  = MissileTurnRateEngine()
self._skill_cd_engine = SkillCooldownEngine()
self._pet_engine      = PetReattackEngine()

# FeaturesPanel._tick (every 100ms while session active)
self._missile_engine.tick(session)
self._skill_cd_engine.tick(session)
self._pet_engine.tick(session)
```

Enable/disable pattern:
```python
# enable
ws = build_X_write_service(session)
engine.set_write_service(ws)

# disable
engine.stop()                      # MissileTurnRateEngine, PetReattackEngine
engine.set_write_service(None)     # SkillCooldownEngine (no stop())
```

## MissileTurnRateEngine (`missile_turn_rate/engine.py`)

Steers active missile projectiles each tick.

```python
engine.set_write_service(ws)      # activate
engine.stop()                     # deactivate + reset state
engine.wants_fast_tick() → bool   # True if active + ws set
engine.steered → float            # degrees steered this session
engine.last_total_deg → float     # last total angle written

# tick internals (bodies [I]):
engine._get_projectiles(session)  → list   # read active projectiles
engine._get_turn_rate_site(proj)  → int    # address of turn rate field
engine._steer(session, proj)              # write turn rate
```

Limits: `MIN_BONUS_DEG=0.5`, `MAX_BONUS_DEG=10800.0`, `_MAX_WRITES_PER_TICK=24`.

## SkillCooldownEngine (`skill_cooldown/engine.py`)

Zeroes skill cooldown timers each tick.

```python
engine.set_write_service(ws)      # activate (None = deactivate)
engine.tick(session)              # call every 100ms

# tick internals (bodies [I]):
engine._get_skill_targets(session)          # list of (skill, target_ms) tuples
engine._resolve_cd_address(session, skill)  # address of cooldown field
engine._read_cd(session, address)           # read current cooldown ms
engine._apply(session, skill, target_ms)    # write 0 or target_ms
```

## PetReattackEngine (`pet_reattack/engine.py`)

Applies a re-attack percentage to the pet's sweep timing.

```python
engine.set_write_service(ws)
engine.stop()
engine.wants_fast_tick() → bool
engine.calibrated → bool           # True once pet sweep span measured
engine.pet_name → Optional[str]
engine.pet_equipped → bool
engine.applied_percent → float     # last written %
engine.achieved_period → float     # measured period after apply

engine.confirm_pet()               # acknowledge new pet after swap
engine.refresh_pet_identity()      # re-read pet slot
```

## Teleport (`teleport/t_a..t_g`)

**Status: partially implemented — needs GamePack offsets to fully function.**

| File | Purpose | Status |
|---|---|---|
| `t_a.py` | `jump(ctx, waypoint)` — entry point, verifies map, calls writes | ✓ implemented |
| `t_b.py` | Multi-hop route planning | partial |
| `t_c.py` | `ship_instance`, `read_map_id`, `destination_writes`, `read_position` | stubs [I] |
| `t_d.py` | Waypoint capture | stub [I] |
| `t_e.py` | Travel status poller | stub [I] |
| `t_f.py` | TeleportContext builder | stub [I] |
| `t_g.py` | Fast-travel spot persistence (config JSON) | ✓ implemented |
| `map_groups.py` | Map group definitions | ✓ |
| `native_side.py` | Native extension bindings for position reads | stub [I] |
| `types.py` | `JumpResult`, `TravelStatus`, `Waypoint` | ✓ |

`t_c.destination_writes(ctx, waypoint)` = the core write addresses for teleport. Needs GamePack offsets for position fields. Currently stub.

`t_g.py` reads/writes fast-travel spots to `config.fast_travel_spots_json` (local config key). The `features_panel` teleport list is populated from `session._game_pack.fast_travel_spots_json`.

## POV feature (`auto_farm/pov_feature.py`)

Not tick-based — writes on user toggle/slider change. See `.claude/pov-write-chain.md`.
