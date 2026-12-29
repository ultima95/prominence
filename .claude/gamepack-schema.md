# GamePack JSON Schema

Loaded by `game_pack_local.load_game_pack(path)` → `SimpleNamespace` (recursive).
Served by original app from `https://daat-admin-web.vercel.app/api/v1/game-pack`.
Strip `signature` field before saving locally.

- **0 means not set**, for bases and offsets alike.
- JSON has no hex. The loader also accepts `0x...` after a colon (bare or quoted for `bases`), but GamePack Editor reads strict JSON, so prefer decimal.
- `profile` decides which profile is used at attach, whatever is chosen under Setup, Profile.
- FOV and Distance need no pack at all. `bases.game_main` is only their backup.

## Top-level keys ([C] = confirmed from binary strings)

```json
{
  "game":    "skyclient",           [C]
  "profile": "skyclient_dx11",      [C]

  "bases": {                        [C] Mapping[str, int]
    "game_main": 0,
    "shuttle":   0
  },

  "classes": {},                    [C] Mapping[str, int]

  "offsets": {                      [C] Mapping[str, Mapping[str, int]]
    "gameinfo":  {},                sub-keys [I] unknown
    "sceneinfo": {}                 sub-keys [I] unknown
  },

  "patterns": {},                   [C] AOB patterns — Rust scanner calls materialize()
                                       format: {"name": "AA BB ?? CC DD ..."}

  "app_sites":  [],                 [C] list
  "ship_sites": [],                 [C] list
  "inv_sites":  [],                 [C] list
  "ms_sites":   [],                 [C] list

  "skill_prefix":        0,         [C] int
  "skill_suffix":        0,         [C] int
  "skill_target_offsets": [],       [C] list

  "ship_blocks": [],                [C] list
  "deltas":      {},                [C] dict

  "hud_full_hide_offset":       0,  [C] int
  "hud_shown_offset":           0,  [C] int
  "info_interface_from_gamemain":0, [C] int
  "game_main_from_shuttle":     0,  [C] int
  "screen_state_offset":        0,  [C] int
  "screen_state_backref_offset": 0, [C] int
  "instr_length":               0,  [C] int

  "fast_travel_spots_json": []      [I] list of waypoint objects
}
```

## Hardcoded offsets (do NOT put in GamePack — already in source)

Camera layout per profile is hardcoded in `camera_reader._CFG_BY_PROFILE`:
- `skyclient_dx11`: `cam_slot_from_gm=-240, view=80, proj_x=224, proj_y=244`

Other hardcoded values (from binary):
- `hovered_building_reader._BAKED = {'skyclient_dx11': (179376, 2176)}`
- `game_window_count._CHARACTER_INFO_OPEN_BY_PROFILE = {'skyclient_dx11': 9176}`
- `socket_state_reader: {'skyclient': 456, 'skyclient_dx11': 456, 'dreamace': 480}`

## How `features_panel._resolve_offset` reads it

```python
# looks for FLAT key directly on game_pack.offsets namespace
getattr(session._game_pack.offsets, 'engine_speed', None)
getattr(session._game_pack.offsets, 'engine_turn_rate', None)
```

Returns None if the value or `game_main` is 0. `offsets.pov_address` is not used by anything.
