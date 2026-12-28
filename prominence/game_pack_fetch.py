"""Fetch a live GamePack from the auth server using saved credentials."""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import logging
import sys
from pathlib import Path
from typing import Optional

_log = logging.getLogger(__name__)


def _dpapi_decrypt(data: bytes) -> bytes:
    """Decrypt a Windows DPAPI blob for the current user."""
    class _BLOB(ctypes.Structure):
        _fields_ = [("cbData", ctypes.wintypes.DWORD),
                    ("pbData", ctypes.POINTER(ctypes.c_ubyte))]

    crypt32 = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    buf = (ctypes.c_ubyte * len(data))(*data)
    blob_in  = _BLOB(len(data), buf)
    blob_out = _BLOB()
    ok = crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0,
        ctypes.byref(blob_out))
    if not ok:
        raise RuntimeError(f"CryptUnprotectData failed: {ctypes.get_last_error()}")
    result = bytes(bytearray(blob_out.pbData[:blob_out.cbData]))
    kernel32.LocalFree(blob_out.pbData)
    return result


def _get_refresh_token() -> str:
    secrets_path = Path(
        __import__('os').environ.get('APPDATA', ''),
        'Prominence', 'secrets.bin')
    if not secrets_path.exists():
        raise FileNotFoundError(f"secrets.bin not found: {secrets_path}")
    encrypted = secrets_path.read_bytes()
    decrypted = _dpapi_decrypt(encrypted)
    obj = json.loads(decrypted.decode('utf-8'))
    return obj['prominence']['refresh_token']


def _get_primary_mac() -> Optional[str]:
    try:
        from prominence_shared.auth.pc_id import get_primary_mac
        return get_primary_mac()
    except Exception:
        pass
    try:
        import subprocess
        out = subprocess.check_output(
            ['getmac', '/v', '/fo', 'csv', '/nh'],
            text=True, stderr=subprocess.DEVNULL)
        for line in out.strip().splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) >= 3:
                mac_raw = parts[2].replace('-', ':').lower()
                if not any(v in parts[0].lower() for v in
                           ['vmware', 'virtual', 'hyper-v', 'bluetooth', 'wan', 'loopback']):
                    return mac_raw
    except Exception:
        pass
    return None


def fetch_game_pack(
    profile: str = 'skyclient_dx11',
    client_version: str = '3.6.0',
    out_dir: Optional[Path] = None,
    out_name: Optional[str] = None,
    auth_base: str = 'https://daat-admin-web.vercel.app',
) -> Path:
    """Fetch GamePack from server, strip signature, save locally. Returns saved path."""
    import urllib.request

    refresh_token = _get_refresh_token()
    _log.info("fetch_game_pack: got refresh token")

    pc_mac = _get_primary_mac() or ''
    _log.info("fetch_game_pack: pc_mac=%s", pc_mac)

    # Refresh token → access token
    refresh_body = json.dumps({
        'refresh_token': refresh_token,
        'pc_mac': pc_mac,
        'client_version': client_version,
        'expired_session_ok': False,
    }).encode()
    req = urllib.request.Request(
        f"{auth_base}/api/v1/auth/refresh",
        data=refresh_body,
        headers={'Content-Type': 'application/json'},
        method='POST')
    with urllib.request.urlopen(req, timeout=15) as r:
        auth_resp = json.loads(r.read())

    access_token = auth_resp.get('access_token')
    if not access_token:
        raise RuntimeError(f"No access_token in response: {auth_resp}")
    _log.info("fetch_game_pack: access token obtained")

    # Fetch GamePack
    gp_req = urllib.request.Request(
        f"{auth_base}/api/v1/game-pack?profile={profile}&ship=1",
        headers={'Authorization': f'Bearer {access_token}'},
        method='GET')
    with urllib.request.urlopen(gp_req, timeout=30) as r:
        gp_data = json.loads(r.read())

    # Strip signature
    gp_data.pop('signature', None)
    _log.info("fetch_game_pack: got GamePack profile=%s game=%s",
              gp_data.get('profile'), gp_data.get('game'))

    # Save
    if out_dir is None:
        # Save next to exe (Nuitka onefile) or project root
        exe_dir = Path(sys.argv[0]).resolve().parent
        out_dir = exe_dir / 'game_packs'
    out_dir.mkdir(parents=True, exist_ok=True)
    if out_name is None:
        out_name = f"{profile}.json"
    out_path = out_dir / out_name
    out_path.write_text(json.dumps(gp_data, indent=2), encoding='utf-8')
    _log.info("fetch_game_pack: saved to %s", out_path)
    return out_path
