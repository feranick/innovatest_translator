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
import time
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
        (tmp_path / "Data" / "HV0.3" / f"{i}.xml").write_text("x", encoding="utf-8")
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
    assert 'program="%PY%" protocol=TCP localport=%PORT% profile=any' in t
    assert t.index('delete rule name=all dir=in program="%PYW%"') < t.index("add rule")
    assert t.index('delete rule name=all dir=in program="%PY%"') < t.index("add rule")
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
    import os, tempfile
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

    class Server(http.server.HTTPServer):                 # no reverse DNS of 127.0.0.1 (macOS: 35 s in getfqdn)
        def server_bind(self):
            import socketserver
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = "127.0.0.1", self.server_address[1]
    srv = Server(("127.0.0.1", 0), H)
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

    def value(self, v):                       # a check box's tick (0/1), an option's selection, a field's text
        if self.element_info.control_type == "CheckBox":
            self.iface_toggle = types.SimpleNamespace(CurrentToggleState=v)
        elif self.element_info.control_type == "RadioButton":
            self.iface_selection_item = types.SimpleNamespace(CurrentIsSelected=v)
        else:
            self.iface_value = types.SimpleNamespace(CurrentValue=v)
        return self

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


class _NoUIA:
    """Stub UIA returning nothing so pywinauto tests cannot collide with a real Windows process PID."""

    def windows(self, pid, skip_classes=()):
        return []

    def find_many(self, pid, specs, skip_classes=()):
        return {cid: None for cid, _ in specs}

    def dialog_windows(self, pid, main_id=impressions.MAIN, skip_classes=()):
        return None


def test_screen_finds_the_login_window_and_skips_the_splash(monkeypatch):
    from innovatest_translator import uia
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: _NoUIA()))
    login = _E("Window", "LoginForm", "Login", kids=[_E("Text", "labLogin", "LOGIN"), _E("Text", "labUsername", "Username")])
    splash = _E("Pane", None, None, cls="SplashWindow")
    hidden = _E("Window", "Hidden", "x", visible=False)
    fake = types.ModuleType("pywinauto")
    fake.Desktop = lambda backend: types.SimpleNamespace(windows=lambda process: [login, splash, _main(False), hidden])
    monkeypatch.setitem(sys.modules, "pywinauto", fake)
    sc = impressions.screen(1800)
    assert set(sc["windows"]) == {"LoginForm", "MainForm"}
    assert sc["dialogs"] == ["LoginForm: LOGIN"]                               # its heading
    assert impressions.dialogs(1800) == ["LoginForm: LOGIN"]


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
    # the controls' list carries readouts in names (panelMetalloscopeButton 'Z:19.3953 mm', 2026-12-18): not compared;
    # a setting (values), what can be used (disabled) and the dialogs are
    a.update(controls={"MainForm": ["Pane panelMetalloscopeButton 'Z:19.3953  mm'"]}, values={"MainForm": {"x": True}},
             disabled={"MainForm": ["btnMeasure"]}, dialogs=[])
    b.update(controls={"MainForm": ["Pane panelMetalloscopeButton 'Z:19.3954  mm'"]}, values={"MainForm": {"x": True}},
             disabled={"MainForm": ["btnMeasure"]}, dialogs=[])
    b["screen"]["MainForm"]["labCurrentUser"] = "Operator: A"
    b["network"]["tcp_listening"] = ["0.0.0.0:3000"]
    assert statecompare.changes(a, b, ignore=vol) == {}
    b.update(values={"MainForm": {"x": False}}, disabled={"MainForm": []}, dialogs=["HelpMenu: Manual / Service"])
    assert set(statecompare.changes(a, b, ignore=vol)) == {"values.MainForm.x", "disabled.MainForm", "dialogs"}


def test_dialogs_through_the_bridge_fail_closed(monkeypatch):
    monkeypatch.setenv("INNOT_MODE", "instrument")
    d = instrument.connect().dialogs()                     # no bridge runs here: the read fails
    assert len(d) == 1 and "could not be read" in d[0]


def _settings_dialog():
    """SettingsDlg inside MainForm, its Units tab shown (probe 20261218_125733)."""
    field = lambda fid, v: _E("Pane", fid, kids=[_E("Pane", "panelBackground", kids=[      # noqa: E731
        _E("Button", "btnDown"), _E("Button", "btnUp"), _E("Pane", "tbValue", kids=[
            _E("Pane", "tbValue_panelBackground", kids=[_E("Edit", "tbValue_textbox").value(v)])])])])
    page = _E("Pane", "tabPageUnits", "Units", kids=[
        _E("Group", "groupBoxUnits", "Units", kids=[_E("RadioButton", "btnInches", "Inches").value(False),
                                                    _E("RadioButton", "btnMillimeters", "Millimetres").value(True)]),
        _E("CheckBox", "btnSampleBased", "Sample based").value(0), field("numericUpDownDelay", "250"),
        _E("Pane", "txtArchivePath", kids=[_E("Pane", "txtArchivePath_panelBackground", kids=[
            _E("Edit", "txtArchivePath_textbox").value("D:\\Impressions\\Archive")])]),
        _E("Text", "label3", "% RH")])
    return _E("Window", "SettingsDlg", kids=[_E("Pane", "tabControlSettings", "SYSTEM SETTINGS", kids=[page]),
                                             _E("Button", "btnCancel", "Cancel"), _E("Button", "btnOK", "Ok"),
                                             _E("Text", "labSystemSettings", "SYSTEM SETTINGS")])


def test_settings_values_and_a_short_dialog_name():
    main = _E("Window", "MainForm", "IMPRESSIONS", enabled=False,
              kids=[_settings_dialog(), _E("Button", "btnMeasure", "Measure", enabled=False),
                    _E("CheckBox", "textBoxPassword").value(1), _E("Edit", "textBoxPassword_textbox").value("secret")])
    r = impressions.read_window(main)
    assert r["dialogs"] == ["SettingsDlg: SYSTEM SETTINGS / Units"]              # heading and tab; not '% RH'
    v = r["values"]
    assert v["btnInches"] is False and v["btnMillimeters"] is True and v["btnSampleBased"] is False
    assert v["numericUpDownDelay"] == "250"                                     # the field's id, not tbValue's
    assert v["txtArchivePath"] == "D:\\Impressions\\Archive"
    assert "textBoxPassword_textbox" not in v and "secret" not in str(r)       # a password field is never read
    assert "btnMeasure" in r["disabled"] and "MainForm" not in r["disabled"]


def test_popup_menus_are_dialogs_and_shadows_are_not(monkeypatch):
    from innovatest_translator import uia
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: _NoUIA()))
    shadow = _E("Pane", None, None)                                             # a menu's shadow: one empty Pane
    behind = _E("Window", None, None, enabled=False)                            # the disabled one behind a dialog
    helpmenu = _E("Pane", None, None, kids=[_E("Pane", "HelpMenu", kids=[_E("Pane", "panelBackground", kids=[
        _E("Button", "btnManual", "Manual"), _E("Button", "btnService", "Service", enabled=False)])])])
    conv = _E("Pane", None, None, kids=[_E("Pane", "ConversionMenu", kids=[
        _E("Button", f"btnConversion{i}") for i in range(1, 6)])])
    dwell = _E("Pane", None, None, kids=[_E("Pane", "DwellTime", kids=[_E("Pane", "nudDwellTime", kids=[
        _E("Pane", "panelBackground"), _E("Pane", "tbValue", kids=[_E("Pane", "tbValue_panelBackground", kids=[
            _E("Edit", "tbValue_textbox").value("4")])])])])])
    wins = [shadow, helpmenu, behind, conv, dwell, _main(False)]
    fake = types.ModuleType("pywinauto")
    fake.Desktop = lambda backend: types.SimpleNamespace(windows=lambda process: wins)
    monkeypatch.setitem(sys.modules, "pywinauto", fake)
    sc = impressions.screen(2036)
    assert set(sc["windows"]) == {"HelpMenu", "ConversionMenu", "DwellTime", "MainForm"}
    assert sc["dialogs"] == ["HelpMenu: Manual / Service", "ConversionMenu", "DwellTime"]
    assert sc["windows"]["DwellTime"]["values"] == {"nudDwellTime": "4"}
    wins[:] = [shadow, behind, _main(False)]
    assert impressions.dialogs(2036) == []


def test_dialog_names_stay_short():
    n = impressions._dialog_name("SettingsDlg", None, [], [], [f"word {i}" for i in range(16)], [])
    assert n == "SettingsDlg: word 0 / word 1 / word 2 / ..."
    n = impressions._dialog_name("X", None, ["A" * 200], [], [], [])
    assert len(n) <= impressions.NAME_CHARS + 3 and n.endswith("...")
    assert not impressions._heading("% RH") and not impressions._heading("5100G2AA122300212")
    assert impressions._heading("SYSTEM SETTINGS") and impressions._heading("NEMESIS 5100G2/A")


# 2026.12.18.3: no start script. The folders beside a portable installation, the firewall rule at the session's start.

def _install(tmp_path, where="D"):
    inst = tmp_path / where / "innot"
    (inst / "python").mkdir(parents=True)
    (inst / "bin").mkdir()
    return inst


def test_folders_beside_a_portable_installation(tmp_path, monkeypatch):
    from innovatest_translator import dataroot
    inst = _install(tmp_path)
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "Program Files"))
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.delenv("ProgramW6432", raising=False)
    kept = tmp_path / "kept"
    env = {"INNOT_OUT": str(kept)}
    done = dataroot.apply(str(inst / "python"), env)
    data = tmp_path / "D" / "innot-data"
    assert env == {"INNOT_HOME": str(data / "home"), "INNOT_OUT": str(kept), "INNOT_FACILITY": str(data / "facility")}
    assert set(done) == {"INNOT_HOME", "INNOT_FACILITY"}                        # a variable already set wins
    assert (data / "home").is_dir() and not (data / "facility").exists()     # the facility: admin init's
    pf = _install(tmp_path / "Program Files", where=".")
    assert dataroot.apply(str(pf / "python"), {}) == {}                         # Program Files: the usual folders
    assert dataroot.apply(str(tmp_path / "venv"), {}) == {}                     # a venv, a pip install
    assert dataroot.data_folder(inst).name == "innot-data"
    blocked = tmp_path / "file"                             # a folder that cannot be made: the others still set
    blocked.write_text("x", encoding="utf-8")
    env = {"INNOT_OUT": str(blocked / "runs")}
    dataroot.apply(str(inst / "python"), env)
    assert env["INNOT_HOME"] == str(data / "home") and env["INNOT_FACILITY"] == str(data / "facility")


def test_the_session_asks_for_labts_rules(monkeypatch):
    from lab_translator import tls
    from innovatest_translator import facility, firewall
    assert firewall.port() == facility.INSTRUMENT.port
    progs = [r"D:\\innot\\python\\pythonw.exe", r"D:\\innot\\python\\python.exe"]
    assert firewall.commands(progs) == tls.firewall_commands("innot session", facility.INSTRUMENT.port, progs)
    c = firewall.commands(progs)
    assert c[0].startswith("netsh advfirewall firewall delete rule name=all dir=in program=")
    assert c[-1].endswith(f"localport={facility.INSTRUMENT.port} profile=any")
    # labt's words decide: a block rule, or a rule not covering this PC's network, is a reason to ask
    monkeypatch.setattr(tls, "firewall_status", lambda *a: {"rule": True, "profiles": ["Domain", "Private"],
                                                           "current": ["Public"], "covers": False, "blocked": []})
    assert "Public" in firewall.problem(progs, 8933)
    monkeypatch.setattr(tls, "firewall_status", lambda *a: {"rule": True, "profiles": ["Public"],
                                                           "current": ["Public"], "covers": True, "blocked": []})
    assert firewall.problem(progs, 8933) == ""
    assert firewall.ensure()["asked"] is False      # here: not Windows, not a portable installation: nothing asked


def test_session_start_calls_the_firewall_step_and_the_package_sets_the_folders():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    s = (root / "innovatest_translator" / "session.py").read_text(encoding="utf-8")
    assert s.index("firewall.ensure()") < s.index("startlog.begin(fw)") < s.index("if config.facility_active()")
    i = (root / "innovatest_translator" / "__init__.py").read_text(encoding="utf-8")
    assert i.index("raise SystemExit(75)") < i.index("_dataroot.apply()")
    nsi = (root / "installer" / "innot.nsi").read_text(encoding="utf-8")
    assert 'CreateShortcut "$INSTDIR\\innot session.lnk"' in nsi and 'Delete "$INSTDIR\\innot session.lnk"' in nsi
    assert 'CreateShortcut "$3innot session.lnk"' in nsi and 'Delete "$3innot session.lnk"' in nsi   # D:\\ too
    # no installation on record (C: reset): an innot on another drive is offered (2026-12-18: .8 went to Program Files)
    # .14 offered Program Files again: the record is used only if its folder is still there, and D: .. Z: are checked
    # directly for <drive>:\\innot (GetDrives "HDD" is gone)
    init = nsi[nsi.index("Function .onInit"):nsi.index("; ------------------------------------------------------------------------------------------------ uninstall")]
    assert '${AndIf} ${FileExists} "$0\\uninstall.exe"' in init and "Call FindInnotOnDrive" in init
    assert "${ForEach} $2 68 90 + 1" in init and '"$3:\\innot\\uninstall.exe"' in init and "GetDrives" not in init.replace('GetDrives "HDD")', "")
    assert "It goes to $INSTDIR" in nsi and "It goes to C:\\Program Files" not in nsi   # the folder it will use


def test_the_session_records_its_start_and_reads_the_screen_once(tmp_path, monkeypatch):
    from innovatest_translator import startlog
    startlog._wfb = startlog.wait_for_bridge
    monkeypatch.setenv("INNOT_HOME", str(tmp_path))
    monkeypatch.setenv("INNOT_MODE", "instrument")

    class Slow:                                              # the bridge's first answer, as after the reboot
        beats = 0

        def heartbeat(self):                                 # not running yet, then running (2026-12-18 14:14)
            Slow.beats += 1
            return {"alive": Slow.beats > 2}

        def call(self, verb, timeout_s):
            assert verb == "dialogs" and timeout_s >= 60
            time.sleep(0.05)
            return {"dialogs": []}
    monkeypatch.setattr(startlog, "wait_for_bridge",
                        lambda link, wait_s=0: startlog.__dict__["_wfb"](link, wait_s, step_s=0.01))
    t = startlog.begin({"asked": False, "why": "the port is open to other computers"}, delay_s=0, link=Slow())
    t.join(5)
    r = startlog.read()
    assert r["first_read"]["state"] == "done" and Slow.beats == 3
    assert r["first_read"]["reads"][0]["bridge_after_s"] is not None
    assert r["firewall"]["why"] == "the port is open to other computers"
    assert r["first_read"]["reads"][0]["dialogs"] == [] and r["first_read"]["reads"][0]["seconds"] >= 0.05

    class Down:
        def heartbeat(self):
            return {"alive": True}

        def call(self, verb, timeout_s):
            raise RuntimeError("no answer to dialogs")
    assert "no answer" in startlog.first_read(Down())["error"]

    class Never:
        def heartbeat(self):
            return {"alive": False}
    assert startlog.first_read(Never(), wait_s=0.05)["error"] == "the bridge did not start within 0 s"
    monkeypatch.setenv("INNOT_MODE", "sim")
    assert startlog.begin(None) is None                     # the simulator: nothing to read
    assert "session_start" in instrument.Impressions.VOLATILE


