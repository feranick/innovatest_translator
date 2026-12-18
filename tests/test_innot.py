"""innot's own tests (the template's are labt's and update with it)."""
from lab_translator import winsetup as W

from innovatest_translator import winsetup


def test_impressions_found(tmp_path, monkeypatch):
    (tmp_path / winsetup.IMPRESSIONS_EXE).write_bytes(b"MZ")
    monkeypatch.setenv("INNOT_IMPRESSIONS", str(tmp_path))
    log = W.Log()
    winsetup.instrument_checks(tmp_path, log)
    assert not log.warnings


def test_impressions_missing_is_a_warning(tmp_path, monkeypatch):
    monkeypatch.delenv("INNOT_IMPRESSIONS", raising=False)
    monkeypatch.setattr(winsetup, "IMPRESSIONS_DIRS", [str(tmp_path / "nowhere")])
    log = W.Log()
    winsetup.instrument_checks(tmp_path, log)
    assert len(log.warnings) == 1 and "INNOT_IMPRESSIONS" in log.warnings[0]


# The read-only Impressions instrument (planning.md 1.3): what can be tested away from the tester.

import sys
import types

import pytest

from innovatest_translator import impressions, instrument


def test_local_off_windows_says_where_impressions_runs(monkeypatch):
    monkeypatch.setenv("INNOT_MODE", "instrument")
    monkeypatch.setattr("os.name", "posix")
    with pytest.raises(RuntimeError, match="INNOT_MODE=sim"):
        instrument.local()


def test_connect_goes_through_the_bridge_and_says_when_it_is_not_running(monkeypatch):
    monkeypatch.setenv("INNOT_MODE", "instrument")
    inst = instrument.connect()
    assert isinstance(inst, instrument.Bridged)
    st = inst.status()
    assert st["reachable"] is False and st["why"]
    with pytest.raises(NotImplementedError, match="read only"):
        inst.move(1.0, lambda: False)


def _conn(pid, status, laddr, raddr=None, type_=1):
    a = lambda t: types.SimpleNamespace(ip=t[0], port=t[1]) if t else None   # noqa: E731
    return types.SimpleNamespace(pid=pid, status=status, laddr=a(laddr), raddr=a(raddr), type=type_)


def test_network_lists_only_impressions_sockets():
    conns = [_conn(7, "LISTEN", ("0.0.0.0", 5000)), _conn(7, "NONE", ("0.0.0.0", 6000), type_=2),
             _conn(7, "ESTABLISHED", ("10.0.0.2", 51000), ("10.0.0.9", 445)), _conn(8, "LISTEN", ("0.0.0.0", 22))]
    n = impressions.network(7, conns)
    assert n["tcp_listening"] == ["0.0.0.0:5000"] and n["udp_bound"] == ["0.0.0.0:6000"]
    assert n["connections"] == [{"local": "10.0.0.2:51000", "remote": "10.0.0.9:445", "status": "ESTABLISHED"}]


class _W:
    def __init__(self, name, kids=()):
        self.element_info = types.SimpleNamespace(control_type="Button", name=name, automation_id="",
                                                  class_name="WindowsForms10.BUTTON", enabled=True)
        self.kids = list(kids)

    def children(self):
        return self.kids


def test_tree_is_limited_and_says_so():
    root = _W("main", [_W(f"b{i}", [_W("x")]) for i in range(10)])
    t = impressions.tree(root, depth=1, items=5)
    assert t["controls"] == 5 and t["complete"] is False and t["root"]["cut"] is True
    assert "children" not in t["root"]["children"][0]                  # depth 1: the grandchildren are not read
    assert "id" not in t["root"]                                       # empty values left out


def test_newest_files(tmp_path):
    (tmp_path / "Data" / "HV0.3").mkdir(parents=True)
    for i in range(12):
        (tmp_path / "Data" / "HV0.3" / f"{i}.xml").write_text("x")
    f = impressions.newest_files(tmp_path)
    assert len(f["Data"]) == impressions.NEWEST and f["Data"][0]["file"].startswith("Data")


# innot-start.cmd: the tester's PC, where only D: lasts (planning.md 0.3). Run at the PC only (UAC, a person);
# here, what it must hold.

