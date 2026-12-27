# module: prominence.core.ct.types
# RE source: runtime.dll, module init VA 0x180e54fd0
# Confidence: [C] all enum values, class names, method names confirmed
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Sequence


class ValueType(Enum):  # line 9 [C]
    BYTE    = 'BYTE'      # [C] 1 byte
    WORD    = 'WORD'      # [C] 2 bytes [C]
    DWORD   = 'DWORD'     # [C] 4 bytes [C]
    INT32   = 'INT32'     # [C] 4 bytes [C]
    INT64   = 'INT64'     # [C] 8 bytes [C]
    QWORD   = 'QWORD'     # [C] 8 bytes [C]
    FLOAT   = 'FLOAT'     # [C] 4 bytes
    DOUBLE  = 'DOUBLE'    # [C] 8 bytes [C]
    POINTER = 'POINTER'   # [C]
    STRING  = 'STRING'    # [C]
    ARRAY   = 'ARRAY'     # [C]
    UNKNOWN = 'UNKNOWN'   # [C]


def parse_variable_type(s: str) -> ValueType:  # line 24 [C]
    try:
        return ValueType(s)
    except ValueError:
        return ValueType.UNKNOWN


@dataclass
class AddressExpr:  # line 30 [C]
    base: str                           # [I] base expression key
    offsets: tuple[int, ...] = ()       # [I] pointer chain offsets
    module: str | None = None           # [I] module name when module-relative

    def is_module_relative(self) -> bool:  # line 35 [C]
        return self.module is not None  # [I]


@dataclass
class CheatEntry:  # line 39 [C]
    key: str                            # [I] entry key
    value_type: ValueType = ValueType.UNKNOWN  # [I]
    expr: AddressExpr | None = None     # [I]
    description: str = ''               # [I]

    def has_pointer_chain(self) -> bool:  # line 49 [C]
        return self.expr is not None and len(self.expr.offsets) > 0  # [I]