def test_the_asked_marker_is_for_one_boot_and_the_ask_waits(tmp_path):
    from innovatest_translator import firewall
    m = tmp_path / "marker"
    assert not firewall.asked_this_boot(m, "1797619000")                  # none yet
    m.write_text("asked\n", encoding="utf-8")                                               # 2026.12.18.6's marker: no boot in it
    assert not firewall.asked_this_boot(m, "1797619000")
    m.write_text("1797619000\n", encoding="utf-8")
    assert firewall.asked_this_boot(m, "1797619000")
    assert not firewall.asked_this_boot(m, "1797621200")                  # another boot: ask again
    assert not firewall.asked_this_boot(m, "")                             # boot time unknown: ask
    ps = firewall.powershell(firewall.commands([r"D:\\innot\\python\\pythonw.exe"], 8933))
    assert ps[:2] == ["powershell", "-NoProfile"] and "-Verb RunAs -Wait" in ps[-1]
    assert ps[-1].count("'") == 2                                          # the commands inside one quoted argument
    assert firewall.boot_id().isdigit()


def test_requests_wait_while_the_first_reads_are_slow(tmp_path, monkeypatch):
    from innovatest_translator import startlog
    monkeypatch.setenv("INNOT_HOME", str(tmp_path))
    monkeypatch.setenv("INNOT_MODE", "instrument")
    monkeypatch.setattr(startlog, "wait_for_bridge", lambda link, wait_s=0: 0.0)
    times = iter([91.7, 90.8, 0.8])                          # the tester, 2026-12-18 14:36-14:44

    class Link:
        def call(self, verb, timeout_s):
            return {"dialogs": []}
    clock = [0.0]
    monkeypatch.setattr(startlog.time, "monotonic", lambda: clock[0])

    def first_read(link, wait_s=0):
        clock[0] += 1
        r = {"bridge_after_s": 0.0, "seconds": next(times), "dialogs": []}
        if r["seconds"] > 10:                                # still slow: a request now is refused at once
            assert "first reads of Impressions" in startlog.reading()
            assert instrument.Bridged().status()["reachable"] is False
        return r
    monkeypatch.setattr(startlog, "first_read", first_read)
    rec = startlog.warm(Link())
    assert rec["state"] == "done" and [r["seconds"] for r in rec["reads"]] == [91.7, 90.8, 0.8]
    assert startlog.reading() == ""
    old = {"first_read": {"state": "reading", "since": 1000.0, "reads": []}}
    assert startlog.reading(old, now=1000.0 + 60) != ""
    assert startlog.reading(old, now=1000.0 + startlog.WARM_MAX_S + 120) == ""   # a crashed session's record


# 2026.12.18.9: the first kinds of the tester's own: read (read only, pictures) and hardness_test (START, the go-ahead)

def test_the_new_kinds_are_checked():
    from innovatest_translator import profile, studies as S
    prof = profile.load() if hasattr(profile, "load") else None
    prof = prof if isinstance(prof, dict) and "limits" in prof else {"limits": {"study_minutes_max": 30, "move_max_mm": 5}}
    ok = S.validate({"r": {"kind": "read"}, "t": {"kind": "hardness_test", "scale": "HR15T"}}, prof)
    assert ok["ok"], ok
    bad = S.validate({"t": {"kind": "hardness_test", "scale": "15T", "timeout_s": 5, "x": 1},
                      "r": {"kind": "read", "pictures": "yes"}}, prof)
    errs = " ".join(bad["studies"]["t"]["errors"] + bad["studies"]["r"]["errors"])
    assert "scale" in errs and "timeout_s" in errs and "unknown keys x" in errs and "pictures" in errs
    # 2026-12-21: a user's test is started by the person at the PC (no go-ahead); innot presses START only in
    # hardness_test_remote, after the go-ahead, and a user has it only where the admin page allows it
    assert "hardness_test_remote" in S.GO_AHEAD_KINDS and "hardness_test" not in S.GO_AHEAD_KINDS
    assert "read" in S.DEFAULT_KINDS and "hardness_test" in S.DEFAULT_KINDS and "hardness_test_remote" not in S.DEFAULT_KINDS
    bad = S.validate({"t": {"kind": "hardness_test_remote", "scale": "HR15T", "press": "poke"},
                      "u": {"kind": "hardness_test", "scale": "HR15T", "press": "click"}}, prof)
    assert "press: one of point, message, click, invoke" in " ".join(bad["studies"]["t"]["errors"])
    assert "unknown keys press" in " ".join(bad["studies"]["u"]["errors"])
    assert "read" in S.READ_ONLY_KINDS and "hardness_test" not in S.READ_ONLY_KINDS
    q = S.question_text(["t"], {"t": {"kind": "hardness_test_remote", "scale": "HR15T"}})
    assert "START" in q and "HR15T" in q and "red STOP" in q and q.endswith("Answer yes or no.")


class _Link:
    """The bridge's verbs for Bridged.hardness_test, as Impressions answered on 2026-12-21 (a test by hand): once a
    test starts (innot's press, or the person's after `person_after` polls) the TEST PROGRESS window shows for a few
    polls, START staying enabled; then it closes, RESULTS has a new row and LiveExport.csv is rewritten with one row."""

    def __init__(self, scale="HR15T", enabled=True, result_after=2, person_after=None, starts=True, covered=None,
                 focuses=True):
        self.scale, self.enabled, self.after, self.calls = scale, enabled, result_after, []
        self.focuses, self.af_polls = focuses, None
        self.person_after, self.starts, self.covered = person_after, starts, covered
        self.rows = [["1", "80.9", "HR15T"]]
        self.running = None                                    # polls left with TEST PROGRESS shown

    def _started(self):
        if "press_start" in self.calls:
            return self.starts
        return self.person_after is not None and self.calls.count("test_state") > self.person_after

    def call(self, verb, args=None, timeout_s=30):
        if verb == "test_state":
            self.calls.append("test_state")
            if self.running is None and self._started():
                self.running = self.after
            testing = bool(self.running)
            if self.running:
                self.running -= 1
                if self.running == 0:
                    self.late = getattr(self, "row_late", 0)
            if getattr(self, "late", None) is not None and not testing:
                if self.late == 0:
                    self.rows, self.late = self.rows + [["2", "81.2", "HR15T"]], None
                else:
                    self.late -= 1
            return {"results": {"rows": self.rows, "current": self.rows[-1][1] + " HR15T",
                                "scale": None if testing else self.scale},
                    "start": {"found": True, "enabled": self.enabled}, "testing": testing,
                    "progress": "Applying preload" if testing else None}
        if verb == "overview_state":                          # 2026-12-22: off unless a test says
            return {"on": getattr(self, "overview_on", False), "busy": getattr(self, "busy", False), "x": 60.30,
                    "y": 60.75}
        self.calls.append(verb)
        if verb == "start_clear":
            return {"found": True, "enabled": self.enabled, "covered_by": self.covered}
        if verb == "press_autofocus":                          # 2026-12-21 by hand: the screen locks, then unlocks
            self.af_polls = 0 if self.focuses else None
            return {"pressed": 0.5, "by": "message"}
        if verb == "autofocus_clear":
            return {"found": True, "enabled": getattr(self, "af_enabled", True), "covered_by": None}
        if verb == "start_color":                              # grey for one look after Autofocus, then blue
            self.greys = getattr(self, "greys", 1) - 1
            return {"rgb": [90, 90, 90] if self.greys >= 0 else [0, 110, 200], "ready": self.greys < 0}
        if verb == "autofocus_state":
            if self.af_polls is None:
                return {"found": True, "enabled": True, "locked": False}
            self.af_polls += 1                                 # Autofocus's own button stays enabled
            return {"found": True, "enabled": True, "locked": self.af_polls <= 2}
        if verb == "press_start":
            return {"pressed": 1.0, "by": (args or {}).get("how")}
        if verb == "read":
            return {"pictures": {"files": {"live": {"path": str(args["folder"]) + "/live.png"}}}}
        if verb == "live_csv":                                 # rewritten after the test: one row, dated now
            done = len(self.rows) > 1
            n = 1 if done else 3
            if (args or {}).get("known", {}).get("size") == (100 if done else 300):
                return {"unchanged": True}
            import datetime as _dt
            t = _dt.datetime.now() if done else _dt.datetime(2026, 11, 5, 8, 36, 52)
            last = {"Result": "81.2" if done else "0.620", "Scale": "HR15T", "Force": "15", "Filename": "t.png",
                    "ImagePath": "D:\\Impressions\\Data\\HR15T", "Year": str(t.year),
                    "Month": t.strftime("%B"), "Day": str(t.day), "Hour": str(t.hour), "Minute": str(t.minute),
                    "Seconds": str(t.second)}
            return {"rows": n, "size": 100 if done else 300, "mtime": 2.0 if done else 1.0, "last": last,
                    "file": "LiveExport.csv"}
        if verb == "indentation":
            return {"path": str(args["folder"]) + "/indentation.png"}
        raise AssertionError(verb)


def _bridged(link):
    b = instrument.Bridged.__new__(instrument.Bridged)
    b.link = link
    return b


def test_hardness_test_through_the_bridge(monkeypatch, tmp_path):
    """2026-12-21 at the tester: Invoke started no test; a test by hand showed TEST PROGRESS (StatusForm) while it
    ran, START enabled throughout, and LiveExport.csv rewritten with the test's row (3 rows before, 1 after)."""
    monkeypatch.setattr(instrument.time, "sleep", lambda s: None)
    monkeypatch.setattr(instrument, "AF_STILL_S", 0.0)
    link = _Link()                                             # innot presses (hardness_test_remote)
    said = []
    r = _bridged(link).hardness_test(str(tmp_path), "HR15T", 60, lambda: False, press="message", say=said.append)
    assert r["result"] == ["2", "81.2", "HR15T"] and r["started_by"] == "innot (message)"
    assert r["progress"][0]["status"] == "Applying preload" and r["seconds_to_start"] is not None
    assert link.calls.count("press_start") == 1 and r["after"]["pictures"]["files"]["live"]
    assert r["export_row"]["row"]["Result"] == "81.2" and r["export_row"]["rows_after"] == 1     # the file rewritten
    assert r["indentation_picture"]["path"].endswith("indentation.png")
    assert said[0].startswith("innot pressed Autofocus") and said[1].startswith("innot pressed START")
    assert r["autofocus"]["seconds"] is not None and link.calls.index("press_autofocus") < link.calls.index("press_start")
    assert [p["locked"] for p in r["autofocus"]["timeline"] if "locked" in p][:3] == [True, True, False]
    assert [p["start_ready"] for p in r["autofocus"]["timeline"] if "start_ready" in p][-2:] == [False, True]
    link = _Link(person_after=2)                               # the person presses (hardness_test)
    said = []
    r = _bridged(link).hardness_test(str(tmp_path), "HR15T", 60, lambda: False, press=None, say=said.append)
    assert "press_start" not in link.calls and r["started_by"] == "the person at the PC"
    assert said[0].startswith("press Autofocus, then START in Impressions now") and r["autofocus"] == "asked of the person"
    assert r["export_row"]["row"]["Result"] == "81.2" and "press_autofocus" not in link.calls
    with pytest.raises(RuntimeError, match="not 'HRC'"):                 # the scale is not changed by innot
        _bridged(_Link()).hardness_test(None, "HRC", 60, lambda: False, press="message")
    with pytest.raises(RuntimeError, match="START is not enabled"):
        _bridged(_Link(enabled=False)).hardness_test(None, "HR15T", 60, lambda: False, press="message")
    with pytest.raises(RuntimeError, match="covered by 'innot session'"):
        _bridged(_Link(covered="innot session")).hardness_test(None, "HR15T", 60, lambda: False, press="message")
    r = _bridged(_Link()).hardness_test(None, "HR15T", 60, lambda: False, press="message", autofocus=False)
    assert r["autofocus"] is None
    link = _Link(focuses=False)                                # Autofocus pressed but nothing focused: no START
    clock0 = iter(range(0, 10000, 2))
    monkeypatch.setattr(instrument.time, "monotonic", lambda: float(next(clock0)))
    with pytest.raises(RuntimeError, match=r"did not start focusing within 5 s: START was not pressed"):
        _bridged(link).hardness_test(None, "HR15T", 60, lambda: False, press="message")
    assert "press_start" not in link.calls
    monkeypatch.setattr(instrument.time, "monotonic", time.monotonic)
    link = _Link(starts=False)                                 # the press did nothing (Invoke, 2026-12-21)
    clock = iter(range(0, 10000, 5))
    monkeypatch.setattr(instrument.time, "monotonic", lambda: float(next(clock)))
    with pytest.raises(RuntimeError, match="innot saw no test start within 15 s of pressing START"):
        _bridged(link).hardness_test(None, "HR15T", 180, lambda: False, press="invoke", autofocus=False)
    assert link.calls.count("press_start") == 1
    monkeypatch.setattr(instrument.time, "monotonic", time.monotonic)
    link = _Link(result_after=99)
    with pytest.raises(instrument.Stopped, match="did not stop Impressions' test"):
        _bridged(link).hardness_test(None, "HR15T", 60, lambda: "press_start" in link.calls, press="message")
    assert link.calls.count("press_start") == 1                         # STOP never presses START/STOP again


def test_the_runner_checks_before_it_asks(monkeypatch):
    """2026-12-21: a test with another scale got the go-ahead question first; now refused before anyone is asked."""
    from pathlib import Path
    from innovatest_translator import runner
    src = Path(runner.__file__).read_text(encoding="utf-8")
    assert src.index("inst.check_ready({**studies[n]") < src.index("goahead.ask(")
    assert src.index("inst.overview_ready()") < src.index("goahead.ask(")      # P5.3 (2026-12-22)


def test_overview_already_on_refused_before_the_question():
    """P5.3 (2026-12-22 11:46): with the overview on by hand, innot asked for the go-ahead, then refused "already on".
    Now refused before anyone is asked; the round's own check stays."""
    link = _Link()
    link.overview_on = True
    with pytest.raises(RuntimeError, match="already on"):
        _bridged(link).overview_ready()
    link.overview_on = False
    assert _bridged(link).overview_ready()["on"] is False


def test_a_chart_s_points_are_not_read(monkeypatch):
    """2026-12-21: after a test the force chart gave ~800 'Data Point' items, and the read stopped before START."""
    pts = [_E("Image", None, f"Data Point {i}") for i in range(900)]
    main = _E("Window", "MainForm", "IMPRESSIONS", kids=[_E("Pane", "chartForce", kids=pts),
                                                          _E("Button", "btnStartTest", None)])
    r = impressions.read_window(main)
    assert "btnStartTest" in r["found"] and len(r["controls"]) < 10


def test_a_live_export_row_s_time():
    t = instrument.row_time({"Year": "2026", "Month": "December", "Day": "21", "Hour": "12", "Minute": "36",
                             "Seconds": "39"})
    import datetime as _dt
    assert t == _dt.datetime(2026, 12, 21, 12, 36, 39).timestamp() and instrument.row_time({}) is None


def test_results_rows_from_the_list(monkeypatch):
    from innovatest_translator import uia
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: _NoUIA()))
    lst = _E("List", "listViewResults", "0.0 HR15T", kids=[
        _E("Header", "Header", kids=[_E("HeaderItem", None, "Nr")]),
        _E("ListItem", None, "1", kids=[_E("Text", None, "81.2"), _E("Text", None, "HR15T")])])
    main = _E("Window", "MainForm", "IMPRESSIONS", kids=[lst, _E("Pane", "lab2", "HR15T"),
                                                          _E("Pane", "labResult", kids=[_E("Text", "label", "81.2 HR15T")])])
    fake = types.ModuleType("pywinauto")
    fake.Desktop = lambda backend: types.SimpleNamespace(windows=lambda process: [main])
    monkeypatch.setitem(sys.modules, "pywinauto", fake)
    r = impressions.results(4868)
    assert r["rows"] == [["1", "81.2", "HR15T"]] and r["scale"] == "HR15T" and r["current"] == "81.2 HR15T"