def test_innot_start_cmd():
    from pathlib import Path
    from innovatest_translator import facility
    f = Path(__file__).resolve().parents[1] / "installer" / "bin" / "innot-start.cmd"
    raw = f.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n")                     # CRLF: cmd's labels need it
    t = raw.decode("ascii")
    for line in ('set "DATA=%INST%-data"', 'set "INNOT_HOME=%DATA%\\home"', 'set "INNOT_OUT=%DATA%\\runs"',
                 'set "INNOT_FACILITY=%DATA%\\facility"', "-m innovatest_translator.cli session",
                 "-m innovatest_translator.cli admin init", "-Verb RunAs", ":elevated", ":check"):
        assert line in t, line
    assert f'set "PORT={facility.INSTRUMENT.port}"' in t and 'localport=%PORT%' in t
    # the tester's network is Public (2026-12-17): the rule for innot's pythonw.exe on every category, earlier rules
    # for it (a block rule from a "Cancel") removed first; the local check with innot's Python (no curl.exe there)
    assert 'program="%PYW%" protocol=TCP localport=%PORT% profile=any' in t
    assert t.index('delete rule name=all dir=in program="%PYW%"') < t.index("add rule")
    assert "curl.exe" not in t and '"%PY%" -m innovatest_translator.portcheck https://' in t
    # `innot-start.cmd admin`: the admin page on D:'s facility, elevated (2026-12-17: the session's address set to
    # the IP, the PC's name not being in MIT's DNS)
    assert "'elevated-admin' -Verb RunAs" in t and ":elevatedadmin" in t
    assert t.index(":elevatedadmin") < t.index('"%PY%" -m innovatest_translator.cli admin\r\npause') < t.index(":check")
    # `innot-start.cmd address NAME-OR-IP`: labt's set_address without a browser (the tester has none registered)
    assert "'elevated-address','%~2' -Verb RunAs -Wait" in t and ":elevatedaddress" in t
    assert "A.Local(FAC).act('set_address', {'address': sys.argv[1]})" in t
    assert 'start "" "%PYW%" -m innovatest_translator.cli session' in t       # the session never elevated
    assert t.index(":elevated") > t.index('start "" "%PYW%"')                 # ...nor in the elevated part


