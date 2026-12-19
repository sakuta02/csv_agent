import ctypes
import resource
import sys
import sysconfig
from pathlib import Path


def mac_profile() -> bytes:
    """Разрешает чтение библиотек Python и часовых поясов."""
    roots = [
        "/System/Library", "/usr/lib", "/usr/share/zoneinfo",
        "/private/var/db/timezone", sysconfig.get_path("stdlib"),
        sysconfig.get_path("platstdlib"), sysconfig.get_path("purelib"),
        sysconfig.get_path("platlib"),
    ]
    paths = []
    for root in roots:
        path = str(Path(root).resolve())
        if '"' in path or "\\" in path:
            raise RuntimeError("Некорректный путь к библиотекам Python.")
        paths.append(f'(subpath "{path}")')
    return f"""
    (version 1)
    (deny default)
    (allow sysctl-read)
    (allow file-read* file-map-executable {" ".join(paths)})
    (allow file-read* (literal "/dev/urandom"))
    """.encode()


def isolate():
    """Закрывает системный доступ до компиляции кода, без запасного режима."""
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (65536, 65536))
    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    if sys.platform == "linux":
        if not Path("/run/csv-sandbox").is_dir():
            raise RuntimeError("Не запущена изоляция bubblewrap.")
        resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
        return
    if sys.platform != "darwin":
        raise RuntimeError("Платформа не поддерживает изоляцию.")
    library = ctypes.CDLL("/usr/lib/libsandbox.dylib")
    error = ctypes.c_char_p()
    status = library.sandbox_init(
        mac_profile(), ctypes.c_uint64(0), ctypes.byref(error),
    )
    if status:
        raise RuntimeError("Не удалось включить изоляцию macOS.")
