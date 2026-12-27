# module: prominence.log_traceback_text
# RE source: runtime.dll, referenced by logging_setup.py constant slots
# Confidence: [C] the 3 exported names (MAX_TRACEBACK_CHARS, CUT_MARKER, format_bounded_traceback) confirmed from logging_setup slots 33-35
# Body [I] - functional stub
from __future__ import annotations
import traceback

MAX_TRACEBACK_CHARS: int = 8192  # [I] reasonable default; original value not recovered

CUT_MARKER: str = '...<cut>...'  # [I]


def format_bounded_traceback(exc_info: tuple, max_chars: int = MAX_TRACEBACK_CHARS) -> str:
    if exc_info[0] is None:
        return ''
    text = ''.join(traceback.format_exception(*exc_info))
    if len(text) > max_chars:
        return text[:max_chars] + CUT_MARKER
    return text
