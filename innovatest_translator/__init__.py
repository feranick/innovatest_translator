"""innot: lets LLM-based tools run the Innovatest (Innovatest Nemesis 5100GS2), on labt (lab_translator)."""
__version__ = "2026.12.22.26"           # YYYY.MM.DD.N; the tag the same


def _installing() -> bool:
    """innot's setup is replacing this installation's files (installer/innot.nsi writes innot-installing in
    the install folder for that minute): a innot started meanwhile ends at once, before loading anything that would
    hold a file the setup is writing (phnt, 2026-12-02: the Claude app started its server again over SSH). A marker
    older than 15 minutes is a setup that did not finish: ignored. With a pip install nobody writes it."""
    import os
    import sys
    import time
    try:
        return time.time() - os.path.getmtime(os.path.join(os.path.dirname(sys.prefix), "innot-installing")) < 900
    except OSError:
        return False


if _installing():
    import sys as _sys
    if _sys.stderr:                     # None under pythonw
        _sys.stderr.write("innot is being updated on this PC: try again in a minute\n")
    raise SystemExit(75)

# innot's folders beside a portable installation (D:\innot -> D:\innot-data: the tester's C: is reset at every
# boot), set before anything reads them (dataroot.py; innot 2026.12.18.3, in place of innot-start.cmd).
from . import dataroot as _dataroot  # noqa: E402
_dataroot.apply()
