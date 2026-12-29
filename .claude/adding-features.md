# Adding a New Feature

Pattern used by all existing features. Follow this for any new feature.

## 1. Create the engine (`core/features/<name>/engine.py`)

```python
class MyFeatureEngine:
    def __init__(self) -> None:
        self._write: Optional[WriteService] = None
        self._running: bool = False

    def set_write_service(self, ws: Optional[WriteService]) -> None:
        self._write = ws

    def stop(self) -> None:
        self._running = False

    def tick(self, session) -> None:
        try:
            self._tick(session)
        except Exception as exc:
            _log.warning("my_feature: tick error: %s", exc)

    def _tick(self, session) -> None:
        if self._write is None:
            return
        # write to game memory here
```

Add `__init__.py` to the feature folder.

## 2. Add write purpose to `q_b.py` (if new purpose needed)

Check if an existing purpose fits first (`agear_projection`, `engine_speed`, etc.). If new:

```python
MY_FEATURE = 'my_feature'   # add to constants

_DEFAULT_ALLOWED: dict[str, frozenset[str]] = {
    SKYCLIENT_DX11: frozenset({
        ...,
        MY_FEATURE,   # add here if DX11 supports it
    }),
    ...
}
```

Only add `[C]` purposes — purposes are XOR-encoded in the binary and confirmed.

## 3. Add builder to `services/builders.py`

```python
MY_FEATURE_PURPOSE = 'my_feature'

def build_my_feature_write_service(session, **kwargs) -> Optional[WriteService]:
    return _build_write_service(session, MY_FEATURE_PURPOSE, **kwargs)
```

## 4. Wire into `ui/features_panel.py`

```python
# __init__: add engine
self._my_engine = MyFeatureEngine()

# _build_ui: add group box
left.addWidget(self._build_my_feature_group())

def _build_my_feature_group(self) -> QGroupBox:
    g = QGroupBox("My Feature")
    h = QHBoxLayout(g)
    self._my_check = QCheckBox("Enable")
    self._my_check.toggled.connect(self._on_my_toggle)
    h.addWidget(self._my_check)
    return g

def _on_my_toggle(self, checked: bool):
    session = self._session()
    if session is None:
        return
    ws = build_my_feature_write_service(session)
    if checked and ws:
        self._my_engine.set_write_service(ws)
    else:
        self._my_engine.stop()

# _tick: add engine tick
self._my_engine.tick(session)

# on_session_detached: add cleanup
self._my_engine.stop()

# _set_enabled: add checkbox
self._my_check,
```

## 5. Update `q_b` allowed purposes in `write-pipeline.md`

Add the new purpose to the table in `.claude/write-pipeline.md` with correct profile columns.

## Notes

- Tick-based features (missile, skill-cd, pet, any new engine): use `set_write_service(None)` to disable if no `.stop()`, or `stop()` if available.
- POV-style (no engine): one `tick()` that applies whatever is switched on, called by the timer and on every change. See `CameraPanel.tick`. For a number, reuse `widgets.SliderRow`.
- To find an object without a GamePack, search by class name like `camera_finder`. Run it on a thread, re-check the vtable before each write, and expose a `status` text.
- For features needing GamePack offsets: use `_resolve_offset(session, 'field_name')` in features_panel, or `resolver.resolve_address(session, entry)` in engine. These return `None` until real GamePack is loaded; tell the user through `self._status` instead of failing silently.
- `q_m.running()` is always False, so it protects nothing. New memory searches must do the service check in `camera_finder.find`.
- On detach, restore anything you changed in `on_session_detached`; the session is still alive there.
- Add a test in `tests/` with a fake game (see `tests/test_pack_to_pov.py`, and `tests/test_ui.py` for the windows). `q_a.py`, `reader.py` and `q_m.py` cannot be imported on macOS, so keep logic out of them.
