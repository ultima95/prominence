# module: prominence_shared.auth.pc_id
# RE source: runtime.dll, module init VA 0x183f5c110, slot annotated 1003 lines
# Confidence: [C] all function names, ctypes field names, regex pattern, IGNORECASE flag confirmed
#             [I] ctypes struct layout, function bodies, return format
from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import re

_log = logging.getLogger(__name__)

# [C] confirmed from binary: regex and IGNORECASE flag
_VIRTUAL_PATTERN = re.compile(
    r'(vEthernet|VMware|VirtualBox|Hyper-V|VPN|Loopback|TAP-|Bluetooth|WSL)',
    re.IGNORECASE,
)

# [C] all field names confirmed from binary: Next, Length, Flags, IfIndex, Description,
# FriendlyName, DnsSuffix, FirstUnicastAddress, FirstAnycastAddress, FirstMulticastAddress,
# FirstDnsServerAddress, PhysicalAddress, PhysicalAddressLength, IfType, OperStatus

class _IpAdapterAddresses(ctypes.Structure):  # [I] struct name; field names [C]
    pass  # [I] forward declaration; full layout needs Windows SDK size verification


_IpAdapterAddresses._fields_ = [  # [I] field order and types
    ('Length',                ctypes.c_ulong),
    ('IfIndex',               ctypes.c_ulong),
    ('Next',                  ctypes.c_void_p),   # pointer to next adapter [I]
    ('Flags',                 ctypes.c_ulong),
    ('IfType',                ctypes.c_ulong),
    ('OperStatus',            ctypes.c_ulong),
    ('PhysicalAddressLength', ctypes.c_ulong),
    ('PhysicalAddress',       ctypes.c_ubyte * 8),
    # LPWSTR fields: FriendlyName, Description, DnsSuffix [C] — stored as wchar pointers [I]
    ('FriendlyName',          ctypes.c_wchar_p),
    ('Description',           ctypes.c_wchar_p),
    ('DnsSuffix',             ctypes.c_wchar_p),
    # Remaining pointer fields [C names, [I] layout]
    ('FirstUnicastAddress',   ctypes.c_void_p),
    ('FirstAnycastAddress',   ctypes.c_void_p),
    ('FirstMulticastAddress', ctypes.c_void_p),
    ('FirstDnsServerAddress', ctypes.c_void_p),
]


def _a2(adapter_ptr: ctypes.c_void_p) -> str | None:  # line 23 [C]
    # Extracts MAC bytes from an adapter pointer and formats them. [I]
    try:
        adapter = ctypes.cast(adapter_ptr, ctypes.POINTER(_IpAdapterAddresses)).contents  # [I]
        if adapter.PhysicalAddressLength == 6:  # [I]
            return _af(bytes(adapter.PhysicalAddress[:6]))
    except Exception:
        pass
    return None


def _ae(adapters: ctypes.c_void_p) -> str | None:  # line 26 [C]
    # Iterates adapter list; filters virtuals; returns first physical MAC. [I]
    ptr = adapters
    while ptr:
        try:
            adapter = ctypes.cast(ptr, ctypes.POINTER(_IpAdapterAddresses)).contents
            name = adapter.FriendlyName or adapter.Description or ''
            if not _VIRTUAL_PATTERN.search(name):  # [C] VIRTUAL_PATTERN used here
                mac = _a2(ptr)
                if mac:
                    return mac
            ptr = adapter.Next  # [I]
        except Exception:
            break
    return None


def _af(mac_bytes: bytes) -> str:  # line 56 [C]
    # Formats 6-byte MAC as 'aa:bb:cc:dd:ee:ff'. [I] exact format
    return ':'.join(f'{b:02x}' for b in mac_bytes)


def get_primary_mac() -> str | None:  # line 64 [C]
    # Returns primary physical MAC address, excluding virtual/VPN adapters. [C]
    # Uses GetAdaptersAddresses via ctypes. [I] exact IOCTL/flag values
    try:
        _iphlp = ctypes.WinDLL('iphlpapi', use_last_error=True)
        GAA_FLAG_INCLUDE_ALL_INTERFACES = 0x0100  # [I]
        AF_UNSPEC = 0
        size = ctypes.c_ulong(0)
        _iphlp.GetAdaptersAddresses(AF_UNSPEC, GAA_FLAG_INCLUDE_ALL_INTERFACES, None, None, ctypes.byref(size))
        buf = ctypes.create_string_buffer(size.value)
        ret = _iphlp.GetAdaptersAddresses(AF_UNSPEC, GAA_FLAG_INCLUDE_ALL_INTERFACES, None, buf, ctypes.byref(size))
        if ret != 0:
            return None
        return _ae(buf)  # [I]
    except Exception:
        return None
