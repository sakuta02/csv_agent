import shutil
import sys
import sysconfig
from pathlib import Path


def linux_command(command: list[str]) -> list[str]:
    """Монтирует в отдельное пространство только Python и код пакета."""
    binary = shutil.which("bwrap")
    if not binary:
        raise RuntimeError("Установите bubblewrap для запуска кода pandas.")
    args = [
        binary, "--unshare-all", "--die-with-parent", "--new-session",
        "--cap-drop", "ALL", "--dev", "/dev", "--proc", "/proc",
        "--tmpfs", "/tmp", "--dir", "/run/csv-sandbox", "--chdir", "/tmp",
    ]
    paths = [
        "/usr", "/lib", "/lib64", "/etc/ld.so.cache", "/etc/localtime",
        sys.base_prefix, sysconfig.get_path("purelib"),
        sysconfig.get_path("platlib"), str(Path(sys.prefix) / "bin"),
        str(Path(sys.prefix) / "pyvenv.cfg"),
        str(Path(__file__).resolve().parents[1]),
    ]
    for path in dict.fromkeys(paths):
        if Path(path).exists() and path != "/":
            args.extend(["--ro-bind", path, path])
    return [*args, "--", *command]