def test_get_image_serves_only_the_request_s_pngs(tmp_path, monkeypatch):
    from innovatest_translator import api
    monkeypatch.setenv("INNOT_OUT", str(tmp_path))
    req = tmp_path / "run_x"
    (req / "pictures" / "r").mkdir(parents=True)
    (req / "pictures" / "r" / "live.png").write_bytes(b"\x89PNG")
    (req / "result.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(api.STORE, "find", lambda r: req if r == "x" else None)
    monkeypatch.setattr(api.STORE, "out_dir", lambda: tmp_path)
    assert api.get_image("x", "pictures/r/live.png")["ok"]
    assert not api.get_image("x", "result.json")["ok"]
    assert not api.get_image("x", "../../etc/passwd")["ok"]
    assert not api.get_image("y", "pictures/r/live.png")["ok"]


def test_the_export_path_is_remembered(tmp_path, monkeypatch):
    monkeypatch.setenv("INNOT_HOME", str(tmp_path))
    assert impressions.remember_export_path(None) is None
    assert impressions.remember_export_path("D:\\Export") == "D:\\Export"
    assert impressions.remember_export_path(None) == "D:\\Export"
    d = tmp_path / "exp"
    d.mkdir()
    (d / "LiveExport.csv").write_text('"sep=,"\nJob nr,Result,Scale,Force,ImagePath,Filename,Comment\n'
                                      '0,0.701,HV0.2,0.2,D:\\Impressions\\Data\\HV0.2,202611583313.png,\n', encoding="utf-8")
    e = impressions.export_files(str(d))
    assert e["newest"][0]["file"] == "LiveExport.csv" and e["newest"][0]["rows"] == 1
    assert e["newest"][0]["last_rows"][-1] == {"Job nr": "0", "Result": "0.701", "Scale": "HV0.2", "Force": "0.2",
                                                "ImagePath": "D:\\Impressions\\Data\\HV0.2", "Filename": "202611583313.png"}
    lc = impressions.live_csv(str(d))
    assert lc["rows"] == 1 and lc["last"]["Result"] == "0.701" and "Comment" not in lc["last"]
    again = impressions.live_csv(str(d), {"size": lc["size"], "mtime": lc["mtime"], "rows": 1})
    assert again["unchanged"] is True and "last" not in again                  # not read again
    assert "Enable live csv" in impressions.live_csv(str(tmp_path))["why"]
    pic = tmp_path / "Data"
    pic.mkdir()
    (pic / "x.png").write_bytes(b"\x89PNG")
    got = impressions.indentation_picture({"ImagePath": str(pic), "Filename": "x.png"}, str(tmp_path / "req"))
    assert got["bytes"] == 4 and (tmp_path / "req" / "indentation.png").exists()


def test_get_image_scales_big_pictures_down(tmp_path):
    PIL = pytest.importorskip("PIL.Image")
    from innovatest_translator import api
    big = tmp_path / "window.png"
    PIL.new("RGB", (3840, 2160), (20, 20, 20)).save(big)
    r = api.chat_size(big)
    assert r["ok"] and max(r["size"]) == api.IMAGE_MAX_PX and r["full"] == str(big) and r["path"].endswith(".chat.png")
    small = tmp_path / "live.png"
    PIL.new("RGB", (780, 624)).save(small)
    assert api.chat_size(small) == {"ok": True, "path": str(small), "size": [780, 624]}


def test_the_cached_tree_reads_as_the_live_one():
    """uia.Node (UI Automation's cache, walked locally) answers what read_window walks: ids, words, settings."""
    from innovatest_translator.uia import Node
    tick = Node({"type": "CheckBox", "id": "chkEnableLiveCsv", "name": "Enable live csv", "enabled": True, "toggle": 1}, [])
    path = Node({"type": "Edit", "id": "txtExportPath_textbox", "enabled": True, "value": "Y:\\x"}, [])
    rows = Node({"type": "List", "id": "listViewResults", "enabled": True}, [
        Node({"type": "ListItem", "name": "1", "enabled": True}, [Node({"type": "Text", "name": "81.2", "enabled": True}, [])])])
    start = Node({"type": "Button", "id": "btnStartTest", "enabled": False}, [])
    main = Node({"type": "Window", "id": "MainForm", "name": "IMPRESSIONS", "enabled": True, "rect": (0, 0, 1920, 1080),
                 "hwnd": 4242}, [tick, path, rows, start, Node({"type": "Pane", "id": "lab2", "name": "HR15T", "enabled": True}, [])])
    r = impressions.read_window(main)
    assert r["values"] == {"chkEnableLiveCsv": True, "txtExportPath": "Y:\\x"} and "btnStartTest" in r["disabled"]
    k = impressions.from_found(r["found"])
    assert k["results"]["rows"] == [["1", "81.2"]] and k["results"]["scale"] == "HR15T" and k["start"]["enabled"] is False
    assert main.rectangle().right == 1920 and main.handle == 4242 and len(main.descendants()) == 7


def test_the_cache_finding_nothing_falls_back(monkeypatch):
    """On Windows the cache is tried first; a cache that finds no window of the process (Impressions not there, the
    release build's CI) falls back to pywinauto instead of an empty screen (2026-12-18: three tests failed there)."""
    from innovatest_translator import uia
    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)

    class Empty:
        def windows(self, pid):
            return []

        def find(self, pid, cid, subtree=False):
            return None
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: Empty()))
    fake = types.ModuleType("pywinauto")
    fake.Desktop = lambda backend: types.SimpleNamespace(windows=lambda process: [_main(False)])
    monkeypatch.setitem(sys.modules, "pywinauto", fake)
    tops, how = impressions.top_windows(1800)
    assert len(tops) == 1 and how.startswith("pywinauto (the cache found no window")
    assert impressions.test_state(1800)["read_by"] == "screen"


def test_uia_prim_filtering_and_find_many():
    """NotSupported COM pointers become None (not truthy/unserializable); offscreen/skipped windows are not walked;
    find_many enumerates top-level windows once and checks MainForm first."""
    import json
    from innovatest_translator import uia

    class _NotSupported:
        pass

    assert uia.prim(_NotSupported()) is None
    assert uia.prim(["ok", 1, _NotSupported()]) == ["ok", 1, None]

    class _FakeEl:
        def __init__(self, props, sub_children=()):
            self.props = props
            self.sub_children = sub_children
            self.subtree_calls = 0
            self.find_calls = []

        def GetCachedPropertyValue(self, pid):
            return self.props.get(pid, _NotSupported())

        def GetCachedChildren(self):
            return types.SimpleNamespace(Length=len(self.sub_children),
                                         GetElement=lambda i: self.sub_children[i])

        def BuildUpdatedCache(self, req):
            self.subtree_calls += 1
            return self

        def FindFirstBuildCache(self, scope, cond, req):
            self.find_calls.append(cond)
            for c in self.sub_children:
                if c.props.get(2) == cond:
                    return c
            return None

    u = uia.UIA.__new__(uia.UIA)
    u.U = types.SimpleNamespace(TreeScope_Children=2, TreeScope_Subtree=7)
    u.P = {"ProcessId": 0, "ControlType": 1, "AutomationId": 2, "Name": 3, "IsEnabled": 4, "IsOffscreen": 5,
           "ClassName": 6, "NativeWindowHandle": 7, "IsTogglePatternAvailable": 8, "ToggleToggleState": 9,
           "IsValuePatternAvailable": 10, "ValueValue": 11}
    u.ctypes = {50000: "Button", 50032: "Window", 50002: "CheckBox"}
    u.element, u.subtree = "elem", "sub"

    # Element with NotSupported pointers for IsEnabled, IsOffscreen, IsTogglePatternAvailable
    sparse = _FakeEl({1: 50002, 2: "chk", 3: "Tick"})
    info = u._info(sparse)
    assert info["enabled"] is None and info["offscreen"] is False and "toggle" not in info
    json.dumps(info)                                               # strictly JSON primitives

    # windows() skips offscreen and SplashWindow BEFORE calling BuildUpdatedCache(subtree)
    splash = _FakeEl({1: 50032, 2: "Splash", 5: False, 6: "SplashWindow"})
    hidden = _FakeEl({1: 50032, 2: "Hidden", 5: True, 6: "Win"})
    btn = _FakeEl({1: 50000, 2: "btnStartTest", 3: "START", 4: True, 5: False})
    main = _FakeEl({1: 50032, 2: "MainForm", 3: "IMPRESSIONS", 4: True, 5: False, 6: "Win"}, [btn])
    other = _FakeEl({1: 50032, 2: "Aux", 4: True, 5: False, 6: "Win"})
    top_calls = [0]

    def find_all_cache(scope, cond, req):
        top_calls[0] += 1
        assert req == "elem"
        els = [splash, hidden, other, main]
        return types.SimpleNamespace(Length=len(els), GetElement=lambda i: els[i])

    u.auto = types.SimpleNamespace(
        CreatePropertyCondition=lambda prop, val: val,
        GetRootElement=lambda: types.SimpleNamespace(FindAllBuildCache=find_all_cache),
    )
    wins = u.windows(99, skip_classes=("SplashWindow",))
    assert [w.element_info.automation_id for w in wins] == ["Aux", "MainForm"]
    assert splash.subtree_calls == 0 and hidden.subtree_calls == 0 and main.subtree_calls == 1

    # find_many() enumerates top windows once and probes MainForm before Aux
    top_calls[0] = 0
    got = u.find_many(99, [("btnStartTest", False), ("missing", True)])
    assert top_calls[0] == 1
    assert got["btnStartTest"].element_info.name == "START" and got["missing"] is None
    assert main.find_calls == ["btnStartTest", "missing"] and other.find_calls == ["missing"]


def test_uia_get_is_thread_local(monkeypatch):
    import threading
    from innovatest_translator import uia
    monkeypatch.setattr(uia.UIA, "_tls", threading.local())
    seen = []

    def fake_init(self):
        seen.append(threading.get_ident())

    monkeypatch.setattr(uia.UIA, "__init__", fake_init)
    a, b = uia.UIA.get(), uia.UIA.get()
    assert a is b
    other = []
    t = threading.Thread(target=lambda: other.append(uia.UIA.get()))
    t.start()
    t.join(5)
    assert len(other) == 1 and other[0] is not a and len(seen) == 2


def test_chat_size_enforces_byte_cap_and_reuses_cache(tmp_path, monkeypatch):
    import os
    from pathlib import Path
    PIL = pytest.importorskip("PIL.Image")
    from innovatest_translator import api
    # Random RGB image <= IMAGE_MAX_PX (600x600) that exceeds a tight byte cap (~1.08 MB uncompressed PNG)
    noisy = tmp_path / "noisy.png"
    PIL.frombytes("RGB", (600, 600), os.urandom(600 * 600 * 3)).save(noisy)
    assert noisy.stat().st_size > 450_000
    monkeypatch.setattr(api, "IMAGE_MAX_BYTES", 450_000)
    r1 = api.chat_size(noisy)
    assert r1["ok"] and r1["path"].endswith(".chat.png")
    out = Path(r1["path"])
    assert out.stat().st_size <= 450_000 and max(r1["size"]) < 600
    mt = out.stat().st_mtime_ns
    r2 = api.chat_size(noisy)
    assert r2 == r1 and out.stat().st_mtime_ns == mt              # reused cached .chat.png without re-encoding
    # Impossibly small byte cap fails closed and cleans up temporary output
    noisy2 = tmp_path / "noisy2.png"
    PIL.frombytes("RGB", (400, 400), os.urandom(400 * 400 * 3)).save(noisy2)
    monkeypatch.setattr(api, "IMAGE_MAX_BYTES", 5_000)
    r3 = api.chat_size(noisy2)
    assert not r3["ok"] and not (tmp_path / "noisy2.chat.png").exists()
    assert not (tmp_path / "noisy2.chat.tmp.png").exists()


def test_api_instrument_skips_dialogs_when_unreachable(monkeypatch):
    from innovatest_translator import api

    class Down:
        def status(self):
            return {"reachable": False, "why": "bridge not running"}

        def dialogs(self):
            raise AssertionError("dialogs() must not be called when unreachable")

    monkeypatch.setattr(instrument, "connect", lambda: Down())
    r = api.instrument()
    assert r["ok"] is True and r["instrument"]["reachable"] is False and "warnings" not in r


