"""SteerMe's own keys. Windows keeps them (Credential Manager), so they are in no file and in no backup by accident."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

_GENERIC, _THIS_PC, _NOT_FOUND = 1, 2, 1168


class _Credential(ctypes.Structure):
    _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                ("Comment", wintypes.LPWSTR), ("LastWritten", wintypes.FILETIME), ("BlobSize", wintypes.DWORD),
                ("Blob", ctypes.c_void_p), ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD),
                ("Attributes", ctypes.c_void_p), ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]


def _windows():
    if os.name != "nt":
        raise OSError("SteerMe keeps its keys in the Windows Credential Manager, and this is not Windows")
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                              ctypes.POINTER(ctypes.POINTER(_Credential))]
    api.CredWriteW.argtypes = [ctypes.POINTER(_Credential), wintypes.DWORD]
    api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    api.CredFree.argtypes = [ctypes.c_void_p]
    return api


def _target(name: str) -> str:
    elsewhere = os.environ.get("STEER_HOME")  # a trial home gets keys of its own
    return f"SteerMe {name}" + (f" ({elsewhere})" if elsewhere else "")


def read(name: str) -> bytes | None:
    api, found = _windows(), ctypes.POINTER(_Credential)()
    if not api.CredReadW(_target(name), _GENERIC, 0, ctypes.byref(found)):
        if ctypes.get_last_error() == _NOT_FOUND:
            return None
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(found.contents.Blob, found.contents.BlobSize)
    finally:
        api.CredFree(found)


def write(name: str, value: bytes) -> None:
    blob = ctypes.create_string_buffer(value, len(value))
    entry = _Credential(Type=_GENERIC, TargetName=_target(name), BlobSize=len(value), Persist=_THIS_PC,
                        Blob=ctypes.cast(blob, ctypes.c_void_p), UserName="SteerMe")
    if not _windows().CredWriteW(ctypes.byref(entry), 0):
        raise ctypes.WinError(ctypes.get_last_error())


def delete(name: str) -> None:
    if not _windows().CredDeleteW(_target(name), _GENERIC, 0):
        raise ctypes.WinError(ctypes.get_last_error())


def _wait_lock(fd: int) -> None:
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX)


def get_or_make(name: str) -> bytes:
    if (key := read(name)) is not None:
        return key
    from steerme import store

    path = store.home() / "locks" / f"key-{name}.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        _wait_lock(handle.fileno())
        if (key := read(name)) is None:
            key = os.urandom(32)
            write(name, key)
    return key
