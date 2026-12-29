# POV: FOV and Distance

Needs no `game_main` and no GamePack.

## Finding the camera (`core/memory/camera_finder.py`)

```
".?AVCCamera@@" in the exe image       MSVC class name (RTTI)
  → type descriptor → object locator   signature 1, offset 0, own RVA matches
  → vtable address
  → 1. pointers in the exe's writable data that lead to an object with that vtable
  → 2. otherwise every heap object starting with that vtable
  → keep those that pass camera_math.parse_lens
```

- Step 1 exists because the exe keeps a global pointer to the camera (exe+0x1026908 on 5.2.6.46, measured live).
  Its position is searched for each time, never stored, so a game update should not break it.
- `thorough=False` stops after step 1. The app uses it to look ahead while nothing is ticked; ticking a box
  upgrades to the full search at once.
- Exactly one usable camera is required. 0 or 2+ counts as a failed search (see the backup below).
- Runs on its own thread with its own read handle; a full search can take seconds. Never call `find()` from the UI thread.
- Known anti-cheat service running → `AntiCheatActive`: no search, no backup, no writes.
- `search(mem)` is the testable part; `find(pid)` adds the Windows access.
- `tools/zoom.py` + `tools/probe.py` do step 2 separately, so they run without the app.

**Backup, only if the search fails:** `read_ptr64(session._bases['game_main'] + cam_slot_from_gm)`.
`cam_slot_from_gm` [C]: skyclient=-136, skyclient_dx11=-240, dreamace=-128.

## Camera offsets

| Offset | Field | Access |
|---|---|---|
| +0 | vtable pointer | read: proves the object is still a camera |
| +80 | view matrix, **not FOV** | never write, the game rebuilds it [C] |
| +208 | FOV in radians | read only, so the normal view can always be recomputed |
| +212 | aspect (w/h) | read only |
| +216 / +220 | near / far plane (far is 100000 in the ao-4.6 source) | read only |
| +224 | projection `_11` | FOV [C] |
| +244 | projection `_22` | FOV [C] |
| +264 | projection `_33` | Distance |
| +280 | projection `_43` | Distance |
| +284 | projection `_44`, 0 in the game's own matrix | Distance |

+208 to +220 come from ao-4.6 `d3dutil.h`. `zoom.py` relies on them and works on the live client.

## FOV

`y = 1 / tan(fov / 2)`, `x = y / aspect`. Write x to +224 and y to +244, always both.
Restore: the same formula with the game's own +208 and +212.

| FOV (16:9) | proj_x | proj_y |
|---|---|---|
| 72 | 0.7742 | 1.3764 |
| 100 | 0.4720 | 0.8391 |

Range 1–1000 degrees. 180 to 360 is upside down, then it repeats every 360.

## Distance

`camera_math.slide(near, far, distance)` returns `_33, _43, _44`. Range 60 (normal) to 1,000,000.

```
back  = distance - 60
n, f  = max(near, back - 1000), far + back
_33   = f / (f - n),  _43 = (back - n) * _33,  _44 = back
```

- Only the finished picture moves. The game keeps its real camera within 60 units of the ship, so aiming,
  loading and culling still happen from there.
- The depth range has to move too: with the game's far plane alone, the screen is blank past ~100000.
- Beyond about 1060, things more than 1000 units behind the real camera are not drawn.
- Restore: distance 60 gives back the game's exact values.

## Code path

```
CameraPanel.tick()              every 100 ms, and on every change
  → PovFeature.set_fov / set_distance for each ticked row
      → look()                  camera in use still valid? else search, retry every 5 s
      → write, then read one value back; a mismatch means Windows refused the write
  → nothing ticked: look(thorough=False), so the camera is ready in advance
  → PovFeature.status           searching, or why it failed; "" when all is well → shown under the title

untick, Back to normal view, Disconnect, closing the app
  → PovFeature.disable (FOV) / set_distance() (60): restore; never starts a search
```

`_is_camera` runs before every write: `read_lens` plus the vtable. The vtable matters because freed
memory can still look like a valid camera.

`SessionPanel.disconnect_game` emits `detached` **before** `SessionManager.detach()`; the restore needs the live session.

## Not in the app

Camera pitch (top-down view) exists only as `tools/zoom.py --pitch`. It uses follow-camera fields taken from
the ao-4.6 source (+384 to +508), not confirmed on the live client, and must write every ~4 ms.

## COLLAPSED_PROJ_Y

`-4.371139e-08` = `1/tan(90°)`, a 180° FOV. The original's Zoom mode and Auto Farm write it to **both**
scales (`_11` divided by aspect). `pov_projection.collapse()` here writes only `_22`, so it does not match
the binary. The POV feature does not use it.

## Write purpose

`agear_projection` for skyclient_dx11 and dreamace, `agear_pov` for skyclient.