def test_startlog_warm_sleeps_on_fast_error_and_caps_reads(tmp_path, monkeypatch):
    from innovatest_translator import startlog
    monkeypatch.setenv("INNOT_HOME", str(tmp_path))
    monkeypatch.setenv("INNOT_MODE", "instrument")
    clock, sleeps, n = [0.0], [], [0]
    monkeypatch.setattr(startlog.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(startlog.time, "sleep", lambda s: (sleeps.append(s), clock.__setitem__(0, clock[0] + s)))

    def flaky(link):
        n[0] += 1
        if n[0] <= 25:
            return {"bridge_after_s": 0.0, "seconds": 0.01, "error": "temporary error"}
        return {"bridge_after_s": 0.0, "seconds": 0.4, "dialogs": []}

    monkeypatch.setattr(startlog, "first_read", flaky)
    rec = startlog.warm(object(), retry_s=5.0, max_s=900.0)
    assert rec["state"] == "done"
    assert len(sleeps) == 25 and all(s >= 4.9 for s in sleeps)
    assert len(rec["reads"]) == startlog.MAX_READS and "error" not in rec["reads"][-1]


def test_hardness_test_fails_fast_when_impressions_disappears(monkeypatch):
    monkeypatch.setattr(instrument.time, "sleep", lambda s: None)

    class Vanishing:
        def __init__(self):
            self.polls = 0

        def call(self, verb, args=None, timeout_s=30):
            if verb == "overview_state":
                return {"on": False, "x": 60.3, "y": 60.75}
            if verb == "test_state":
                self.polls += 1
                if self.polls == 1:
                    return {"results": {"rows": [], "scale": "HR15T"}, "start": {"found": True, "enabled": True}}
                return {"results": {"rows": None, "current": None, "scale": None},
                        "start": {"found": False, "enabled": None, "name": None}}
            if verb == "live_csv":
                return {"why": "no live csv"}
            if verb == "press_start":
                return {"pressed": 1.0}
            raise AssertionError(verb)

    link = Vanishing()
    with pytest.raises(RuntimeError, match="disappeared"):
        _bridged(link).hardness_test(None, "HR15T", 180, lambda: False)
    assert link.polls == 4                                         # 1 initial + 3 missing polls


def test_csv_sep_and_non_png_indentation_and_firewall_quotes(tmp_path):
    PIL = pytest.importorskip("PIL.Image")
    from innovatest_translator import firewall
    hdr, rows = impressions.csv_rows('"sep=;"\nResult;Scale\n81.2;HR15T\n')
    assert hdr == ["Result", "Scale"] and rows == [["81.2", "HR15T"]]
    bmp = tmp_path / "indent.bmp"
    PIL.new("RGB", (32, 32), (10, 20, 30)).save(bmp, "BMP")
    got = impressions.indentation_picture({"ImagePath": str(tmp_path), "Filename": "indent.bmp"}, str(tmp_path / "out"))
    assert (tmp_path / "out" / "indentation.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert got["bytes"] > 0
    ps = firewall.powershell([r'''netsh advfirewall firewall add rule program="D:\O'Brien\innot\pythonw.exe"'''])
    assert "D:\\O''Brien\\innot\\pythonw.exe" in ps[-1]


def test_build_installer_includes_pillow():
    import tomllib
    from pathlib import Path
    pyp = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    deps = pyp["project"]["dependencies"]
    assert any(d.lower().startswith("pillow") and ";" not in d for d in deps)


def test_press_start_fails_closed_when_enabled_unknown(monkeypatch):
    monkeypatch.setattr(impressions, "start_state", lambda pid: {"found": True, "enabled": None, "name": "START"})
    with pytest.raises(RuntimeError, match="not known to be enabled"):
        impressions.press_start(1234)
    monkeypatch.setattr(impressions, "start_state", lambda pid: {"found": True, "enabled": False, "name": "START"})
    with pytest.raises(RuntimeError, match="disabled"):
        impressions.press_start(1234)


def test_indentation_picture_catches_unreadable_image(tmp_path):
    pytest.importorskip("PIL.Image")
    (tmp_path / "corrupt.bmp").write_bytes(b"not a real bitmap")
    got = impressions.indentation_picture({"ImagePath": str(tmp_path), "Filename": "corrupt.bmp"}, str(tmp_path / "out"))
    assert got and "error" in got and not (tmp_path / "out" / "indentation.png").exists()


def test_capture_falls_back_to_screen_when_printwindow_returns_zero(tmp_path, monkeypatch):
    import ctypes
    PIL_Image = pytest.importorskip("PIL.Image")
    PIL_ImageGrab = pytest.importorskip("PIL.ImageGrab")
    cleaned = []

    class _Bmp:
        def CreateCompatibleBitmap(self, dc, wd, ht):
            pass

        def GetHandle(self):
            return 99

    class _DC:
        def __init__(self, tag):
            self.tag = tag

        def CreateCompatibleDC(self):
            return _DC("mem")

        def SelectObject(self, obj):
            if obj == "old_bmp":
                cleaned.append("restore_old")
            return "old_bmp"

        def GetSafeHdc(self):
            return 77

        def DeleteDC(self):
            cleaned.append(f"del_{self.tag}")

    fake_gui = types.ModuleType("win32gui")
    fake_gui.GetWindowDC = lambda hwnd: 55
    fake_gui.DeleteObject = lambda h: cleaned.append(f"del_obj_{h}")
    fake_gui.ReleaseDC = lambda hwnd, hdc: cleaned.append(f"rel_{hwnd}_{hdc}")
    fake_ui = types.ModuleType("win32ui")
    fake_ui.CreateDCFromHandle = lambda hdc: _DC("src")
    fake_ui.CreateBitmap = lambda: _Bmp()
    monkeypatch.setitem(sys.modules, "win32gui", fake_gui)
    monkeypatch.setitem(sys.modules, "win32ui", fake_ui)
    fake_windll = types.SimpleNamespace(user32=types.SimpleNamespace(PrintWindow=lambda hwnd, hdc, flags: 0))
    monkeypatch.setattr(ctypes, "windll", fake_windll, raising=False)
    monkeypatch.setattr(PIL_ImageGrab, "grab", lambda bbox=None, all_screens=True: PIL_Image.new("RGB", (200, 200), (1, 2, 3)))

    from innovatest_translator.uia import Node
    cam = Node({"type": "Pane", "id": "cameraView", "rect": (10, 10, 110, 110)}, [])
    main = Node({"type": "Window", "id": "MainForm", "hwnd": 42, "rect": (0, 0, 200, 200)}, [cam])
    r = impressions.capture(1234, str(tmp_path), main=main, found={"cameraView": cam})
    assert "PrintWindow returned 0" in r["errors"].get("window", "")
    assert "window" not in r["files"] and r["files"]["live"]["cut_from"] == "screen"
    assert cleaned == ["restore_old", "del_obj_99", "del_mem", "del_src", "rel_42_55"]


def test_startlog_warm_does_not_overshoot_max_s(tmp_path, monkeypatch):
    from innovatest_translator import startlog
    monkeypatch.setenv("INNOT_HOME", str(tmp_path))
    monkeypatch.setenv("INNOT_MODE", "instrument")
    clock, calls = [0.0], [0]
    monkeypatch.setattr(startlog.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(startlog.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))

    def fast_err(link):
        calls[0] += 1
        clock[0] += 0.01
        return {"bridge_after_s": 0.0, "seconds": 0.01, "error": "still booting"}

    monkeypatch.setattr(startlog, "first_read", fast_err)
    rec = startlog.warm(object(), retry_s=5.0, max_s=10.0)
    assert rec["state"] == "gave up" and calls[0] == 2
    assert startlog.read()["first_read"]["state"] == "gave up"


def test_sim_only_kinds_hidden_and_refused_in_instrument_mode(monkeypatch):
    from innovatest_translator import api, studies as S
    monkeypatch.setenv("INNOT_MODE", "instrument")
    sf = api.study_format()
    assert set(sf["format"]["kinds"]) == {"read", "hardness_test", "hardness_test_remote", "diagnostics", "method", "overview", "nudge", "goto", "turret", "sample"}
    assert sf["go_ahead_kinds"] == ["hardness_test_remote", "method", "overview", "nudge", "goto", "turret", "sample"]
    sf_w = api.study_format(kind="wait")
    assert sf_w["format"]["kinds"] == {} and sf_w["format"]["unknown_kinds"] == ["wait"]
    assert sf_w["go_ahead_kinds"] == ["hardness_test_remote", "method", "overview", "nudge", "goto", "turret", "sample"]
    bad = api.validate_request({"w": {"kind": "wait", "seconds": 1}, "m": {"kind": "move", "to_mm": 1}})
    assert not bad["ok"] and all("simulator only" in e for e in bad["errors"])
    nondict = S.check("x", "oops", {"limits": {}})
    assert "wait" not in nondict[0] and "move" not in nondict[0]
    ok = api.validate_request({"r": {"kind": "read"}, "t": {"kind": "hardness_test", "scale": "HR15T"},
                               "d": {"kind": "diagnostics"}})
    assert ok["ok"], ok
    monkeypatch.setenv("INNOT_MODE", "sim")
    assert {"wait", "move"} <= set(api.study_format()["format"]["kinds"])
    assert "move" in api.study_format()["go_ahead_kinds"]


def test_chat_size_cache_hit_does_not_decode_full_image(tmp_path, monkeypatch):
    PIL = pytest.importorskip("PIL.Image")
    from innovatest_translator import api
    big = tmp_path / "window.png"
    PIL.new("RGB", (2400, 1200), (15, 25, 35)).save(big)
    r1 = api.chat_size(big)
    assert r1["ok"] and r1["path"].endswith(".chat.png")
    assert not list(tmp_path.glob("*.tmp.png"))
    monkeypatch.setattr(PIL.Image, "load", lambda self: (_ for _ in ()).throw(AssertionError("must not decode on cache hit")))
    r2 = api.chat_size(big)
    assert r2 == r1


def test_uia_find_many_skips_offscreen_and_splash_and_fast_dialogs(monkeypatch):
    from innovatest_translator import uia

    class _FakeEl:
        def __init__(self, props, sub_children=()):
            self.props = props
            self.sub_children = sub_children
            self.subtree_calls = 0
            self.find_calls = []
            self.find_all_calls = 0

        def GetCachedPropertyValue(self, pid):
            return self.props.get(pid)

        def GetCachedChildren(self):
            return types.SimpleNamespace(Length=len(self.sub_children),
                                         GetElement=lambda i: self.sub_children[i])

        def BuildUpdatedCache(self, req):
            self.subtree_calls += 1
            return self

        def FindFirstBuildCache(self, scope, cond, req):
            self.find_calls.append(cond)
            for c in self.sub_children:
                if c.props.get(2) == cond:
                    return c
            return None

        def FindAllBuildCache(self, scope, cond, req):
            self.find_all_calls += 1
            hits = [c for c in self.sub_children if c.props.get(1) == 50032]
            return types.SimpleNamespace(Length=len(hits), GetElement=lambda i: hits[i])

    u = uia.UIA.__new__(uia.UIA)
    u.U = types.SimpleNamespace(TreeScope_Children=2, TreeScope_Descendants=4, TreeScope_Subtree=7,
                                UIA_WindowControlTypeId=50032)
    u.P = {"ProcessId": 0, "ControlType": 1, "AutomationId": 2, "Name": 3, "IsEnabled": 4, "IsOffscreen": 5, "ClassName": 6}
    u.ctypes = {50000: "Button", 50020: "Text", 50032: "Window", 50033: "Pane"}
    u.element, u.subtree = "elem", "sub"

    splash = _FakeEl({1: 50032, 2: "Splash", 5: False, 6: "SplashWindow"})
    hidden = _FakeEl({1: 50032, 2: "Hidden", 5: True, 6: "Win"})
    shadow = _FakeEl({1: 50033, 5: False, 6: "Win"})
    help_popup = _FakeEl({1: 50033, 5: False, 6: "Win"}, [
        _FakeEl({1: 50033, 2: "HelpMenu", 5: False}, [
            _FakeEl({1: 50000, 2: "btnManual", 3: "Manual", 4: True, 5: False}),
            _FakeEl({1: 50000, 2: "btnService", 3: "Service", 4: True, 5: False}),
        ]),
    ])
    settings_dlg = _FakeEl({1: 50032, 2: "SettingsDlg", 5: False}, [
        _FakeEl({1: 50020, 2: "labHead", 3: "SYSTEM SETTINGS", 5: False}),
        _FakeEl({1: 50033, 2: "tabExport", 3: "Export", 5: False}),
    ])
    main = _FakeEl({1: 50032, 2: "MainForm", 3: "IMPRESSIONS", 4: True, 5: False, 6: "Win"}, [settings_dlg])
    els = [splash, hidden, shadow, help_popup, main]

    u.auto = types.SimpleNamespace(
        ControlViewCondition="cv",
        CreatePropertyCondition=lambda prop, val: val,
        CreateAndCondition=lambda a, b: (a, b),
        GetRootElement=lambda: types.SimpleNamespace(
            FindAllBuildCache=lambda scope, cond, req: types.SimpleNamespace(Length=len(els), GetElement=lambda i: els[i])),
    )

    # find_many skips SplashWindow and offscreen windows even on a missing control
    got = u.find_many(99, [("missing", False)], skip_classes=("SplashWindow",))
    assert got["missing"] is None and splash.find_calls == [] and hidden.find_calls == [] and main.find_calls == ["missing"]

    # fast dialogs() skips caching MainForm's full tree yet finds both top-level popups and inner Window dialogs
    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: u))
    assert impressions.dialogs(99) == ["HelpMenu: Manual / Service", "SettingsDlg: SYSTEM SETTINGS / Export"]
    assert main.subtree_calls == 0 and main.find_all_calls == 1
    assert splash.subtree_calls == 0 and hidden.subtree_calls == 0

    # When UIA finds no window of pid, dialogs() falls back to screen()
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: _NoUIA()))
    monkeypatch.setattr(impressions, "screen", lambda pid: {"dialogs": ["FallbackDlg"]})
    assert impressions.dialogs(99) == ["FallbackDlg"]


def test_win32_windows_and_status_use_enumwindows(monkeypatch):
    titles_asked = []
    fake_windows = [
        (1, 100, True, "Other App"),
        (2, 42, False, "Hidden Win"),
        (3, 42, True, "IMPRESSIONS"),
        (4, 42, True, ""),
    ]
    fake_gui = types.ModuleType("win32gui")
    fake_gui.EnumWindows = lambda cb, extra: [cb(h, extra) for h, *_ in fake_windows]
    fake_gui.IsWindowVisible = lambda h: next(v for hh, _, v, _ in fake_windows if hh == h)
    fake_gui.GetWindowText = lambda h: (titles_asked.append(h), next(t for hh, _, _, t in fake_windows if hh == h))[1]
    fake_proc = types.ModuleType("win32process")
    fake_proc.GetWindowThreadProcessId = lambda h: (1, next(p for hh, p, _, _ in fake_windows if hh == h))
    monkeypatch.setitem(sys.modules, "win32gui", fake_gui)
    monkeypatch.setitem(sys.modules, "win32process", fake_proc)

    got = impressions._win32_windows(42)
    assert got == [{"visible": False, "title": ""}, {"visible": True, "title": "IMPRESSIONS"}, {"visible": True, "title": ""}]
    assert titles_asked == [3, 4]                                   # hidden windows and other PIDs skipped

    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)
    monkeypatch.setattr(impressions, "process", lambda: types.SimpleNamespace(pid=42, exe=lambda: None))
    monkeypatch.setattr(impressions, "folder", lambda proc=None: None)
    st = impressions.status()
    assert st["reachable"] is True and st["windows"] == ["IMPRESSIONS"]

    monkeypatch.setattr(impressions, "process", lambda: types.SimpleNamespace(pid=999, exe=lambda: None))
    st2 = impressions.status()
    assert st2["reachable"] is True and "sees none of its windows" in st2["why"] and "windows" not in st2


def test_viewer_collect_reads_live_export_latest_scale_and_caches(tmp_path, monkeypatch):
    from lab_translator import viewer as V
    from innovatest_translator import viewer
    exp = tmp_path / "exp"
    exp.mkdir()
    impressions.remember_export_path(str(exp))
    empty = viewer.collect()
    assert V.problems(empty) == [] and empty["series"] == [] and "LiveExport.csv" in empty["note"]

    csv_file = exp / impressions.LIVE_CSV
    csv_file.write_text(
        '"sep=;"\nJob nr;Result;Scale\n0;650.0;HV0.2\n1;80.9;HR15T\n2;bad;HR15T\n3;81.2;HR15T\n',
        encoding="utf-8",
    )
    viewer._LAST.clear()
    d1 = viewer.collect()
    assert V.problems(d1) == [], V.problems(d1)
    assert d1["unit"] == "HR15T" and d1["x_label"] == "indentation #"
    assert d1["series"] == [{"name": "HR15T", "x": [1.0, 2.0], "y": [80.9, 81.2]}]
    assert d1["points"] == 2 and "81.2 HR15T" in d1["note"]

    monkeypatch.setattr(viewer, "_parse_live_csv", lambda *a, **k: (_ for _ in ()).throw(AssertionError("re-parsed")))
    assert viewer.collect() == d1


def test_a_series_and_one_remote_test_per_request():
    """2026-12-21: Rockwell's first test on a sample is often off, the facility runs 3-5 and compares; innot does not
    move the stage, so one innot-pressed test per request."""
    sr = instrument.series([["1", "84.0", "HR15T"], ["2", "87.2", "HR15T"], ["3", "87.4", "HR15T"], ["4", "60", "HRC"],
                            ["5", "x", "HR15T"]], "HR15T")
    assert sr["n"] == 3 and sr["min"] == 84.0 and sr["max"] == 87.4 and sr["range"] == 3.4 and sr["mean"] == 86.2
    assert [v["nr"] for v in sr["values"]] == ["1", "2", "3"] and instrument.series([], "HR15T") is None
    from innovatest_translator import studies as S
    prof = {"limits": {"study_minutes_max": 30, "move_max_mm": 5}}
    three = {f"t{i}": {"kind": "hardness_test", "scale": "HR15T"} for i in range(3)}
    assert S.validate(three, prof)["ok"]
    two = {f"t{i}": {"kind": "hardness_test_remote", "scale": "HR15T"} for i in range(2)}
    bad = S.validate(two, prof)
    assert not bad["ok"] and "no goto between them" in " ".join(bad["errors"])
    two["g"] = {"kind": "goto", "dx_mm": 0.25}                     # 2026.12.22.15: innot moves the stage between
    assert S.validate(two, prof, order=["t0", "g", "t1"])["ok"]
    assert not S.validate(two, prof, order=["t0", "t1", "g"])["ok"]


def test_vickers_diagonals_measured_and_flagged():
    """2026-12-21: a Vickers indentation's two diagonals should be alike (ISO 6507-1 7.7: within 5 % on a flat
    surface); the screenshot's D1 0.053367 mm, D2 0.054347 mm: 1.82 %, within."""
    dg = impressions.diagonals({"d1": "0.053367", "d2": "0.054347"})
    assert dg["difference_pct"] == 1.82 and dg["within"] is True and dg["tolerance_pct"] == 5.0
    over = impressions.diagonals({"d1": "0.05550", "d2": "0.05200"})
    assert over["within"] is False and over["difference_pct"] > 5
    assert impressions.diagonals({"d1": "0.05550", "d2": "0.05356"}, 3)["within"] is False   # 3.6 % > 3 %
    assert impressions.diagonals({"Result": "87.2"}) is None                              # Rockwell: none
    from innovatest_translator import studies as S
    prof = {"limits": {"study_minutes_max": 30, "move_max_mm": 5}}
    assert S.validate({"t": {"kind": "hardness_test", "scale": "HV0.3", "diagonal_tolerance_pct": 3}}, prof)["ok"]
    bad = S.validate({"t": {"kind": "hardness_test", "scale": "HV0.3", "diagonal_tolerance_pct": 0}}, prof)
    assert "diagonal_tolerance_pct" in " ".join(bad["studies"]["t"]["errors"])


