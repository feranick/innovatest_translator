"""winsetup.py: what the Windows installer does beyond copying files (installer/innot.nsi calls it).

The installer puts a private Python (python.org's embeddable build, every dependency already in its
Lib/site-packages, tkinter added) in <install>/python and the launchers in <install>/bin, for every account
(C:\\Program Files\\innot). Then it runs, with that Python:

  python -m innovatest_translator.winsetup install [--path] [--compile]
  python -m innovatest_translator.winsetup uninstall
  python -m innovatest_translator.winsetup check        every import the installed commands need, logged (no change)

install:   every package imports, the MCP server loads ("the MCP server loads": the release workflow looks for it in
           install.log), tkinter works (labt's session window), the instrument's own checks; precompiles (--compile);
           <install>/bin on the machine's PATH (--path: every account, and SSH logins); <install>/connect.txt: how
           the Claude app on another computer starts innot-mcp here over SSH.
uninstall: removes the PATH entry. Each account's profile and results (~\\innot, ~\\innot_runs) and the facility
           folder (C:\\ProgramData\\innot) are kept.
Exit codes: 0 done, 1 failed, 2 done with warnings (the installer then says so).

`innot connect` (cli.py): the same entry for this account, printed and written to ~\\innot\\connect.txt.
The common steps are labt's (lab_translator.winsetup); the instrument's own are `instrument_checks`.
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

from lab_translator import winsetup as W

MODULES = ["lab_translator", "innovatest_translator", "mcp", "cryptography", "segno", "psutil", "filelock"]
WINDOWS_MODULES = ["pywinauto", "comtypes", "win32api", "win32gui", "win32process", "win32ui", "PIL.ImageGrab"]   # Impressions' windows (the bridge), its file version, pictures
NEEDS = ("The session window must be open at the PC, in the desktop session where Impressions runs: it runs the "
         "bridge (Start > innot > innot session, or `innot bridge start` over SSH).")  # TEMPLATE: what runs first


def check(log: W.Log | None = None) -> bool:
    log = log or W.Log()
    ok = W.check_imports(MODULES + (WINDOWS_MODULES if os.name == "nt" else []), log,
                         also=["innovatest_translator.mcp_server"])
    if ok:
        log("the MCP server loads")
    return ok


IMPRESSIONS_EXE = "hardnessTester.exe"       # Impressions 4's program (planning.md 1.0)
IMPRESSIONS_DIRS = [r"D:\Impressions", r"C:\Impressions", r"C:\Program Files\Impressions",
                    r"C:\Program Files (x86)\Impressions"]   # D:\Impressions on this tester (its debug.txt)


def find_impressions(dirs: list[str] | None = None) -> Path | None:
    """Impressions' program: INNOT_IMPRESSIONS (its folder) first, then the usual folders."""
    env = os.environ.get("INNOT_IMPRESSIONS")
    for d in ([env] if env else []) + (IMPRESSIONS_DIRS if dirs is None else dirs):
        exe = Path(d) / IMPRESSIONS_EXE
        if exe.is_file():
            return exe
    return None


def _file_version(exe: Path) -> str | None:
    try:
        import win32api
        info = win32api.GetFileVersionInfo(str(exe), "\\")
        ms, ls = info["FileVersionMS"], info["FileVersionLS"]
        return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
    except Exception:                                    # not Windows, or no version resource
        return None


def instrument_checks(install_dir: Path, log: W.Log) -> None:
    """The Innovatest's own checks at install time: Impressions where innot expects it. A missing piece is a warning
    (log.warn: the installer finishes and says so), never a failure: innot still runs on the simulator."""
    exe = find_impressions()
    if exe is None:
        log.warn(f"Impressions ({IMPRESSIONS_EXE}) not found in {', '.join(IMPRESSIONS_DIRS)}: innot runs on the "
                 "simulator only; set INNOT_IMPRESSIONS to its folder if it is elsewhere")
        return
    v = _file_version(exe)
    log(f"Impressions: {exe}" + (f" (version {v})" if v else ""))


def connect_text(python: Path, on_path: bool, target: str | None = None) -> str:
    entry = W.connect_entry("innot", "innovatest_translator", python, on_path, target)
    return W.connect_text("innot", "innovatest_translator", entry, python, on_path, needs=NEEDS)


def install(python: Path, bindir: Path, on_path: bool, compile_: bool, log: W.Log) -> int:
    from . import __version__
    log(f"innot {__version__}: Python {sys.version.split()[0]} at {python}")
    if not check(log):
        log("the installed packages do not load: the installation is incomplete")
        return 1
    W.check_tk(log, without="go-aheads are then `innot confirm` at the PC")
    instrument_checks(bindir.parent, log)
    if compile_:
        W.precompile(python, log)
    if on_path and not W.add_to_path(bindir, machine=True, log=log) and log.warnings:
        log("PATH: use the Start menu's 'innot PowerShell' meanwhile")
    W.write_connect(bindir.parent, connect_text(W.console_python(python), on_path), log)
    return 2 if log.warnings else 0


def uninstall(bindir: Path, log: W.Log) -> int:
    W.remove_from_path(bindir, machine=True, log=log)
    log("kept: each account's profile and results (~\\innot, ~\\innot_runs) and the facility folder; an account "
        "that ran `innot bridge at-logon` keeps its scheduled task 'innot session' until `innot bridge stop`; "
        "remove the 'innot' entry from the Claude app on the other computer yourself")
    return 2 if log.warnings else 0


def connect(user: str | None = None, host: str | None = None, on_path: bool | None = None) -> str:
    """`innot connect`: the entry and its check, printed by the CLI and written to ~/innot/connect.txt.
    on_path None: `innot-mcp` when this is the installed setup and its bin is on the PATH (as the installer's
    connect.txt), else this Python's full path (a pip install); True or False to choose (labt 2026.12.16.1)."""
    from . import config
    if on_path is None:
        on_path = W.installed_on_path("innot")
    target = f"{user or getpass.getuser()}@{host or W.this_host()}"
    text = connect_text(W.console_python(sys.executable), on_path, target)
    W.write_connect(config.home(), text, W.Log())
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="winsetup", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("action", choices=["install", "uninstall", "check"])
    ap.add_argument("--path", action="store_true", help="add the launchers' folder to the machine's PATH")
    ap.add_argument("--compile", action="store_true", help="precompile the packages")
    ap.add_argument("--python", help="the Python innot runs with (default: this one)")
    ap.add_argument("--bin", help="the launchers' folder (default: <python>/../bin)")
    a = ap.parse_args(argv)
    python = Path(a.python or sys.executable).resolve()
    bindir = Path(a.bin).resolve() if a.bin else python.parent.parent / "bin"
    if a.action == "check":
        log = W.Log()
        return W.exit_code(check(log), log)
    log = W.Log(python.parent.parent / "install.log")
    if os.name != "nt":
        log("winsetup install/uninstall are for Windows")
        return 1
    return install(python, bindir, a.path, a.compile, log) if a.action == "install" else uninstall(bindir, log)


if __name__ == "__main__":
    sys.exit(main())
