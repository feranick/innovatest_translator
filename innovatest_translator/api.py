"""api.py: one function per tool; the CLI and the MCP server are thin layers over these."""
from __future__ import annotations

import os
import platform
import threading
import time

from lab_translator import goahead, reporting
from lab_translator import requests as R
from lab_translator.facility import current_user
from lab_translator.lock import InstrumentLock
from lab_translator.requests import RequestStore

from . import __version__, config, profile, studies as S          # never instrument here: imported where used,
#                                         so innot-mcp and the session window start light (ftirt .7, instront)

STORE = RequestStore(config.out_dir, tool="innot", version=__version__)


def _fac():
    from .facility import FAC
    return FAC


def _labt() -> str:
    from lab_translator import __version__ as v
    return v


def status() -> dict:
    prof = profile.load()
    return {"innot": __version__, "labt": _labt(), "python": platform.python_version(),
            "settings": config.settings(), "profile_reviewed": bool(prof.get("reviewed")),
            "facility": _fac().status()}


def study_format(kind: str | None = None) -> dict:
    fr = _fac().for_request({})                             # a facility user's: the account's limits & allowed kinds
    prof = fr["profile"]
    allowed = (fr.get("effective") or {}).get("kinds") if fr.get("mode") == "user" else None
    if allowed is not None:
        allowed = [k for k in allowed if k not in S.ADMIN_KINDS]       # the admin's kinds are never a user's
    fmt = S.describe(kind=kind, allowed_kinds=allowed)
    avail = fmt.get("all_kinds", fmt["kinds"])
    go_ahead = [k for k in S.GO_AHEAD_KINDS if k in avail]
    return {"format": fmt, "limits": prof["limits"],
            "go_ahead_kinds": go_ahead, "status": status()}


def instrument() -> dict:
    try:
        from . import instrument as I
        inst = I.connect()
        st = inst.status()
        dialogs = [] if isinstance(st, dict) and st.get("reachable") is False else inst.dialogs()
    except Exception as ex:  # noqa: BLE001
        return {"ok": False, "errors": [str(ex)]}
    holder = InstrumentLock(config.lock_path()).holder()
    out = {"ok": True, "instrument": st, "busy_with": (holder or {}).get("request")}
    # the instrument's own warnings first (they also stay in `instrument`), then the dialogs': an operator reads the
    # top level (instront 2026.12.14.1: a Bluehill prompt's warning was only under `instrument`, and went unseen)
    warnings = [str(w) for w in ((st or {}).get("warnings") or [] if isinstance(st, dict) else [])]
    warnings += [f"Impressions shows {d!r}: nothing that changes the Innovatest runs until it is closed at the PC"
                 for d in dialogs or []]
    if warnings:
        out["warnings"] = warnings
    out["reporting"] = reporting.note(getattr(S, "REPORTING", ""))   # each value by itself (labt 2026.12.16.1)
    return out


def checked(studies, order=None) -> tuple[dict, list, dict]:
    """(validation, every error, the facility's view): the studies against the profile with this account's limits
    (a facility user's: the policy's, its refusals in the policy's words; single and admin: the profile's)."""
    fac = _fac()
    fr = fac.for_request(studies if isinstance(studies, dict) else {})
    v = S.validate(studies, fr["profile"], order)
    errors = (list(fr["errors"]) + [f"{n}: {e}" for n, es in fr["study_errors"].items() for e in es]
              + [e for r in v["studies"].values() for e in r["errors"]] + v["errors"])
    if fr["mode"] == "user" and errors:
        errors = fac.user_errors(errors, fr["user"], fr["profile"])
    return v, errors, fr


def validate_request(studies, order=None) -> dict:
    v, errors, fr = checked(studies, order)
    return {**v, "ok": not errors, "errors": errors, **({"access": fr["mode"]} if fr["mode"] != "single" else {})}


def _session_errors(fr: dict, v: dict) -> list:
    """Facility rules beyond the studies: an admin's requests wait while another account has a session; a session's
    requests end within it unless the account may run unsupervised."""
    if fr["mode"] == "single":
        return []
    from lab_translator import sessions
    from . import facility
    other = facility.other_session()
    if other and fr["mode"] == "admin":
        return [f"{other.get('display') or other.get('user')} has a session on the Innovatest (until {other.get('until')}):"
                " end it from the admin page (innot admin) first, or wait for it to end"]
    s = sessions.active()
    if s is not None and not s.ended:
        why = s.check_request(float(v.get("minutes") or 0))
        if why:
            return [why]
    return []