def test_the_scale_shown_for_vickers():
    """2026-12-21: on Vickers the label beside the method shows the force ("300 gf"); the current result names the
    scale ("188.0 HV 0.3"), as on Rockwell ("0.0 HR15T")."""
    assert instrument.shown_scale({"current": "188.0 HV 0.3", "scale": "300 gf"}) == "HV 0.3"
    assert instrument.shown_scale({"current": "0.0 HR15T", "scale": "HR15T"}) == "HR15T"
    assert instrument.shown_scale({"current": None, "scale": "HR15T"}) == "HR15T"
    link = _Link(scale="300 gf")
    link.rows = [["1", "188.0", "HV 0.3"]]
    link.call = (lambda orig: (lambda verb, args=None, timeout_s=30: {**orig(verb, args, timeout_s), "results": {
        "rows": link.rows, "current": "188.0 HV 0.3", "scale": "300 gf"}} if verb == "test_state" else
        orig(verb, args, timeout_s)))(link.call)
    assert _bridged(link).check_ready({"kind": "hardness_test", "scale": "HV0.3"}) is not None
    with pytest.raises(RuntimeError, match="set to 'HV 0.3', not 'HR15T'"):
        _bridged(link).check_ready({"kind": "hardness_test", "scale": "HR15T"})


def test_a_hidden_test_progress_window_is_not_a_test():
    """2026-12-21: after a test Impressions keeps TEST PROGRESS hidden; found by id, its line empty: no test runs."""
    from innovatest_translator import uia
    shown = uia.Node({"name": "", "id": "StatusForm", "type": "Window", "offscreen": False}, [])
    hidden = uia.Node({"name": "", "id": "StatusForm", "type": "Window", "offscreen": True}, [])
    line = uia.Node({"name": "Applying preload", "id": "labStatus", "type": "Text", "offscreen": False}, [])
    empty = uia.Node({"name": "", "id": "labStatus", "type": "Text", "offscreen": True}, [])
    assert impressions._testing(shown, line) == {"testing": True, "progress": "Applying preload"}
    assert impressions._testing(hidden, line)["testing"] is False
    assert impressions._testing(shown, empty)["testing"] is False
    assert impressions._testing(None, None) == {"testing": False, "progress": None}


def test_test_progress_is_looked_for_among_the_top_windows():
    """2026-12-21: on Vickers the running test's TEST PROGRESS showed on screen but the lookup by id under the main
    window found a hidden copy; now it is looked for among Impressions' own visible top windows."""
    from innovatest_translator import uia
    line = uia.Node({"name": "Measure indent", "id": "labStatus", "type": "Text", "offscreen": False}, [])
    status = uia.Node({"name": "", "id": "StatusForm", "type": "Window", "offscreen": False}, [line])

    class U:
        def dialog_windows(self, pid, main_id="MainForm", skip_classes=()):
            return [status], []
    assert impressions._status_window(U(), 1) == {"testing": True, "progress": "Measure indent"}

    class None_:
        def dialog_windows(self, pid, main_id="MainForm", skip_classes=()):
            return [], []
    assert impressions._status_window(None_(), 1) == {"testing": False, "progress": None}



def test_autofocus_waits_for_z_to_settle(monkeypatch):
    """2026-12-21: START pressed when the Method button came back was ignored (Impressions still focusing, START only
    drawn disabled); innot waits for the screen unlocked and Z still before START, and records the timeline."""
    zs = iter(["Z:-0.0063 mm", "Z:-0.0062 mm", "Z:-0.0015 mm", "Z:0.0000 mm", "Z:0.0000 mm", "Z:0.0000 mm",
               "Z:0.0000 mm"] + ["Z:0.0000 mm"] * 50)
    locks = iter([True, True, False, False, False, False, False] + [False] * 50)

    class L:
        calls = []

        def call(self, verb, args=None, timeout_s=30):
            self.calls.append(verb)
            if verb == "press_autofocus":
                return {"pressed": 1.0, "by": "click"}
            if verb == "start_color":
                return {"rgb": [0, 110, 200], "ready": True}
            return {"found": True, "enabled": True, "locked": next(locks), "z": next(zs)}
    clock = iter([float(i) * 0.5 for i in range(1000)])
    monkeypatch.setattr(instrument.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(instrument.time, "sleep", lambda s: None)
    out = _bridged(L())._autofocus(lambda: False, "click")
    zs_seen = [p["z"] for p in out["timeline"] if "z" in p]
    assert out["timeline"][-1]["start_ready"] is True
    assert zs_seen[:4] == ["Z:-0.0063 mm", "Z:-0.0062 mm", "Z:-0.0015 mm", "Z:0.0000 mm"]
    assert zs_seen[-1] == zs_seen[-2] and not [p for p in out["timeline"] if "z" in p][-1]["locked"]
    assert out["by"] == "click"


def test_start_s_colour_says_ready():
    """2026-12-21: START blue when ready, grey while Impressions focuses (the window's picture: START ~ (0, 110, 200))."""
    assert impressions.looks_ready([0, 110, 200]) is True
    assert impressions.looks_ready([90, 90, 90]) is False and impressions.looks_ready(None) is None


def test_start_pressed_with_the_pointer_by_default():
    """2026-12-21 (r12-r15): START took innot's press only while the PC's pointer rested on it, so `point` (the
    pointer moved onto START, then the press) is the default, and the question asks for hands off the mouse."""
    from innovatest_translator import studies as S
    assert S.PRESS[0] == "point" and impressions.PRESS[0] == "point"
    q = S.question_text(["t"], {"t": {"kind": "hardness_test_remote", "scale": "HV0.3", "autofocus": False}})
    assert "Nobody touches the mouse" in q and "and focused" in q
    q = S.question_text(["t"], {"t": {"kind": "hardness_test_remote", "scale": "HV0.3", "autofocus": False,
                                      "press": "invoke"}})
    assert "Nobody touches the mouse" not in q
    r = _bridged(_Link()).hardness_test(None, "HR15T", 60, lambda: False, press="point", autofocus=False)
    assert r["started_by"] == "innot (point)"


def test_start_seen_counted_from_starts_press_not_autofocus(monkeypatch):
    """r16, 2026-12-21: Autofocus took 21.8 s, START was pressed and the test ran, but innot counted its 15 s for the
    test to show from before Autofocus and gave up at the first look. The 15 s run from START's press."""
    clock = [1000.0]
    monkeypatch.setattr(instrument.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(instrument.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))

    class SlowFocus(_Link):
        def call(self, verb, args=None, timeout_s=30):
            if verb == "press_autofocus":
                clock[0] += instrument.START_SEEN_S + 5            # Autofocus longer than the 15 s
            return super().call(verb, args, timeout_s)

    link = SlowFocus()
    r = _bridged(link).hardness_test(None, "HR15T", 60, lambda: False, press="point")
    assert r["result"] == ["2", "81.2", "HR15T"] and r["started_by"] == "innot (point)"
    assert r["seconds_to_start"] < instrument.START_SEEN_S


def test_the_row_that_comes_after_test_progress_closes(monkeypatch):
    """r18, 2026-12-21: TEST PROGRESS closed, RESULTS got the test's row ~3 s later, and innot had already returned
    no result and no series. innot now waits up to ROW_LATE_S for the row."""
    monkeypatch.setattr(instrument.time, "sleep", lambda s: None)
    monkeypatch.setattr(instrument, "AF_STILL_S", 0.0)
    link = _Link()
    link.row_late = 3                                          # the row three looks after the window closed
    r = _bridged(link).hardness_test(None, "HR15T", 60, lambda: False, press="point", series_from=1)
    assert r["result"] == ["2", "81.2", "HR15T"] and "note" not in r and r["series"]["n"] == 1


# The method kind (Method popup read at the tester, 2026-12-21: planning.md 1.6)

def test_method_target_maps_scales_to_grid_buttons():
    from innovatest_translator import impressions as I
    t = I.method_target("HR15T")
    assert (t["button"], t["grid"], t["target"], t["shown"]) == ("btnRockwell", "Rockwell", "btnHR15T", "HR15T")
    assert I.method_target("hrc")["target"] == "btnHRC"
    assert I.method_target("HV0.3")["target"] == "btn300gf" and I.method_target("HV 0.5")["target"] == "btn500gf"
    assert I.method_target("HV1")["target"] == "btn1K" and I.method_target("HV2.5")["target"] == "btn2_5K"
    assert I.method_target("HK0.2")["grid"] == "Knoop"
    b = I.method_target("HBW2.5/62.5")
    assert (b["grid"], b["target"]) == ("Brinell", "btn62_5K_2_5mm")
    assert I.norm_id("btn1_25Kg_1mm") == "btn1_25K_1mm" and I.norm_id("btn62_5Kgf_2_5mm") == "btn62_5K_2_5mm"
    assert I.norm_id("btn10Kgf") == "btn10K"
    for bad in ("HBT10", "HR99Q", "", None):
        with pytest.raises(ValueError):
            I.method_target(bad)


def test_method_study_checked_and_asked():
    from innovatest_translator import studies as S
    prof = {"limits": {"study_minutes_max": 60, "move_max_mm": 5}}
    assert S.check("m", {"kind": "method", "scale": "HV0.3"}, prof) == []
    assert "innot sets Rockwell" in " ".join(S.check("m", {"kind": "method", "scale": "HVT10"}, prof))
    assert "unknown keys" in " ".join(S.check("m", {"kind": "method", "scale": "HRC", "x": 1}, prof))
    q = S.question_text(["m"], {"m": {"kind": "method", "scale": "HRC"}})
    assert "set Impressions to HRC" in q and "turret may turn" in q and "Nobody touches the mouse" in q
    assert "method" in S.GO_AHEAD_KINDS and "method" not in S.DEFAULT_KINDS


def _node(cid, kids=(), typ="Pane", enabled=True, name=None, selected=None, offscreen=False):
    from innovatest_translator import uia
    info = {"id": cid, "type": typ, "enabled": enabled, "name": name, "offscreen": offscreen}
    if selected is not None:
        info["selected"] = selected
    return uia.Node(info, list(kids))


class _MethodUIA:
    """Impressions' Method popup as read on 2026-12-21: pressing Method opens `Method`; the pointer on a method opens
    its grid; pressing a scale closes both and the main screen shows it."""

    def __init__(self, state, disabled=()):
        self.state, self.calls, self.open = state, [], []
        self.disabled = set(disabled)
        self.asks, self.warning, self.pending, self.typed, self.saving, self.kept = False, False, None, None, False, False

    def find(self, pid, cid, subtree=False):          # 2026-12-22 13:56: the archive question (Cancel, No, Yes)
        if cid == "SaveArchive":                        # 14:53: a window inside MainForm: not in top_ids
            if self.saving:
                return _node("SaveArchive", typ="Window")
            return _node("SaveArchive", typ="Window", offscreen=True) if self.kept else None   # 15:09
        if cid != "WarningForm" or not self.warning:
            return None
        return _node("WarningForm", [_node("panelBackround", [                # as read at 14:36, line breaks too
            _node("wfNo", typ="Button", name="No"), _node("wfCancel", typ="Button", name="Cancel"),
            _node("wfYes", typ="Button", name="Yes"),
            _node("labWarningMessage", typ="Text", name="Do you want to save\nyour results\ninto an archive?")])],
            typ="Window")

    def set_edit_text(self, pid, window, index, text):
        self.calls.append(("type", window, index, text))
        self.typed = text
        return text

    def covered_by(self, pid, cid, window=None):
        return None

    def point_click(self, pid, cid, hold_s=0.15, window=None):
        self.calls.append(("press", cid, window))
        if cid == "btnMethod":
            self.open = ["Method"]
        elif cid == "btnRockwell":
            self.open = ["Method", "Rockwell"]
        elif window == "Rockwell":
            self.open = []
            if self.asks:
                self.warning, self.pending = True, "0.0 " + cid[3:]
            else:
                self.state["current"] = "0.0 " + cid[3:]
        elif window == "WarningForm":
            self.warning = False
            if cid == "wfNo":
                self.state["current"] = self.pending
            elif cid == "wfYes":
                self.saving = True                      # not in top_ids (it sits inside MainForm)
        elif window == "SaveArchive":
            self.saving = False
            if cid == "btnOk" and getattr(self, "on_ok", None):
                self.on_ok()
            if cid == "btnOk":
                self.state["current"] = self.pending
        return {}

    hover_opens = True                                  # 2026-12-21, m1b: the pointer resting did not open the grid

    def hover(self, pid, cid, window=None):
        self.calls.append(("hover", cid, window))
        if cid == "btnRockwell" and self.hover_opens:
            self.open = ["Method", "Rockwell"]
        return {}

    def top_ids(self, pid):
        return ["MainForm"] + self.open

    def key_escape(self):
        self.calls.append(("escape",))
        self.open = self.open[:-1]

    def windows(self, pid, skip_classes=()):
        if "Rockwell" not in self.open:
            return [_node("MainForm")]
        btns = [_node(f"btn{s}", typ="RadioButton", enabled=f"btn{s}" not in self.disabled, selected=False)
                for s in ("HRA", "HRB", "HRC", "HR15T")]
        return [_node("MainForm"), _node("", [_node("Method")]), _node("", [_node("Rockwell", btns)])]   # as read:
        #                                                    the popup's window has no id, its panel has


def _method_setup(monkeypatch, current, disabled=()):
    from innovatest_translator import impressions as I, uia
    state = {"current": current}
    u = _MethodUIA(state, disabled)
    monkeypatch.setattr(I.os, "name", "nt", raising=False)
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: u))
    monkeypatch.setattr(I, "test_state", lambda pid: {"testing": False, "results": {"current": state["current"]}})
    monkeypatch.setattr(I.time, "sleep", lambda s: None)
    return I, u


def test_set_method_through_the_popup(monkeypatch):
    I, u = _method_setup(monkeypatch, "0.0 HV 0.5")
    r = I.set_method(1, "HRC")
    assert r["changed"] and r["from"] == "HV 0.5" and r["scale"] == "HRC" and r["button"] == "btnHRC"
    assert u.calls == [("press", "btnMethod", "MainForm"), ("press", "btnRockwell", "Method"),
                       ("press", "btnHRC", "Rockwell")]
    assert [s["step"] for s in r["steps"]][-1] == "shows HRC" and r["popups_open"] == []


def test_set_method_already_set_or_refused(monkeypatch):
    I, u = _method_setup(monkeypatch, "87.6 HR15T")
    r = I.set_method(1, "HR15T")
    assert r == {"changed": False, "scale": "HR15T", "why": "Impressions already shows it"} and u.calls == []
    I, u = _method_setup(monkeypatch, "0.0 HV 0.5", disabled=("btnHRC",))
    with pytest.raises(RuntimeError, match="disabled .*nothing was set; the popup closed again"):
        I.set_method(1, "HRC")
    assert ("press", "btnHRC", "Rockwell") not in u.calls and u.calls[-2:] == [("escape",), ("escape",)]
    assert u.open == []
    I, u = _method_setup(monkeypatch, "0.0 HV 0.5")
    with pytest.raises(RuntimeError, match="no button for 'HR30N'"):
        I.set_method(1, "HR30N")