def test_portcheck_any_status_is_an_answer():
    import http.server
    import ssl
    import threading
    from innovatest_translator import portcheck
    import subprocess, tempfile, os
    # an HTTPS server answering 403, as innot's session page does without its code
    d = tempfile.mkdtemp()
    key, crt = os.path.join(d, "k.pem"), os.path.join(d, "c.pem")
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    import datetime
    k = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
            .serial_number(1).not_valid_before(now).not_valid_after(now + datetime.timedelta(days=1)).sign(k, hashes.SHA256()))
    open(key, "wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    open(crt, "wb").write(cert.public_bytes(serialization.Encoding.PEM))

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(403); self.end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(crt, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        assert portcheck.answers(f"https://127.0.0.1:{srv.server_address[1]}/") == (True, "HTTP 403")
    finally:
        srv.shutdown()
    ok, what = portcheck.answers("https://127.0.0.1:1/", timeout=2)          # nothing listens: refused
    assert ok is False and what


def test_set_address_as_innot_start_does(tmp_path, monkeypatch):
    """innot-start.cmd address: labt's set_address on the facility, the certificate made again with it."""
    monkeypatch.setenv("INNOT_MODE", "sim")
    monkeypatch.setenv("INNOT_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("INNOT_FACILITY", str(tmp_path / "fac"))
    import os
    if os.name != "nt" and os.geteuid() != 0:
        import pytest
        pytest.skip("admin init needs root here (an elevated Administrator on Windows)")
    from lab_translator import adminpanel as A, tls
    from innovatest_translator.facility import FAC
    FAC.init(make_cert=lambda d: tls.ensure_cert(d, "innot"))
    r = A.Local(FAC).act("set_address", {"address": "10.53.0.250"})
    assert r["ok"], r
    fu = A.Local(FAC).for_users()
    assert fu["given"] == "10.53.0.250" and fu["in_cert"] is True


# Impressions' screen, compact (probes of 2026-12-18): fakes in the shapes UI Automation returned at the tester.

class _E:
    """A UI Automation element as pywinauto gives it: element_info, children(), descendants()."""

    def __init__(self, typ, cid=None, name=None, enabled=True, kids=(), title=None, cls="WindowsForms10", visible=True):
        self.element_info = types.SimpleNamespace(control_type=typ, automation_id=cid or "", name=name,
                                                  enabled=enabled, class_name=cls)
        self.kids = list(kids)
        self._title, self._cls, self._visible = title if title is not None else (name or ""), cls, visible

    def children(self):
        return self.kids

    def descendants(self):
        out = []
        for k in self.kids:
            out += [k] + k.descendants()
        return out

    def is_visible(self):
        return self._visible

    def class_name(self):
        return self._cls


def _main(with_warning: bool):
    warning = _E("Window", "WarningForm", kids=[_E("Pane", "panelBackround", kids=[
        _E("Button", "btnNo", "Cancel"), _E("Button", "btnYes", "Ok"),
        _E("Text", "labWarningMessage", "Tester starts initializing, \nkeep hands away")])])
    body = [_E("Text", "labXpos", "X:60.2965 mm"), _E("Text", "labYpos", "Y:60.7473 mm"),
            _E("Pane", "labD1", kids=[_E("Text", "label", "D1:")]), _E("Pane", "labD2", kids=[_E("Text", "label", "D2:")]),
            _E("Button", "btnStartTest", enabled=not with_warning)]
    return _E("Window", "MainForm", "IMPRESSIONS", kids=([warning] if with_warning else []) + body)


def test_read_window_texts_controls_and_the_dialog_inside():
    r = impressions.read_window(_main(with_warning=True))
    assert r["id"] == "MainForm" and r["complete"] is True
    assert r["texts"]["labXpos"] == "X:60.2965 mm"
    assert r["texts"]["labWarningMessage"] == "Tester starts initializing, keep hands away"     # spaces folded
    assert r["texts"]["label"] == "D1:" and r["texts"]["labD2.label"] == "D2:"                  # same id, its parent
    assert "Button btnStartTest (disabled)" in r["controls"] and "Button btnYes 'Ok'" in r["controls"]
    assert r["dialogs"] == ["WarningForm: Tester starts initializing, keep hands away"]
    assert impressions.read_window(_main(with_warning=False))["dialogs"] == []


def test_screen_finds_the_login_window_and_skips_the_splash(monkeypatch):
    login = _E("Window", "LoginForm", "Login", kids=[_E("Text", "labLogin", "LOGIN"), _E("Text", "labUsername", "Username")])
    splash = _E("Pane", None, None, cls="SplashWindow")
    hidden = _E("Window", "Hidden", "x", visible=False)
    fake = types.ModuleType("pywinauto")
    fake.Desktop = lambda backend: types.SimpleNamespace(windows=lambda process: [login, splash, _main(False), hidden])
    monkeypatch.setitem(sys.modules, "pywinauto", fake)
    sc = impressions.screen(1800)
    assert set(sc["windows"]) == {"LoginForm", "MainForm"}
    assert sc["dialogs"] == ["LoginForm: LOGIN / Username"]
    assert impressions.dialogs(1800) == ["LoginForm: LOGIN / Username"]


def test_before_and_after_ignore_only_what_changes_by_itself():
    from lab_translator import statecompare
    vol = instrument.Bridged.VOLATILE
    assert vol == instrument.Impressions.VOLATILE                        # the runner compares through Bridged
    a = {"time": 1, "pid": 4712, "screen": {"MainForm": {"labYpos": "Y:60.7473 mm", "labCurrentUser": "Operator: A"}},
         "files": {"Data": [1]}, "network": {"tcp_listening": ["0.0.0.0:3000"], "connections": []}}
    b = {"time": 2, "pid": 1800, "screen": {"MainForm": {"labYpos": "Y:60.7474 mm", "labCurrentUser": "Operator: A"}},
         "files": {"Data": [2]}, "network": {"tcp_listening": ["0.0.0.0:3000"], "connections": [1]}}
    assert statecompare.changes(a, b, ignore=vol) == {}
    b["screen"]["MainForm"]["labCurrentUser"] = "Operator: B"
    b["network"]["tcp_listening"] = []
    assert set(statecompare.changes(a, b, ignore=vol)) == {"screen.MainForm.labCurrentUser", "network.tcp_listening"}


def test_dialogs_through_the_bridge_fail_closed(monkeypatch):
    monkeypatch.setenv("INNOT_MODE", "instrument")
    d = instrument.connect().dialogs()                     # no bridge runs here: the read fails
    assert len(d) == 1 and "could not be read" in d[0]