def run_studies(studies, wait_s: float = 40, by: str = "chat", inline: bool = False, order=None) -> dict:
    """Validate, write the request folder, start its runner; return within wait_s with the progress so far. order:
    the studies' names in the order they run (else the order they came in)."""
    v, errors, fr = checked(studies, order)
    if errors:
        return {"ok": False, "started": False, "errors": errors, "validation": v}
    errors = _session_errors(fr, v)
    if errors:
        return {"ok": False, "started": False, "errors": errors}
    held = InstrumentLock(config.lock_path()).holder()
    if held:
        return {"ok": False, "started": False,
                "errors": [f"the Innovatest is busy with request {held.get('request')}: wait, or cancel it"]}
    from lab_translator import sessions
    s = sessions.active()
    s = s if s is not None and not s.ended else None
    policy = _fac().policy_for_request() if fr["mode"] == "user" else None
    f = STORE.create(studies, v["order"], by, policy=policy, access=fr["mode"],
                     session={"id": s.id, "started_at": s.started, "user": s.user} if s else None,
                     extra={"mode": config.mode()})
    req_id = R.request(f)["id"]
    if s is not None:
        s.note_request(req_id)
    from . import runner
    if inline:          # tests: the runner in a thread of this process
        threading.Thread(target=runner.run, args=(f,), daemon=True).start()
        how = "in this process (inline)"
    else:
        how = runner.spawn(f)
    return {"ok": True, "started": True, "request": req_id, "runner": how, **study_status(req_id, wait_s=wait_s)}


def _answer_in(f) -> list:
    op = profile.load()["operator"]
    from .facility import session_window_open
    return [w for w in ("the session window at the PC" if session_window_open() else None,
                        f"innot confirm {R.request(f)['id']} yes|no (at the PC)",
                        "the chat (confirm, with the person's own answer)" if op.get("chat_answers") else None) if w]


def study_status(request: str, wait_s: float = 0) -> dict:
    """Results or progress; waits up to wait_s (<= 50) for the request to end or to ask its go-ahead."""
    f = STORE.find(request)
    if not f:
        return {"ok": False, "errors": [f"request {request!r} not found (jobs lists them)"]}
    end = time.monotonic() + min(float(wait_s or 0), 50)       # a duration: monotonic (Windows' time sync)
    while True:
        st, q = R.state(f), goahead.pending(f)
        if st.get("state") in R.FINISHED or q or time.monotonic() >= end:
            break
        time.sleep(0.2)
    rq = R.request(f)
    out = {"ok": True, "request": rq["id"], **{k: st.get(k) for k in (
        "state", "stage", "study", "study_index", "studies", "error")}}
    if st.get("state") not in R.FINISHED and st.get("state") != "queued" and not R.runner_alive(f):
        out["warning"] = "the runner stopped answering (no heartbeat): it may have ended without writing its end"
    if q:
        out["awaiting_confirmation"] = {"question_id": q["id"], "question": q["text"], "answer_in": _answer_in(f)}
    if st.get("state") in R.FINISHED:
        out.update({k: st.get(k) for k in ("restored", "go_ahead", "stopped_from", "seconds")})
        if st.get("left_changed"):                  # what still differs from before the request, whoever changed it
            out["left_changed"] = st["left_changed"]
            out["warning"] = st.get("left_changed_said")
        out["results"] = {n: res for n in rq.get("order", []) if (res := R.result(f, n))}
    out["reporting"] = reporting.note(getattr(S, "REPORTING", ""))   # each value by itself (labt 2026.12.16.1)
    return out


def confirm(request: str, answer: str, question_id: str | None = None, by: str = "chat") -> dict:
    """The person's own answer to the go-ahead. From the chat only when the profile allows it (operator.chat_answers),
    and on a facility PC only for this account's own request."""
    f = STORE.find(request)
    if not f:
        return {"ok": False, "errors": [f"request {request!r} not found"]}
    if by == "chat":
        why = goahead.chat_refusal(bool(profile.load()["operator"].get("chat_answers")), R.request(f).get("user"),
                                   current_user(), config.facility_active())
        if why:
            return {"ok": False, "errors": [why]}
    return goahead.answer(f, question_id, answer, by)


def cancel(request: str, by: str = "chat") -> dict:
    """STOP: the runner stops at once (between and inside studies), puts the set-up back and keeps what is done."""
    f = STORE.find(request)
    if not f:
        return {"ok": False, "errors": [f"request {request!r} not found"]}
    if R.finished(f):
        return {"ok": True, "note": "the request had already ended", "state": R.state(f).get("state")}
    return {"ok": True, "stop": R.cancel(f, by)}


def get_file(request: str, path: str) -> dict:
    """A file of a request's results, whole, as text: a plot page (.html, the plot_file a result names), a .csv or a
    .json, at most labt's OUTPUT_MAX_BYTES; only from that request's own folder, and on a facility PC only this
    account's own request (labt 2026.12.17.3)."""
    f = STORE.find(request)
    try:
        ours = f is not None and f.resolve().parent == STORE.out_dir().resolve()
    except OSError:
        ours = False
    if not ours:
        return {"ok": False, "errors": [f"request {request!r} not found (jobs lists them)"]}
    if config.facility_active() and str(R.request(f).get("user") or "").lower() != str(current_user() or "").lower():
        return {"ok": False, "errors": [f"request {request} is another account's: only your own requests' files"]}
    return R.read_output(f, path)


