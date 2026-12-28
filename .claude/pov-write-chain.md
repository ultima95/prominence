# POV Write Chain

## Camera offsets (all [C] from binary — `camera_reader.py`)

| Profile | cam_slot_from_gm | view | proj_x | proj_y |
|---|---|---|---|---|
| skyclient | -136 | 80 | 224 | 244 |
| skyclient_dx11 | -240 | 80 | 224 | 244 |
| dreamace | -128 | 80 | 224 | 244 |

## Pointer chain (skyclient_dx11 example)

```
game_main_base                        (from session._bases['game_main'])
  + (-240)  = ptr_addr
read_ptr64(ptr_addr)                  → cam_slot
  cam_slot + 80   = fov_addr          → write_f32(fov_deg)        [FOV in degrees]
  cam_slot + 224  = proj_x_addr       → read_f32 / write_f32      [save + restore]
  cam_slot + 244  = proj_y_addr       → write_f32(-4.371139e-08)  [collapse = zoom]
```

## Collapse mechanism

- **Enable POV**: read current proj_x/proj_y → save them → write proj_y = `COLLAPSED_PROJ_Y = -4.371139e-08` → game renders with extreme zoom
- **Disable POV**: write saved proj_x/proj_y back → zoom restored
- **FOV slider**: writes degrees as float32 to `cam_slot + 80` (actual FOV angle)

## Code path

```
features_panel._on_pov_toggle(True)
  → build_pov_write_service(session)      # builders.py
  → PovFeature.enable(session, ws)        # pov_feature.py
      → camera_reader.cfg(profile_key)    # get _CamCfg
      → read_ptr64(game_main - 240)       # → cam_slot
      → saved.configure(cam_slot, cfg)    # store addr_x, addr_y
      → saved.collapse(ws, reader, cfg)   # read proj, write COLLAPSED_PROJ_Y

features_panel._on_pov_value(val)
  → PovFeature.set_fov(session, ws, val)  # pov_feature.py
      → ws.write_f32(cam_slot + 80, val)  # direct FOV write

features_panel._on_pov_toggle(False)
  → PovFeature.disable(ws)               # pov_feature.py
      → saved.restore(ws)                # write back saved proj_x/proj_y
```

## Blocker for testing

`game_main` base requires AOB scan via `_aob_native.pyd`. AOB patterns come from GamePack (server-signed JSON). Current mock GamePack has patterns={}. Need real GamePack from network capture of original Prominence app.
