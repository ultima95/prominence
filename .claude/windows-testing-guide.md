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

## GamePack setup (do this first — without it POV write silently fails)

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

**Filename:** any `.json` name works — it becomes the display name in the pack dropdown.

## Phase 3 gate test checklist

Run SkyClient DX11 (version 5.2.6.46) first. Then:

- [ ] `python run.py` → window opens, no crash
- [ ] Profile dropdown shows `skyclient_dx11`
- [ ] Pack dropdown shows `skyclient_dx11_5.2.6.46`
- [ ] Edit → GamePack Editor → editor dialog opens with real values
- [ ] Click Attach → status shows "● Attached (pid XXXX)"
- [ ] POV group enables
- [ ] Check "Enable" POV → zoom effect visible in game
- [ ] Move slider → FOV changes
- [ ] Uncheck "Enable" → zoom restored
- [ ] Detach → status shows "○ Not attached", controls disable

## Expected attach log output

```
INFO  session_panel: attaching skyclient_dx11
INFO  session_manager: found SkyClient.exe pid=XXXX
INFO  session_manager: MemoryReader opened
INFO  session_manager: native extension ready for profile=skyclient_dx11
INFO  session_manager: session established pid=XXXX profile=skyclient_dx11
INFO  session_panel: attached pid=XXXX
```

## If attach fails

| Error | Cause | Fix |
|---|---|---|
| "process not found: SkyClient.exe" | Game not running | Start SkyClient first |
| "OpenProcess failed" | Insufficient permissions | Run as admin |
| AOB scan finds nothing / game_main=0 | Mock GamePack (no real patterns) | Capture real GamePack first |
| `ImportError: No module named 'PySide6'` | PySide6 not installed | `pip install PySide6` |

## If POV write silently fails

Check `session._bases['game_main']` is non-zero (requires real GamePack patterns). Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```
Then `pov_feature` debug lines will show cam_slot resolution.