def get_image(request: str, path: str) -> dict:
    """A PNG of a request's own folder (a `read` or `hardness_test` result's pictures): its path for the MCP server to
    send as an image. The same checks as get_file: that request's folder only, on a facility PC this account's own."""
    f = STORE.find(request)
    try:
        ours = f is not None and f.resolve().parent == STORE.out_dir().resolve()
    except OSError:
        ours = False
    if not ours:
        return {"ok": False, "errors": [f"request {request!r} not found (jobs lists them)"]}
    if config.facility_active() and str(R.request(f).get("user") or "").lower() != str(current_user() or "").lower():
        return {"ok": False, "errors": [f"request {request} is another account's: only your own requests' pictures"]}
    from pathlib import Path
    try:
        base = f.resolve(strict=True)
        p = Path(str(path or ""))
        p = (p if p.is_absolute() else f / p).resolve(strict=True)
        p.relative_to(base)
    except (OSError, ValueError, RuntimeError):
        return {"ok": False, "errors": [f"no picture {str(path)!r} in request {request}'s folder"]}
    if p.suffix.lower() != ".png" or not p.is_file():
        return {"ok": False, "errors": [f"{path}: only the request's .png pictures"]}
    return chat_size(p)


IMAGE_MAX_PX = 1600             # a picture's longest side in the chat (the audit, 2026-12-18: full-size PNGs unbounded)
IMAGE_MAX_BYTES = 1_500_000


def chat_size(p) -> dict:
    """The picture as the chat gets it: as it is when small, else a copy scaled down to fit IMAGE_MAX_PX and
    IMAGE_MAX_BYTES (<name>.chat.png beside it, reused while fresh; the full-size file stays on the PC in `full`)."""
    from pathlib import Path
    p = Path(p)
    st = p.stat()
    try:
        from PIL import Image
    except ImportError:
        if st.st_size > IMAGE_MAX_BYTES:
            return {"ok": False, "errors": [f"{p.name} is {st.st_size} bytes, over the {IMAGE_MAX_BYTES} a chat "
                                            "is given: open it on the instrument PC"]}
        return {"ok": True, "path": str(p)}
    try:
        im = Image.open(p)
    except Exception:  # noqa: BLE001  (not a picture Pillow reads: given as it is when small)
        if st.st_size > IMAGE_MAX_BYTES:
            return {"ok": False, "errors": [f"{p.name}: not a picture innot can scale, and over {IMAGE_MAX_BYTES} bytes"]}
        return {"ok": True, "path": str(p)}
    with im:
        if max(im.size) <= IMAGE_MAX_PX and st.st_size <= IMAGE_MAX_BYTES:
            return {"ok": True, "path": str(p), "size": list(im.size)}
        out = p.with_name(p.stem + ".chat.png")
        try:
            ost = out.stat()
            if ost.st_mtime_ns >= st.st_mtime_ns and ost.st_size <= IMAGE_MAX_BYTES:
                with Image.open(out) as cached:
                    if max(cached.size) <= IMAGE_MAX_PX:
                        return {"ok": True, "path": str(out), "size": list(cached.size),
                                "full": str(p), "full_size": list(im.size)}
        except Exception:  # noqa: BLE001
            pass
        try:
            im.load()
            rgb = im.convert("RGB")
        except Exception:  # noqa: BLE001  (truncated/corrupt picture: given as it is when small)
            if st.st_size > IMAGE_MAX_BYTES:
                return {"ok": False, "errors": [f"{p.name}: not a picture innot can scale, and over {IMAGE_MAX_BYTES} bytes"]}
            return {"ok": True, "path": str(p)}
        tmp = p.with_name(f"{p.stem}.chat.{os.getpid()}.{threading.get_ident()}.tmp.png")
        side = min(max(im.size), IMAGE_MAX_PX)
        try:
            while True:
                small = rgb.copy()
                small.thumbnail((side, side))
                small.save(tmp, "PNG", optimize=True)
                if tmp.stat().st_size <= IMAGE_MAX_BYTES or side <= 320:
                    break
                side = max(320, int(side * 0.75))
            if tmp.stat().st_size > IMAGE_MAX_BYTES:
                tmp.unlink(missing_ok=True)
                return {"ok": False, "errors": [f"{p.name}: still over {IMAGE_MAX_BYTES} bytes after scaling to "
                                                f"{small.size[0]}x{small.size[1]}: open it on the instrument PC"]}
            tmp.replace(out)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
        return {"ok": True, "path": str(out), "size": list(small.size), "full": str(p), "full_size": list(im.size)}


def jobs(n: int = 10) -> dict:
    rows = []
    for f in STORE.recent(n):
        st, rq = R.state(f), R.request(f)
        rows.append({"request": rq.get("id"), "state": st.get("state"), "by": rq.get("by"), "user": rq.get("user"),
                     "studies": rq.get("order"), "created": rq.get("created")})
    return {"ok": True, "holder": InstrumentLock(config.lock_path()).holder(), "requests": rows}
