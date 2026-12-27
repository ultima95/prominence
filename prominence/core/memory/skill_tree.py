# module: prominence.core.memory.skill_tree
# RE source: runtime.dll, module init VA 0x181e4d990
# Confidence: [C] all function names, line numbers, Protocol methods, log strings confirmed
from __future__ import annotations

import logging
from typing import Optional, Protocol

_log = logging.getLogger(__name__)


class ReaderLike(Protocol):  # line 16 [C]
    def read_u8(self, addr: int) -> int: ...               # line 18 [C]
    def read_u64(self, addr: int) -> int: ...              # line 21 [C]
    def is_canonical_user_pointer(self, val: int) -> bool: ...  # line 24 [C]


def _native(session: object) -> object:  # line 27 [C]
    # Returns native_twin from session [I]
    return getattr(session, 'native_twin', None)  # [I]


def resolve_skill_root(reader: ReaderLike, instance_addr: int) -> int | None:  # line 30 [C]
    # Resolves skill tree root from instance address [I]
    try:
        return _root_from_instance(reader, instance_addr)
    except Exception as exc:
        _log.debug('resolve_skill_root: read failed: %s', exc)  # [C]
        return None


def walk_skills(reader: ReaderLike, root: int, depth: int = 0) -> list:  # line 51 [C]
    # Walks skill tree nodes from root; depth-limited [I]
    nodes: list = []
    try:
        # [I] exact tree walk not recovered
        pass
    except Exception as exc:
        _log.debug('walk_skills: torn read at node 0x%X: %s', root, exc)  # [C]
    return nodes


def root_from_instance(session: object, instance_addr: int) -> int | None:  # line 78 [C]
    native = _native(session)
    if native is None:
        return None
    return _root_from_instance(native, instance_addr)  # [I]


def _root_from_instance(reader: ReaderLike, instance_addr: int) -> int | None:  # line 81 [C]
    # Fingerprints skill head to find root address [I]
    # Log when no offset found [C]:
    # 'skill-head fingerprint: no offset in [0x%X,0x%X) reached a map with >=%d known skill ids (best candidate had %d)'
    return None  # [I]


def _count_skill_keys(reader: ReaderLike, addr: int) -> int:  # line 101 [C]
    # Counts known skill IDs at address [I]
    return 0  # [I]


def discover_skill_head_offset(reader: ReaderLike, instance_addr: int) -> int | None:  # line 125 [C]
    # Discovers skill head offset by scanning [I]
    return None  # [I]


def fingerprint_skill_head(reader: ReaderLike, head_addr: int) -> int:  # line 129 [C]
    # Returns count of matching skill IDs at head [I]
    return 0  # [I]
