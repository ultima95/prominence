# Session Attach Flow

## Sequence (SessionManager.attach)

```
1. find_pid(profile.process_name)         # find_process.py, Windows process snapshot
      SkyClient.exe for skyclient / skyclient_dx11

2. MemoryReader(pid, profile.key)         # reader.py
      OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, pid)
      IsWow64Process → self._wow64

3. native_twin.has(profile.key)           # native_twin.py → _aob_native
      _aob_native.supports(profile_key) → bool

4. _aob_native.session_anticheat_allows_attach(pid, profile.key, host)
      host.anticheat.running → if AC not running → allowed
      if AC running and driver ready → allowed (with log)
      if AC running and no driver → refused

   This is the only native call. The original's AOB scan is not wired up here.

5. Bases = non-zero values of the pack's "bases"    # _pack_bases()
      0 means not set and is left out, so _bases may be {}

6. Session created:
      Session(pid, profile_key, profile, _reader, _bases, _game_pack)
      stored in SessionManager._session
```

The camera is not part of attach. `CameraPanel` starts looking for it right afterwards, in the background.

## SessionPanel

- Polls every 2 s: connects when the game appears, disconnects when it is gone (`SessionManager.is_running`).
- After the user clicks Disconnect it stays disconnected until they click Connect.
- A failed attach is shown in the window and retried on the next poll.
- No pack is needed. Without one, or with an unreadable one, the profile is the one chosen under Setup
  (default `skyclient_dx11`) and only the camera features work.
- A pack's `"profile"` overrides the chosen profile, and the Profile menu is then disabled.
- `detached` is emitted **before** `SessionManager.detach()`, so listeners can still restore game state.
- Ticked camera rows stay ticked across a disconnect and are applied again on the next connection.

## Session fields

```python
session.pid           # int: game process pid
session.profile_key   # str: 'skyclient_dx11'
session.profile       # GameProfile object (key, process_name, anticheat, renderer)
session._reader       # MemoryReader (read_f32/f64/i32/u8/u16/u32/u64/ptr64/bytes)
session._bases        # dict[str, int]: from the pack, non-zero only; may be {}
session._game_pack    # SimpleNamespace from load_game_pack() (attribute access)
session._gear         # Optional[str]: current gear state
```

## MemoryReader API (all [C])

```python
reader.read_bytes(addr, size) → bytes
reader.read_f32(addr)  → float
reader.read_f64(addr)  → float
reader.read_i32(addr)  → int
reader.read_i64(addr)  → int
reader.read_u8(addr)   → int
reader.read_u16(addr)  → int
reader.read_u32(addr)  → int
reader.read_u64(addr)  → int
reader.read_ptr64(addr)→ int     # same as read_u64
reader.read_ascii_z(addr, max_len=256) → str
reader.close()                   # CloseHandle
```

## host object for _aob_native

Built by `_make_host(profile_key, reader, game_pack)` in session_manager.py:
```python
host.profile_key               # str
host.reader                    # MemoryReader (native calls read_bytes/read_ptr64/read_ascii_z)
host.game_pack                 # SimpleNamespace
host.anticheat.running         # from q_m.running
host.anticheat.refusal_message # from q_m.refusal_message
host.driver.DRIVER_READS_UNDER_EAC  # from driver_reader
host.driver.ready              # from driver_reader.ready (always False, driver out of scope)
```

## native_twin.py API

```python
native_twin.has(profile_key) → bool   # wraps _aob_native.supports()
native_twin.use(profile_key) → module # returns _aob_native module directly
```

`_aob_native` exposes: `session_anticheat_allows_attach(pid, profile_key, host)`.
The AOB scan is internal to `_aob_native`; nothing in this repo gets base addresses from it.