def test_simulated_method_then_test(monkeypatch, tmp_path):
    from innovatest_translator import instrument
    monkeypatch.setenv("INNOT_MODE", "sim")
    sim = instrument.Simulated()
    monkeypatch.setattr(sim, "_path", lambda: tmp_path / "sim.json")
    with pytest.raises(RuntimeError, match="not HV0.3"):
        sim.check_ready({"kind": "hardness_test_remote", "scale": "HV0.3"})
    assert sim.check_ready({"kind": "hardness_test_remote", "scale": "HV0.3", "_after_method": True}) == {}
    r = sim.set_method("HV0.3")
    assert r["changed"] and r["scale"] == "HV0.3" and sim.set_method("HV0.3")["changed"] is False
    assert sim.hardness_test(None, "HV0.3", 60, lambda: False)["result"][2] == "HV0.3"


def test_pattern_editor_named_as_a_dialog(monkeypatch):
    """2026-12-21: the Pattern Editor is a Pane inside MainForm (not a Window): named by its title while it shows."""
    from innovatest_translator import impressions as I
    main = _node("MainForm", [_node("labTitlePatternEditor", typ="Text", name="PATTERN EDITOR"),
                              _node("btnStartTest", typ="Button", enabled=False)], typ="Window", name="IMPRESSIONS")
    monkeypatch.setattr(I, "top_windows", lambda pid: ([main], "test"))
    sc = I.screen(1)
    assert "PatternEditor: PATTERN EDITOR" in sc["dialogs"]
    main2 = _node("MainForm", [_node("btnStartTest", typ="Button")], typ="Window", name="IMPRESSIONS")
    monkeypatch.setattr(I, "top_windows", lambda pid: ([main2], "test"))
    assert I.screen(1)["dialogs"] == []


def test_set_method_leaves_no_popup_when_the_grid_does_not_open(monkeypatch):
    """A grid that does not open: Escape while the Method popup shows, never on the main screen."""
    I, u = _method_setup(monkeypatch, "0.0 HV 0.5")
    u.point_click = lambda pid, cid, hold_s=0.15, window=None: (u.calls.append(("press", cid, window)),
                                                                setattr(u, "open", ["Method"]))[1] or {}
    with pytest.raises(RuntimeError, match="grid did not open .*the popup closed again"):
        I.set_method(1, "HR15T")
    assert u.calls[-1] == ("escape",) and u.calls.count(("escape",)) == 1 and u.open == []


# The overview camera (2026-12-22 at the tester: on, cameraView disabled and directShowCamera enabled; the stage moved
# from X 60.2962, Y 60.7484 to X 60.0475, Y 112.6884 mm)

def test_overview_told_by_the_camera_views():
    from innovatest_translator import impressions as I
    assert I.overview_on(["BtnColorSwitch", "btnInFocus", "btnLaser", "btnMeasure", "btnMode", "cameraView"]) is True
    assert I.overview_on(["btnInFocus", "directShowCamera"]) is False          # off at 10:09
    assert I.overview_on(["btnInFocus"]) is False                              # off at 11:03 (P5.1's refusal)
    assert I.overview_on(["cameraView", "btnStartTest", "btnAutoFocus"]) is False   # the Autofocus settings panel
    assert I.overview_on(None) is None
    assert I.stage_mm("X:60.0475 mm") == 60.0475 and I.stage_mm("Z:-0.0001  mm") == -0.0001 and I.stage_mm("") is None


def test_set_overview_waits_for_the_stage_to_stop(monkeypatch):
    from innovatest_translator import impressions as I
    clock = [0.0]
    monkeypatch.setattr(I.time, "monotonic", lambda: clock[0])
    seq = [(False, 60.30, 60.75), (False, 60.30, 70.0), (True, 60.20, 100.0), (True, 60.05, 112.69),
           (True, 60.05, 112.69), (True, 60.05, 112.69), (True, 60.05, 112.69), (True, 60.05, 112.69)]
    it = iter(seq)

    def state(pid):
        on, x, y = next(it)
        return {"on": on, "x": x, "y": y}

    pressed = []
    r = I.set_overview(1, True, state=state, sleep=lambda s: clock.__setitem__(0, clock[0] + s),
                       press=pressed.append)     # (2026.12.22.1 on Windows CI: the real press ran, no Impressions)
    assert pressed == [1]
    assert r["changed"] and r["from"] == {"x": 60.30, "y": 60.75} and r["to"] == {"x": 60.05, "y": 112.69}
    assert r["seconds"] >= I.OVERVIEW_STILL_S and [t["y"] for t in r["timeline"]] == [70.0, 100.0, 112.69]
    assert I.set_overview(1, True, state=lambda pid: {"on": True, "x": 1, "y": 2})["changed"] is False
    with pytest.raises(RuntimeError, match="cannot tell"):
        I.set_overview(1, True, state=lambda pid: {"on": None, "x": 1, "y": 2})


def test_overview_round_returns_and_checks_the_stage():
    from innovatest_translator.instrument import overview_round
    st = {"on": False, "x": 60.2962, "y": 60.7484}
    calls = []

    def set_on(on, back=(60.2962, 60.7484)):
        calls.append(on)
        st["on"] = on
        to = (60.0475, 112.6884) if on else back
        return {"on": on, "changed": True, "to": {"x": to[0], "y": to[1]}}

    order = []
    r = overview_round(lambda: dict(st), lambda on: (order.append(("set", on)), set_on(on))[1],
                       lambda f, p: (order.append(("read",)), {"pictures": {}})[1],
                       lambda f, since: (order.append(("picture", since > 0)), {"path": "overview.png"})[1],
                       "dir", True)
    assert calls == [True, False] and r["camera_offset_mm"] == {"x": -0.2487, "y": 51.94}
    assert order == [("set", True), ("read",), ("set", False), ("picture", True)]   # Overview.bmp: written at "off"
    assert r["returned"]["off_by_mm"] == 0 and r["overview_picture"] == {"path": "overview.png"}
    st.update(on=True)
    with pytest.raises(RuntimeError, match="already on"):
        overview_round(lambda: dict(st), set_on, None, None, "dir")
    st.update(on=False)
    calls.clear()

    def bad_read(f, p):
        raise RuntimeError("read failed")

    with pytest.raises(RuntimeError, match="read failed"):
        overview_round(lambda: dict(st), set_on, bad_read, None, "dir")
    assert calls == [True, False]                       # turned off again whatever happened
    with pytest.raises(RuntimeError, match="not back"):
        overview_round(lambda: dict(st), lambda on: set_on(on, back=(60.2962, 60.9)), lambda f, p: {},
                       lambda f, since: None, "dir")


def test_no_test_while_the_overview_is_on():
    link = _Link()
    link.overview_on = True
    with pytest.raises(RuntimeError, match="overview is on"):
        _bridged(link).check_ready({"kind": "hardness_test_remote", "scale": "HR15T"})
    from innovatest_translator import studies as S
    q = S.question_text(["o"], {"o": {"kind": "overview"}})
    assert "overview camera" in q and "stage moves" in q and "overview" in S.GO_AHEAD_KINDS
    assert S.check("o", {"kind": "overview", "pictures": 1}, {"limits": {}}) == ["o: pictures: true or false"]


def test_overview_state_from_the_camera_view_and_start(monkeypatch):
    """P5.1 (2026-12-22 11:03): with the overview off and directShowCamera enabled, 2026.12.22.3 could not tell and
    pressed nothing; cameraView with START is the sign."""
    from innovatest_translator import impressions as I, uia

    class U:
        def __init__(self, cam_enabled, start_enabled=True, missing=()):
            self.nodes = {"cameraView": _node("cameraView", enabled=cam_enabled),
                          "btnStartTest": _node("btnStartTest", typ="Button", enabled=start_enabled),
                          "labXpos": _node("labXpos", typ="Text", name="X:60.2964 mm"),
                          "labYpos": _node("labYpos", typ="Text", name="Y:60.7483 mm")}
            for m in missing:
                self.nodes[m] = None

        def find_many(self, pid, specs, skip_classes=()):
            return {cid: self.nodes.get(cid) for cid, _ in specs}

    for u, want in ((U(True), False), (U(False), True), (U(False, start_enabled=False), False),
                    (U(True, missing=("cameraView",)), None)):
        monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls, u=u: u))
        st = I.overview_state(1)
        assert st["on"] is want and (st["x"], st["y"]) == (60.2964, 60.7483)


def test_overview_picture_only_a_new_one(monkeypatch, tmp_path):
    """P5.1 (2026-12-22 11:18): innot copied the Overview.bmp of 10:09; Impressions writes it when the overview is
    turned off. Only one written since the request is copied."""
    import os
    from innovatest_translator import impressions as I
    d = tmp_path / "Impressions" / "Data" / "HV0.3"
    d.mkdir(parents=True)
    bmp = d / "Overview.bmp"
    bmp.write_bytes(b"not read: too old")
    os.utime(bmp, (1000.0, 1000.0))
    monkeypatch.setattr(I, "folder_of", lambda pid: tmp_path / "Impressions")
    r = I.overview_picture(1, str(tmp_path / "out"), since=2000.0, wait_s=0)
    assert "no new Overview.bmp" in r["why"] and not (tmp_path / "out" / "overview.png").exists()
    Image = pytest.importorskip("PIL.Image")          # Pillow is innot's on Windows only (the Linux CI has none)
    Image.new("RGB", (8, 6)).save(bmp, "BMP")
    os.utime(bmp, (3000.0, 3000.0))
    r = I.overview_picture(1, str(tmp_path / "out"), since=2000.0, wait_s=0)
    assert r["size"] == [8, 6] and (tmp_path / "out" / "overview.png").exists()


def _nudge_fakes(step=(0.05, 0.0), moves_for=2, **st):
    """Impressions as the pad's fakes: each press moves the stage by `step` over `moves_for` polls, then it is still."""
    pos = {"x": 60.2962, "y": 60.7490, "left": 0}
    pressed, t = [], [0.0]

    def state(pid):
        if pos["left"]:
            pos["x"], pos["y"] = round(pos["x"] + step[0] / moves_for, 4), round(pos["y"] + step[1] / moves_for, 4)
            pos["left"] -= 1
        return {"on": False, "busy": False, "x": pos["x"], "y": pos["y"], **st}

    def press(pid, cid, hold):
        pressed.append((cid, hold))
        pos["left"] = moves_for

    def clock():
        t[0] += 0.25
        return t[0]
    return state, press, clock, pressed


def test_nudge_presses_and_follows_the_stage():
    """2026-12-22: the stage moves with Impressions' on-screen pad (his photos); each press followed until still."""
    from innovatest_translator import impressions as I
    state, press, clock, pressed = _nudge_fakes()
    r = I.nudge(1, "right", 0.2, 3, state=state, press=press, sleep=lambda s: None, clock=clock)
    assert pressed == [("btnRight", 0.2)] * 3
    assert [p["moved_mm"]["x"] for p in r["presses"]] == [0.05, 0.05, 0.05] and r["moved_mm"] == {"x": 0.15, "y": 0.0}
    assert r["from"] == {"x": 60.2962, "y": 60.749} and r["to"]["x"] == 60.4462


def test_nudge_stops_pressing_beyond_the_limit_and_refuses_before_pressing():
    from innovatest_translator import impressions as I
    state, press, clock, pressed = _nudge_fakes(step=(0.0, -1.5))
    r = I.nudge(1, "down", 1.0, 5, state=state, press=press, sleep=lambda s: None, clock=clock)
    assert len(pressed) == 2 and "skipped" in r["presses"][-1] and r["moved_mm"]["y"] == -3.0
    for st, why in (({"on": True}, "overview"), ({"on": None}, "overview"), ({"busy": True}, "busy"),
                    ({"x": None}, "cannot be read")):
        state, press, clock, pressed = _nudge_fakes(**st)
        with pytest.raises(RuntimeError, match=why):
            I.nudge(1, "up", state=state, press=press, sleep=lambda s: None, clock=clock)
        assert pressed == []
    with pytest.raises(ValueError, match="direction"):
        I.nudge(1, "centre", state=state, press=press)


def test_nudge_still_moving_is_an_error():
    from innovatest_translator import impressions as I
    state, press, clock, pressed = _nudge_fakes(step=(30.0, 0.0), moves_for=200)
    with pytest.raises(RuntimeError, match="still moving"):
        I.nudge(1, "right", state=state, press=press, sleep=lambda s: None, clock=clock)


def test_nudge_checked_and_asked():
    from innovatest_translator import studies as S
    prof = {"limits": {}}
    assert S.check("n", {"kind": "nudge", "direction": "left_up"}, prof) == []
    errs = S.check("n", {"kind": "nudge", "direction": "centre", "hold_s": 3, "times": 9, "x": 1}, prof)
    assert any("direction" in e for e in errs) and any("hold_s" in e for e in errs) \
        and any("times" in e for e in errs) and any("unknown keys" in e for e in errs)
    assert "nudge" in S.GO_AHEAD_KINDS and "nudge" not in S.DEFAULT_KINDS
    q = S.question_text(["n"], {"n": {"kind": "nudge", "direction": "right", "times": 2}})
    assert "stage pad (right x2 (0.15 s))" in q and "indenter up" in q


def test_busy_impressions_refuses_a_test_and_a_nudge():
    """2026-12-22 11:58: for a minute after leaving the overview Method was disabled and START enabled."""
    link = _Link()
    link.busy = True
    with pytest.raises(RuntimeError, match="busy"):
        _bridged(link).check_ready({"kind": "hardness_test_remote", "scale": "HR15T"})
    with pytest.raises(RuntimeError, match="busy"):
        _bridged(link).nudge_ready()
    link.busy = False
    assert _bridged(link).nudge_ready()["on"] is False
    from pathlib import Path
    from innovatest_translator import runner
    src = Path(runner.__file__).read_text(encoding="utf-8")
    assert src.index("inst.nudge_ready()") < src.index("goahead.ask(")


def test_view_double_click_follows_the_stage_and_gives_mm_per_px():
    """2026-12-22 12:35: a double-click on the live view moves the stage to that spot (his colleague)."""
    from innovatest_translator import impressions as I
    pos = {"x": 60.82, "y": 61.05, "left": 0}
    t = [0.0]

    def state(pid):
        if pos["left"]:
            pos["x"], pos["y"], pos["left"] = round(pos["x"] + 0.1, 4), round(pos["y"] - 0.05, 4), pos["left"] - 1
        return {"on": False, "busy": False, "x": pos["x"], "y": pos["y"]}

    clicked = []

    def click(pid, fx, fy, cid):
        clicked.append(cid)
        pos["left"] = 2
        return {"view_px": [780, 624], "from_centre_px": [195, 78]}

    def clock():
        t[0] += 0.25
        return t[0]
    r = I.view_double_click(1, 0.5, 0.25, state=state, click=click, sleep=lambda s: None, clock=clock)
    assert r["view"] == "live" and r["moved_mm"] == {"x": 0.2, "y": -0.1} and clicked == ["cameraView"]
    r = I.view_double_click(1, 0.5, 0.25, state=lambda pid: {**state(pid), "on": True}, click=click,
                            sleep=lambda s: None, clock=clock)
    assert r["view"] == "overview" and clicked[-1] == "directShowCamera"      # 2026-12-22 12:55 (P7.3)
    assert r["mm_per_px"] == {"x": round(0.2 / 195, 6), "y": round(-0.1 / 78, 6)}
    with pytest.raises(ValueError, match="fx, fy"):
        I.view_double_click(1, 1.2, 0, state=state, click=click)
    with pytest.raises(RuntimeError, match="busy"):
        I.view_double_click(1, 0.1, 0, state=lambda pid: {"on": False, "busy": True, "x": 1, "y": 1}, click=click)


