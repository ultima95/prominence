# Windows Testing Guide

## Setup

```powershell
# 1. Install Python 3.14 from python.org (Windows x64)
# 2. Install PySide6
pip install PySide6

# 3. Run
cd Prominence-standalone
python run.py
```

## GamePack capture (do this first)

Need real offsets before features work. Current `data/game_packs/skyclient_dx11_5.2.6.46.json` has zeros.

**Easiest: Fiddler Classic**
1. Install Fiddler Classic (free, getfiddler.com)
2. Tools → Options → HTTPS → check "Decrypt HTTPS traffic" → install cert when prompted
3. Run original Prominence v3.5.12 and log in
4. In Fiddler, filter: `Host: daat-admin-web.vercel.app`
5. Find `GET /api/v1/game-pack` request
6. Click response → Raw tab → copy JSON body
7. Paste into `data/game_packs/skyclient_dx11_5.2.6.46.json`
8. Remove the `"signature"` field

**Alternative: mitmproxy**
```powershell
pip install mitmproxy
# Run as admin:
mitmweb --listen-port 8080
certutil -addstore root "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer"
# Set system proxy: 127.0.0.1:8080
# Run Prominence → capture /api/v1/game-pack response
```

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
