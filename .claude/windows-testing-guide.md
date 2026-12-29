# Windows Testing Guide

## Option A — Run from source

```powershell
# 1. Install Python 3.14 from python.org (Windows x64)
pip install PySide6
cd Prominence-standalone
python run.py
```

## Option B — Compiled exe (GitHub Actions)

Push a tag → CI builds `prominence-standalone.exe` via Nuitka.
```bash
git tag v0.1.0 && git push origin main --tags
```
Download artifact from GitHub Actions → `prominence-standalone.exe`.

## Pack file

Not needed for FOV and Distance. A real GamePack only matters for the other features.

**Where to place it:**
- Compiled exe: create `game_packs\` folder next to `prominence-standalone.exe`
- Source mode: `data\game_packs\` in project root

**Capture from original Prominence — Fiddler Classic (easiest):**
1. Install Fiddler Classic (free, getfiddler.com)
2. Tools → Options → HTTPS → "Decrypt HTTPS traffic" → install cert
3. Run original Prominence v3.5.12, log in
4. In Fiddler: filter `Host: daat-admin-web.vercel.app`
5. Find `GET /api/v1/game-pack` → Response → Raw tab → copy JSON body
6. Save as `game_packs\<anyname>.json`, remove the `"signature"` field

**Alternative: mitmproxy**
```powershell
pip install mitmproxy
mitmweb --listen-port 8080          # run as admin
certutil -addstore root "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer"
# Set system proxy 127.0.0.1:8080, run Prominence, capture /api/v1/game-pack
```

**Filename:** any `.json` name works — it becomes the name under Setup, Game pack.

## Phase 3 gate test checklist

Run SkyClient DX11 (version 5.2.6.46) first. Then:

- [ ] `python run.py` → "Waiting for the game" if the game is not running
- [ ] Close `zoom.py`, start the game → "Connected to SkyClient" within a few seconds
- [ ] In game → "Camera ready". Note the time in Help → Diagnostics, and whether it says "pointer in the exe"
- [ ] Drag Field of view → the row ticks itself and the view changes
- [ ] Set Distance to 300 → the view moves back
- [ ] Back to normal view → normal
- [ ] Change map with a row ticked → the view comes back by itself
- [ ] Disconnect with a row ticked → normal view; Connect → the change is back
- [ ] Close the app with a row ticked → normal view
- [ ] Close the game → "Waiting for the game"; start it again → it reconnects
- [ ] Keep on top works over the game window (exclusive fullscreen may still cover it)
- [ ] Help → Diagnostics → Copy report → paste somewhere: no Windows user name in it

## Expected attach log output

Shown in Help → Diagnostics.

```
INFO  attach: found SkyClient.exe pid=XXXX
INFO  attach: MemoryReader opened
INFO  attach: bases from pack: {}
INFO  attach: native extension ready for profile=skyclient_dx11
INFO  attach: session established pid=XXXX profile=skyclient_dx11
INFO  camera found at 0x... (pointer in the exe, 0.x s)
```

## If something does not work

Help → Diagnostics (F12) shows which step fails. **Copy report** puts everything into the clipboard.

| Message | Meaning |
|---|---|
| Waiting for the game | `SkyClient.exe` is not running. For another client choose it under Setup, Profile |
| Could not connect ... administrator | Game runs as administrator: run the app as administrator too |
| Looking for the camera... | Still searching; the full search can take seconds |
| No camera yet | Not in game; it retries every 5 s |
| Found 2 cameras | Ambiguous, so nothing is written unless `bases.game_main` in the pack leads to a valid camera |
| The game did not accept the change | Windows refused the write: run as administrator |
| anti-cheat service ... is running | Stopped on purpose. Not something to work around |
| Game pack ... could not be read | Broken JSON. FOV and Distance still work |
| `No module named 'PySide6'` | `pip install PySide6` |

Compare with `python tools\zoom.py` (shows the camera, changes nothing). If that works and the app does not,
the fault is in the app. If the view ever stays changed: `python tools\zoom.py --reset`.
