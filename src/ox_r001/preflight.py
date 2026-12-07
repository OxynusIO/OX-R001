"""Read-only environment inventory; no network, installs, or credential access."""
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def command(args):
    """Return bounded local command output, or a diagnostic if unavailable."""
    if not shutil.which(args[0]):
        return {"available": False}
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)
        return {"available": True, "exit_code": result.returncode, "output": result.stdout.strip(), "error": result.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "error": str(exc)}


def memory():
    """Return total/available physical memory in bytes on Linux or Windows, else None."""
    meminfo = Path('/proc/meminfo')
    if meminfo.exists():
        fields = {}
        for line in meminfo.read_text().splitlines():
            key, _, value = line.partition(':')
            if key in ('MemTotal', 'MemAvailable'):
                fields[key] = int(value.split()[0]) * 1024
        return {"total": fields.get('MemTotal'), "available": fields.get('MemAvailable')}
    if sys.platform == 'win32':
        import ctypes

        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MemoryStatusEx()
        status.dwLength = ctypes.sizeof(MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return {"total": status.ullTotalPhys, "available": status.ullAvailPhys}
    return None


def main():
    """Print local capability information without modifying the machine."""
    disk = shutil.disk_usage(Path.cwd())
    report = {
        "platform": platform.platform(), "python": sys.version.split()[0],
        "disk_bytes": {"total": disk.total, "free": disk.free}, "memory_bytes": memory(),
        "gpu": command(['nvidia-smi', '--query-gpu=name,driver_version,memory.total,memory.free', '--format=csv,noheader']),
        "git": command(['git', '--version']), "docker": command(['docker', '--version']),
        "note": "Inventory only; not evidence of model or CUDA compatibility. Keep output private until reviewed."
    }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