def test_goto_round_through_the_overview_keeps_the_move():
    from innovatest_translator import instrument
    st = {"on": False, "x": 60.0, "y": 60.0}
    calls = []

    def state():
        return {"on": st["on"], "busy": False, "x": st["x"], "y": st["y"]}

    def set_on(on):
        calls.append(("set", on))
        st["y"] += 51.94 if on else -51.94
        st["on"] = on
        return {"to": {"x": st["x"], "y": st["y"]}}

    def dbl(fx, fy):
        calls.append(("dbl", fx, fy))
        st["x"] += 3.0
        st["y"] -= 1.5
        return {"moved_mm": {"x": 3.0, "y": -1.5}}
    r = instrument.goto_round(state, set_on, dbl, lambda f, p: {"read": True}, None, "overview", 0.3, 0.15)
    assert calls == [("set", True), ("dbl", 0.3, 0.15), ("set", False)]
    assert r["moved_mm"] == {"x": 3.0, "y": -1.5} and r["kept"]["off_by_mm"] == 0.0 and not st["on"]

    def far(fx, fy):
        st["x"] += 12.0
        return {"moved_mm": {"x": 12.0, "y": 0.0}}
    with pytest.raises(RuntimeError, match="beyond 10"):
        instrument.goto_round(state, set_on, far, lambda f, p: {}, None, "overview", 0.9, 0)
    assert not st["on"]                                          # off again, whatever happened
    st["on"] = True
    with pytest.raises(RuntimeError, match="already on"):
        instrument.goto_round(state, set_on, dbl, lambda f, p: {}, None, "live", 0.1, 0)


def test_goto_checked_and_asked():
    from innovatest_translator import studies as S
    prof = {"limits": {}}
    assert S.check("g", {"kind": "goto", "fx": 0.5, "fy": -0.2}, prof) == []
    errs = S.check("g", {"kind": "goto", "view": "map", "fx": 2, "fy": "a"}, prof)
    assert any("view" in e for e in errs) and any("fx" in e for e in errs) and any("fy" in e for e in errs)
    assert "goto" in S.GO_AHEAD_KINDS and "goto" not in S.DEFAULT_KINDS
    q = S.question_text(["g"], {"g": {"kind": "goto", "view": "overview", "fx": 0.3, "fy": 0.1}})
    assert "to (0.3, 0.1) of the overview view" in q and "52 mm" in q


def test_goto_by_mm_picks_the_route_and_finishes_live():
    """2026-12-22 (P7): live 0.000718/0.000717 mm/px, overview 0.0993 mm/px; screen right +X, down -Y."""
    from innovatest_translator import instrument
    assert instrument.view_fraction("live", 0.1427, 0) == (round(0.1427 / (0.000718 * 390), 4), 0.0)
    assert instrument.view_fraction("live", 0, -0.1119)[1] > 0                      # down on screen is -Y
    assert instrument.live_reach(0.2, 0.15) and not instrument.live_reach(0.4, 0)
    st = {"on": False, "x": 60.0, "y": 60.0}
    calls = []

    def state():
        return {"on": st["on"], "busy": False, "x": st["x"], "y": st["y"]}

    def set_on(on):
        st["y"] += 51.94 if on else -51.94
        st["on"] = on
        return {"to": {"x": st["x"], "y": st["y"]}}

    def dbl(fx, fy):                       # the overview lands 0.04 mm short in X (its 0.1 mm pixels)
        calls.append(("overview" if st["on"] else "live", fx, fy))
        k = (0.0993, 0.0993) if st["on"] else (0.000718, 0.000717)
        mx, my = round(k[0] * 390 * fx - (0.04 if st["on"] else 0), 4), round(-k[1] * 312 * fy, 4)
        st["x"], st["y"] = round(st["x"] + mx, 4), round(st["y"] + my, 4)
        return {"moved_mm": {"x": mx, "y": my}}
    r = instrument.goto_steps(state, set_on, dbl, lambda f, p: {}, None, "auto", dx_mm=1.5, dy_mm=-0.5,
                              pictures=False)
    assert r["route"] == ["overview", "live"] and [c[0] for c in calls] == ["overview", "live"]
    assert abs(r["off_target_mm"]["x"]) < 0.002 and abs(r["off_target_mm"]["y"]) < 0.002 and not st["on"]
    calls.clear()
    r = instrument.goto_steps(state, set_on, dbl, lambda f, p: {}, None, "auto", dx_mm=0.1, dy_mm=0.05,
                              pictures=False)
    assert r["route"] == ["live"] and len(calls) == 1


def test_goto_by_mm_checked_and_asked():
    from innovatest_translator import studies as S
    prof = {"limits": {}}
    assert S.check("g", {"kind": "goto", "dx_mm": 1.5}, prof) == []
    assert any("not both" in e for e in S.check("g", {"kind": "goto", "dx_mm": 1, "fx": 0.1}, prof))
    assert any("beyond the live" in e for e in S.check("g", {"kind": "goto", "dx_mm": 1, "view": "live"}, prof))
    assert any("within ±10" in e for e in S.check("g", {"kind": "goto", "dy_mm": 12}, prof))
    assert any("nothing to move" in e for e in S.check("g", {"kind": "goto", "dx_mm": 0}, prof))
    q = S.question_text(["g"], {"g": {"kind": "goto", "dx_mm": 1.5}})
    assert "by X +1.5 mm, Y +0 mm" in q and "52 mm" in q
    q = S.question_text(["g"], {"g": {"kind": "goto", "dx_mm": 0.1}})
    assert "52 mm" not in q


def test_a_series_of_remote_tests_checked_and_asked():
    """2026-12-22: his aim, a sample's 3 Vickers and 1 Rockwell in one sitting; first, a series in one request."""
    from innovatest_translator import studies as S
    prof = {"limits": {"study_minutes_max": 30, "move_max_mm": 5}}
    assert S.check("v", {"kind": "hardness_test_remote", "scale": "HV0.3", "count": 3}, prof) == []
    assert S.step_of({"scale": "HV0.3"}) == {"x": 0.25, "y": 0.0} and S.step_of({"scale": "HR15T"})["x"] == 2.0
    for bad, why in (({"count": 6}, "count"), ({"count": 3, "step_mm": {"x": 0, "y": 0}}, "same spot"),
                     ({"count": 3, "step_mm": {"x": 6}}, "±5"), ({"count": 5, "step_mm": {"x": 4}}, "beyond 10"),
                     ({"count": 2, "step_mm": {"z": 1}}, "step_mm")):
        errs = S.check("v", {"kind": "hardness_test_remote", "scale": "HV0.3", **bad}, prof)
        assert any(why in e for e in errs), (bad, errs)
    sitting = {"m1": {"kind": "method", "scale": "HV0.3"},
               "v": {"kind": "hardness_test_remote", "scale": "HV0.3", "count": 3},
               "m2": {"kind": "method", "scale": "HR15T"}, "g": {"kind": "goto", "dy_mm": -2.0},
               "r": {"kind": "hardness_test_remote", "scale": "HR15T"}}
    assert S.validate(sitting, prof, order=["m1", "v", "m2", "g", "r"])["ok"]
    assert not S.validate(sitting, prof, order=["m1", "v", "m2", "r", "g"])["ok"]
    q = S.question_text(["m1", "v", "m2", "g", "r"], sitting)
    assert "v (3 tests)" in q and "X +0.25, Y +0 mm" in q and "by X +0 mm, Y -2 mm" in q


def test_a_series_runs_tests_with_moves_between(tmp_path):
    from innovatest_translator import runner

    class Inst:
        def __init__(self):
            self.log, self.x = [], 60.0

        def hardness_test(self, folder, scale, *a, **k):
            self.log.append(("test", round(self.x, 4), folder))
            return {"result": ["1", "180", scale], "export_row": {"row": {"X": str(self.x), "Y": "57.67"}},
                    "series": {"n": len([e for e in self.log if e[0] == "test"])}}

        def goto(self, folder, view, fx=None, fy=None, pictures=True, dx_mm=None, dy_mm=None):
            self.log.append(("goto", dx_mm, dy_mm))
            self.x += dx_mm
            return {"route": ["live"], "moved_mm": {"x": dx_mm, "y": dy_mm}, "off_target_mm": {"x": 0, "y": 0}}
    inst = Inst()
    r = runner._hardness_test_remote(inst, {"kind": "hardness_test_remote", "scale": "HV0.3", "count": 3,
                                            "_pictures_dir": str(tmp_path)}, lambda: False)
    assert [e[0] for e in inst.log] == ["test", "goto", "test", "goto", "test"]
    assert [t["at"]["x"] for t in r["tests"]] == ["60.0", "60.25", "60.5"] and r["series"] == {"n": 3}
    assert inst.log[0][2].endswith("test1") and len(r["moves"]) == 2
    with pytest.raises(instrument.Stopped):
        runner._hardness_test_remote(Inst(), {"kind": "hardness_test_remote", "scale": "HV0.3", "count": 2},
                                     lambda: True)


def test_method_answers_the_archive_question(monkeypatch, tmp_path):
    """2026-12-22 13:56 (P9.2): with tests in RESULTS, changing the method asks to save them into an archive."""
    I, u = _method_setup(monkeypatch, "153.7 HV 0.3")
    monkeypatch.setattr(I, "folder_of", lambda pid: tmp_path)
    (tmp_path / "Archive").mkdir()
    u.asks = True
    r = I.set_method(1, "HR15T", "save", "sample 12")
    assert r["scale"] == "HR15T" and r["archive"]["name"] == "sample 12" and u.typed == "sample 12"
    assert ("press", "wfYes", "WarningForm") in u.calls and ("press", "btnOk", "SaveArchive") in u.calls
    I, u = _method_setup(monkeypatch, "153.7 HV 0.3")         # 15:09: the form kept, hidden, in the tree after Ok
    monkeypatch.setattr(I, "folder_of", lambda pid: tmp_path)
    u.asks, u.kept = True, True
    u.on_ok = lambda: (tmp_path / "Archive" / "kept one.tar").write_bytes(b"x")
    r = I.set_method(1, "HR15T", "save", "kept one")
    assert r["scale"] == "HR15T" and r["archive"]["files"] == ["kept one.tar"]
    I, u = _method_setup(monkeypatch, "153.7 HV 0.3")
    monkeypatch.setattr(I, "folder_of", lambda pid: tmp_path)
    u.asks = True
    r = I.set_method(1, "HR15T", "discard")
    assert r["scale"] == "HR15T" and r["archive"] == {"archive": "discard"} and ("type",) not in u.calls
    I, u = _method_setup(monkeypatch, "153.7 HV 0.3")
    monkeypatch.setattr(I, "folder_of", lambda pid: tmp_path)
    u.asks = True
    with pytest.raises(RuntimeError, match="said neither .*Cancel pressed"):
        I.set_method(1, "HR15T")
    assert ("press", "wfCancel", "WarningForm") in u.calls and u.state["current"] == "153.7 HV 0.3"
    (tmp_path / "Archive" / "taken.tar").write_bytes(b"")
    I, u = _method_setup(monkeypatch, "153.7 HV 0.3")
    monkeypatch.setattr(I, "folder_of", lambda pid: tmp_path)
    with pytest.raises(RuntimeError, match="already in Impressions' Archive"):
        I.set_method(1, "HR15T", "save", "taken")
    assert u.calls == []


def test_method_archive_checked_before_the_question(tmp_path, monkeypatch):
    from innovatest_translator import studies as S
    prof = {"limits": {}}
    assert S.check("m", {"kind": "method", "scale": "HR15T", "archive": "save", "archive_name": "s 12"}, prof) == []
    assert any("archive_name" in e for e in S.check("m", {"kind": "method", "scale": "HR15T", "archive": "save"},
                                                     prof))
    assert any("archive_name goes" in e for e in S.check("m", {"kind": "method", "scale": "HR15T",
                                                                "archive_name": "x"}, prof))
    assert any("archive:" in e for e in S.check("m", {"kind": "method", "scale": "HR15T", "archive": "keep"}, prof))
    q = S.question_text(["m"], {"m": {"kind": "method", "scale": "HR15T", "archive": "save", "archive_name": "s 12"}})
    assert "Yes, saved as 's 12'" in q
    from pathlib import Path
    from innovatest_translator import runner
    src = Path(runner.__file__).read_text(encoding="utf-8")
    assert src.index("inst.method_ready()") < src.index("goahead.ask(") and "tests_before" in src
    from innovatest_translator import instrument
    monkeypatch.setenv("INNOT_MODE", "sim")
    sim = instrument.Simulated()
    monkeypatch.setattr(sim, "_path", lambda: tmp_path / "sim.json")
    sim._write(sim_scale="HV0.3", sim_results=[["1", "150", "HV0.3"]])
    assert sim.method_ready() == {"rows": 1, "shown": "HV0.3"}
    with pytest.raises(RuntimeError, match="said neither"):
        sim.set_method("HR15T")
    r = sim.set_method("HR15T", "save", "s 12")
    assert r["archive"] == {"archive": "save", "name": "s 12"} and sim.method_ready()["rows"] == 0


def test_greyed_autofocus_named_and_skipped_after_a_method():
    """2026-12-22 14:19 (P10.4): after a Rockwell test Autofocus is greyed out; the check read it as "covered by
    'IMPRESSIONS'" and refused a Vickers series that came after a method change in the same request."""
    link = _Link()
    link.af_enabled = False
    with pytest.raises(RuntimeError, match="greyed out"):
        _bridged(link).check_ready({"kind": "hardness_test_remote", "scale": "HR15T"})
    link.scale = "HR15T"
    _bridged(link).check_ready({"kind": "hardness_test_remote", "scale": "HV0.3", "_after_method": True})



def test_turret_to_10x_from_the_rockwell_indenter():
    """2026-12-22 15:35: after a Rockwell test Autofocus stays greyed; the turret is turned back to 10x by a click on
    its position on the wheel (the wheel turns: the tool in place at its bottom, read at 15:36)."""
    from innovatest_translator import impressions as I
    assert I.turret_offset(4, 5) == (39, 46)                  # measured 15:36: 5 at (38.7, 46.1)
    assert I.turret_offset(4, 9) == (-21, -56)                # 9 ("10x") at (-20.6, -56.5)
    assert I.turret_offset(4, 2) == (-59, 10)                 # 2 at (-59.4, 10.5)
    assert I.turret_offset(9, 9) == (0, 60)
    row = {"Method": "Rockwell", "Indenter": "HR", "IndenterSize": '1/16" Ball'}
    assert I.turret_now_from_row(row) == 4 and I.turret_now_from_row({"Objective": "2.5x"}) == 1
    assert I.turret_now_from_row({"Method": "Vickers", "Objective": "10x"}) == 9
    clicks, en = [], [False, False, True]
    t = [0.0]

    def clock():
        t[0] += 0.5
        return t[0]
    r = I.set_turret(1, "10x", row=row, click=lambda dx, dy: clicks.append((dx, dy)) or {},
                     af=lambda: {"enabled": en.pop(0) if en else True}, sleep=lambda s: None, clock=clock)
    assert clicks == [(-21, -56)] and r["from"] == "HR1/16" and r["to"] == "10x"
    r = I.set_turret(1, "10x", now="10x", click=lambda dx, dy: 1 / 0, af=lambda: {"enabled": True})
    assert r["changed"] is False
    with pytest.raises(RuntimeError, match="cannot tell"):
        I.set_turret(1, "10x", row={"Method": "Knoop", "Year": "2030", "Month": "1", "Day": "1", "Hour": "0",
                                    "Minute": "0", "Seconds": "0"},     # a test after innot's turn: the row again
                     click=lambda dx, dy: 1 / 0, af=lambda: {"enabled": False})
    with pytest.raises(RuntimeError, match="Autofocus not enabled"):
        I.set_turret(1, "10x", now="HR1/16", click=lambda dx, dy: {}, af=lambda: {"enabled": False},
                     sleep=lambda s: None, clock=clock)
    from innovatest_translator import studies as S
    assert S.check("t", {"kind": "turret", "to": "10x"}, {"limits": {}}) == []
    assert any("to:" in e for e in S.check("t", {"kind": "turret", "to": "HV"}, {"limits": {}}))
    assert "turn the turret to 10x" in S.question_text(["t"], {"t": {"kind": "turret", "to": "10x"}})


