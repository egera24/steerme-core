"""Run a command and, when it ends or runs out of time, stop everything it started.

`subprocess.run(timeout=...)` stops only the direct process; an agent's shell commands would keep running. On Windows
the command is put in a Job Object, elsewhere in its own process group.
"""

from __future__ import annotations

import os
import signal
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Done:
    code: int
    stdout: str
    stderr: str
    timed_out: bool = False


if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _CREATE_SUSPENDED = 0x4  # so it cannot start a child before it is inside the job
    _KILL_ON_JOB_CLOSE, _EXTENDED_LIMITS = 0x2000, 9

    class _Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _Extended(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", _Basic), ("IoInfo", ctypes.c_uint64 * 6),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _resume = ctypes.WinDLL("ntdll").NtResumeProcess
    _resume.argtypes = [wintypes.HANDLE]

    def _contain(process: subprocess.Popen):
        """Put the suspended process in a new job and start it. Returns the function that kills the whole job."""
        job = _kernel32.CreateJobObjectW(None, None)
        limits = _Extended()
        # No "breakaway": Git's shell leaves any job that permits it, and the agent's commands would survive.
        limits.BasicLimitInformation.LimitFlags = _KILL_ON_JOB_CLOSE
        handle = int(process._handle)
        if not (job
                and _kernel32.SetInformationJobObject(job, _EXTENDED_LIMITS, ctypes.byref(limits),
                                                      ctypes.sizeof(limits))
                and _kernel32.AssignProcessToJobObject(job, handle)):
            error = ctypes.get_last_error()
            process.kill()
            raise OSError(error, "could not contain the process")
        _resume(handle)
        return lambda: _kernel32.CloseHandle(job)

    _POPEN = {"creationflags": _CREATE_SUSPENDED}
else:
    def _contain(process: subprocess.Popen):
        def stop() -> None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        return stop

    _POPEN = {"start_new_session": True}


def run(command: list[str] | str, cwd: Path, timeout: float, stdin: str | None = None,
        env: dict[str, str] | None = None, shell: bool = False) -> Done:
    """`timeout` is in seconds. `env` adds to this process's environment."""
    # Files, not pipes: a leftover child holds a pipe open, and reading it would wait for that child.
    with tempfile.TemporaryFile() as given, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        given.write((stdin or "").encode("utf-8"))
        given.seek(0)
        process = subprocess.Popen(command, cwd=cwd, shell=shell, env={**os.environ, **env} if env else None,
                                   stdin=given, stdout=out, stderr=err, **_POPEN)
        stop = _contain(process)
        timed_out = False
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            stop()
        process.wait()
        texts = []
        for handle in (out, err):
            handle.seek(0)
            texts.append(handle.read().decode("utf-8", errors="replace").replace("\r\n", "\n"))
        return Done(process.returncode, *texts, timed_out=timed_out)