def test_a_series_after_a_method_change_counts_from_the_first_row(monkeypatch, chat_answers):
    """2026-12-22 17:05: RESULTS held one test at the start; the method change emptied it; the Vickers series then
    began after one row, so its first test was left out (n=2 of 3)."""
    from innovatest_translator import api, instrument
    from conftest import until
    monkeypatch.setenv("INNOT_MODE", "sim")
    instrument.Simulated()._write(sim_scale="HR15T", sim_results=[["1", "87.6", "HR15T"]])
    r = api.run_studies({"m": {"kind": "method", "scale": "HV0.3", "archive": "discard"},
                         "t": {"kind": "hardness_test_remote", "scale": "HV0.3", "sample_label": "brass 1"}},
                        order=["m", "t"], wait_s=0,
                        inline=True)
    q = until(lambda: api.study_status(r["request"]).get("awaiting_confirmation"))
    api.confirm(r["request"], "yes", q["question_id"])
    st = until(lambda: (lambda s: s if s["state"] in ("finished", "failed", "refused") else None)(
        api.study_status(r["request"])))
    assert st["state"] == "finished", st
    assert st["results"]["t"]["series"]["n"] == 1
    assert st["results"]["t"]["sample_label"] == "brass 1"            # kept with the test (2026.12.22.33)


def test_export_files_reuses_live_csv_and_overview_round_skips_bmp(tmp_path, monkeypatch):
    exp = tmp_path / "exp"
    exp.mkdir()
    (exp / impressions.LIVE_CSV).write_text('"sep=,"\nResult,Scale\n81.2,HR15T\n', encoding="utf-8")
    lc = impressions.live_csv(str(exp))
    monkeypatch.setattr(impressions, "csv_rows", lambda *a, **k: (_ for _ in ()).throw(AssertionError("re-parsed")))
    ef = impressions.export_files(str(exp), n=3, tail=1, _live=lc)
    assert ef["newest"][0]["file"] == impressions.LIVE_CSV and ef["newest"][0]["rows"] == 1
    assert ef["newest"][0]["last_rows"] == [{"Result": "81.2", "Scale": "HR15T"}]

    pic_calls = [0]
    s_on = {"on": False, "x": 60.0, "y": 60.0}

    def set_on(on):
        s_on["on"] = on
        return {"on": on, "changed": True, "to": {"x": 60.0, "y": 112.0 if on else 60.0}}

    out = instrument.overview_round(
        lambda: dict(s_on), set_on, lambda f, p: {"ok": True},
        lambda f, since: (pic_calls.__setitem__(0, pic_calls[0] + 1), {"path": "overview.png"})[1],
        str(tmp_path), pictures=True, overview_bmp=False,
    )
    assert pic_calls[0] == 0 and "overview_picture" not in out and out["returned"]["off_by_mm"] == 0


def test_wave2_single_pass_uia_test_state_dialogs_grid_and_find_live(monkeypatch):
    from innovatest_translator import uia

    class _El:
        def __init__(self, props, children=()):
            self.props = props
            self.children = list(children)
            self.subtree_calls = 0
            self.find_calls = []
            self.desc_calls = []

        def GetCachedPropertyValue(self, pid):
            return self.props.get(pid)

        def GetCachedChildren(self):
            return types.SimpleNamespace(Length=len(self.children), GetElement=lambda i: self.children[i])

        def BuildUpdatedCache(self, req):
            self.subtree_calls += 1
            return self

        def _walk(self, cid):
            for c in self.children:
                if c.props.get(2) == cid:
                    return c
                hit = c._walk(cid)
                if hit is not None:
                    return hit
            return None

        def FindFirstBuildCache(self, scope, cond, req):
            self.find_calls.append(cond)
            return self._walk(cond)

        def FindFirst(self, scope, cond):
            if scope == 4:
                self.desc_calls.append(cond)
            else:
                self.find_calls.append(cond)
            return self._walk(cond)

        def FindAllBuildCache(self, scope, cond, req):
            hits = [c for c in self.children if c.props.get(1) == 50032]
            return types.SimpleNamespace(Length=len(hits), GetElement=lambda i: hits[i])

    u = uia.UIA.__new__(uia.UIA)
    u.U = types.SimpleNamespace(TreeScope_Children=2, TreeScope_Descendants=4, TreeScope_Subtree=7,
                                UIA_WindowControlTypeId=50032)
    u.P = {"ProcessId": 0, "ControlType": 1, "AutomationId": 2, "Name": 3, "IsEnabled": 4, "IsOffscreen": 5, "ClassName": 6}
    u.ctypes = {50000: "Button", 50020: "Text", 50032: "Window", 50033: "Pane", 50008: "List", 50013: "RadioButton"}
    u.element, u.subtree = "elem", "sub"

    top_calls = [0]
    inner_status = _El({1: 50032, 2: "StatusForm", 5: True}, [_El({1: 50020, 2: "labStatus", 3: "Stale", 5: False})])
    main = _El({1: 50032, 2: "MainForm", 3: "IMPRESSIONS", 4: True, 5: False, 6: "Win"}, [
        _El({1: 50008, 2: "listViewResults", 5: False}),
        _El({1: 50000, 2: "btnStartTest", 3: "START", 4: True, 5: False}),
        _El({1: 50000, 2: "btnAutoFocus", 3: "AF", 4: True, 5: False}),
        _El({1: 50033, 2: "labResult", 5: False}, [_El({1: 50020, 2: "t", 3: "81.2 HR15T", 5: False})]),
        _El({1: 50020, 2: "lab2", 3: "HR15T", 5: False}),
        _El({1: 50020, 2: "labTitlePatternEditor", 3: "PATTERN EDITOR", 5: False}),
        inner_status,
    ])
    top_status = _El({1: 50032, 2: "StatusForm", 5: False, 6: "Win"}, [
        _El({1: 50020, 2: "labStatus", 3: "Applying preload", 5: False}),
    ])
    popup = _El({1: 50033, 2: "", 5: False, 6: "Win"}, [
        _El({1: 50033, 2: "Rockwell", 5: False}, [_El({1: 50013, 2: "btnHRC", 4: True, 5: False})]),
    ])
    els = [main, top_status, popup]

    def get_tops(scope, cond, req):
        top_calls[0] += 1
        return types.SimpleNamespace(Length=len(els), GetElement=lambda i: els[i])

    u.auto = types.SimpleNamespace(
        ControlViewCondition="cv",
        CreatePropertyCondition=lambda prop, val: val,
        CreateAndCondition=lambda a, b: (a, b),
        GetRootElement=lambda: types.SimpleNamespace(FindAllBuildCache=get_tops),
    )
    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: u))

    # 1. Single-pass test_state(): 1 _top_elements call, no dialog_windows, detects visible top StatusForm
    monkeypatch.setattr(u, "dialog_windows", lambda *a, **k: (_ for _ in ()).throw(AssertionError("called dialog_windows")))
    ts = impressions.test_state(99)
    assert top_calls[0] == 1 and ts["testing"] is True and ts["progress"] == "Applying preload"
    assert ts["results"]["current"] == "81.2 HR15T" and ts["start"]["enabled"] is True

    # Hidden top StatusForm is ignored (even though MainForm has an inner StatusForm)
    top_status.props[5] = True
    top_calls[0] = 0
    ts2 = impressions.test_state(99)
    assert top_calls[0] == 1 and ts2["testing"] is False and ts2["progress"] is None

    # 2. Single-pass dialogs(): 1 _top_elements call, finds PatternEditor without calling find_many
    monkeypatch.undo()
    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: u))
    monkeypatch.setattr(u, "find_many", lambda *a, **k: (_ for _ in ()).throw(AssertionError("called find_many")))
    top_calls[0] = 0
    dlgs = impressions.dialogs(99)
    assert top_calls[0] == 1 and "PatternEditor: PATTERN EDITOR" in dlgs

    # 3. _grid_buttons() skips MainForm (zero subtree caching on MainForm)
    main.subtree_calls = 0
    grid = impressions._grid_buttons(u, 99, "Rockwell")
    assert grid == {"btnHRC": {"enabled": True, "set": False}} and main.subtree_calls == 0

    # 4. Lightweight start_state() queries only btnStartTest, never test_state
    monkeypatch.undo()
    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: u))
    monkeypatch.setattr(impressions, "test_state", lambda pid: (_ for _ in ()).throw(AssertionError("called test_state")))
    main.find_calls.clear()
    st = impressions.start_state(99)
    assert st == {"found": True, "enabled": True, "name": "START"} and main.find_calls == ["btnStartTest"]

    # 5. _find_live() short-circuits MainForm directly and checks popups before MainForm for non-MainForm window
    popup.desc_calls.clear()
    main.desc_calls.clear()
    assert u._find_live(99, "btnAutoFocus", window="MainForm").props[2] == "btnAutoFocus"
    assert popup.desc_calls == []
    assert u._find_live(99, "btnHRC", window="Rockwell").props[2] == "btnHRC"
    assert popup.desc_calls == ["Rockwell"] and main.desc_calls == []


def test_wave2_real_click_check_cover_and_set_method_labresult(monkeypatch):
    from innovatest_translator import uia
    calls = []

    class _FakeClickUIA:
        def real_click(self, pid, cid, window=None, check_cover=False):
            calls.append(("real_click", cid, window, check_cover))
            if cid == "btnStartTest":
                raise uia.CoveredError("Firefox")
            return {"hwnd": 7, "pointer": [10, 20]}

    monkeypatch.setattr(impressions.os, "name", "nt", raising=False)
    monkeypatch.setattr(uia.UIA, "get", classmethod(lambda cls: _FakeClickUIA()))
    monkeypatch.setattr(impressions, "main_window", lambda pid: (_ for _ in ()).throw(AssertionError("used pywinauto")))
    monkeypatch.setattr(impressions, "autofocus_state", lambda pid: {"found": True, "enabled": True})
    monkeypatch.setattr(impressions, "start_state", lambda pid: {"found": True, "enabled": True})

    r = impressions.press_autofocus(1, how="click")
    assert r["by"] == "click" and r["pointer"] == [10, 20]
    assert calls == [("real_click", "btnAutoFocus", "MainForm", True)]

    with pytest.raises(RuntimeError, match="covered by 'Firefox'"):
        impressions.press_start(1, how="click")

    # set_method() shows() uses u.find(pid, "labResult", subtree=True) without polling full test_state
    I, u = _method_setup(monkeypatch, "0.0 HV 0.5")
    ts_calls = [0]
    orig_find = u.find

    def find_with_lab(pid, cid, subtree=False):
        if cid == "labResult":
            return _node("labResult", [_node("t", typ="Text", name=u.state["current"])])
        return orig_find(pid, cid, subtree)

    u.find = find_with_lab
    monkeypatch.setattr(I, "test_state", lambda pid: (ts_calls.__setitem__(0, ts_calls[0] + 1),
                                                      {"testing": False, "results": {"current": u.state["current"]}})[1])
    res = I.set_method(1, "HRC")
    assert res["changed"] and res["scale"] == "HRC" and ts_calls[0] == 1       # initial check only, never polled


def test_wave2_preflight_cache_readonly_runner_and_studies_import(monkeypatch, tmp_path):
    # 1. Bridged.preflight() deduplicates overview_state/test_state/start_clear/autofocus_clear, clears on exit
    link = _Link()
    seen_verbs = []
    orig_call = link.call
    link.call = lambda verb, args=None, timeout_s=30: (seen_verbs.append(verb), orig_call(verb, args, timeout_s))[1]
    b = _bridged(link)
    with b.preflight():
        b.nudge_ready()
        b.method_ready()
        b.check_ready({"kind": "hardness_test_remote", "scale": "HR15T"})
        b.method_ready()
        b.check_ready({"kind": "hardness_test_remote", "scale": "HR15T", "_after_method": True})
    assert seen_verbs == ["overview_state", "test_state", "start_clear", "autofocus_clear"]
    b.method_ready()                                             # outside preflight(): live call again
    assert seen_verbs.count("test_state") == 2

    # 2. Runner skips before/after snapshot() for read-only requests and _diagnostics reuses snap["dialogs"]
    from innovatest_translator import runner
    snap_calls, dlg_calls = [0], [0]

    class ReadOnlyFake(instrument.Instrument):
        def status(self):
            return {"reachable": True, "why": "ok"}

        def snapshot(self):
            snap_calls[0] += 1
            return {"reachable": True, "dialogs": ["Warn"]}

        def dialogs(self):
            dlg_calls[0] += 1
            return ["Warn"]

        def read(self, folder, pictures=True):
            return {"dialogs": [], "results": {"rows": []}}

    fake = ReadOnlyFake()
    diag = runner._diagnostics(fake, {"kind": "diagnostics"}, lambda: False)
    assert diag["dialogs"] == ["Warn"] and snap_calls[0] == 1 and dlg_calls[0] == 0

    from innovatest_translator import api
    monkeypatch.setattr(instrument, "connect", lambda: fake)
    monkeypatch.setattr(runner.profile, "load", lambda: {"reviewed": True, "operator": {"answer_wait_min": 5}})
    req_dir = api.STORE.create({"r": {"kind": "read"}}, ["r"], "test")
    snap_calls[0] = 0
    st = runner.run(req_dir)
    assert st["state"] == "finished" and snap_calls[0] == 0 and dlg_calls[0] == 0

    # 3. studies.check("goto") does not import instrument.py
    import subprocess
    code = ("import sys; from innovatest_translator import studies as S; "
            "assert S.check('g', {'kind': 'goto', 'dx_mm': 0.1}, {'limits': {}}) == []; "
            "assert 'innovatest_translator.instrument' not in sys.modules")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, encoding="utf-8", check=False)
    assert r.returncode == 0, r.stderr


def test_a_press_is_never_retried_on_a_type_error():
    """2026.12.22.38 retried a press without check_cover on any TypeError, also one raised inside the press."""
    from innovatest_translator import impressions as I, uia
    presses = []

    class U:
        def real_click(self, pid, cid, window=None, check_cover=False):
            presses.append(cid)
            raise TypeError("inside the press, after its mouse-up")

        def covered_by(self, pid, cid, window=None):
            return None
    with pytest.raises(TypeError):
        I._click_checked(U(), 1, "btnStartTest", "real_click", lambda c: c)
    assert presses == ["btnStartTest"]

    class Old:                                  # no check_cover: a cover check first, then one press
        def point_click(self, pid, cid, window=None):
            presses.append(cid)
            return {}

        def covered_by(self, pid, cid, window=None):
            return "Data (D:)"
    presses.clear()
    with pytest.raises(RuntimeError, match="covered by Data"):
        I._click_checked(Old(), 1, "btnStartTest", "point_click", lambda c: f"covered by {c}")
    assert presses == []
    assert I.takes(uia.UIA.real_click, "check_cover") and not I.takes(Old().point_click, "check_cover")


def test_the_sample_overview_is_never_run_twice(tmp_path):
    from innovatest_translator import runner
    rounds = []

    class Inst:
        def turret_now(self):
            return {"position": 9, "autofocus_enabled": True}

        def focus(self, stopped):
            return {}

        def overview(self, folder, pictures=True, overview_bmp=True):
            rounds.append(overview_bmp)
            raise TypeError("inside the round, the stage moved")
    with pytest.raises(TypeError):
        runner._sample(Inst(), {"kind": "sample", "vickers": {"scale": "HV0.3"},
                                "_pictures_dir": str(tmp_path / "run_x" / "pictures" / "p")}, lambda: False)
    assert rounds == [False]
