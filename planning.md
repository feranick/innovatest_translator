# innot: planning

What is decided, what is next, and what was found at the instrument (with the date and the request id), newest last.

## 0. The infrastructure (NEW_TRANSLATOR.md steps 1-7)

### 0.1 Generated at labt 2026.12.12.7 (2026-12-12)

- **Regenerated, not updated.** The project generated on 2026-12-11 (labt 2026.12.10.20) was never committed, was
  byte-identical to that template's output (nothing hand-edited) and had lost its `.github/workflows`. labt's template
  has since gained the Windows installer, the session window with its desktop-session bridge, `innot probe`,
  `innot connect` and `tests/this_instrument.py`, so the project was generated again from labt **2026.12.12.7** with the
  same answers, plus `software: Impressions` (new question) and `version: 2026.12.12.1` (the first commit's date).
  `NEW_TRANSLATOR.md` copied at the same tag.
- Port **8933** (labt's list: ls6t 8643, phnt 8773, dsxt 8873, ftirt 8913, instront 8923).
- **Checked off the PC** (Linux, Python 3.14.6): `pytest` 51 passed (the template's 49, the NSIS test included with
  makensis 3.09, and innot's own 2 in `tests/test_innot.py`); on the simulator `innot validate`, `run`, `confirm ... yes`
  and `study-status` gave `finished` with the set-up put back (request `20261212_201613_899_9807`); every dependency
  (labt's, the MCP SDK's, pywin32, numpy) has a cp314 `win_amd64` wheel, so the installer's offline install step will
  resolve.
- **Not checked off the PC:** the setup itself (`installer/build_installer.py` needs python.org's embeddable Python,
  which the build here could not download). The release workflow builds it, installs it silently, runs the bridge and
  a request on the simulator, updates over it and uninstalls it, on GitHub's Windows runner, at the first tag.
- Instrument-specific so far: `winsetup.instrument_checks` looks for Impressions' `hardnessTester.exe` (`D:\Impressions`
  on this tester, then `C:\Impressions` and Program Files; `INNOT_IMPRESSIONS` overrides) and logs its file version; a
  missing Impressions is a warning, so the runner's install exits 2 as the workflow expects. `release.yml`: the client's
  keywords.

### 0.1.1 labt 2026.12.14.1 (2026-12-14)

From instront's findings at its instrument, fixed in labt (labt's chat): labt's `winsetup` makes a scheduled task's
working folder before registering it (`start_in_desktop`, `register_at_logon`), else starts it in the install folder
with a warning: without it the bridge's first start over SSH on a new account fails (0x8007010B), as innot's would.
The template's `api.instrument()` lists `status()`'s own warnings at the top level, then the dialogs'. innot moved:
the pin in `pyproject.toml` (the release workflow's `client.yml@client-v1` builds it) and `copier update` (two
conflicts, both innot's lines kept: the pywinauto dependency, the changelog). Folded into **2026.12.14.1** with the
first probe, which was never tagged as 2026.12.12.2.

### 0.1.2 labt 2026.12.15.4 (2026-12-15)

labt's access decision (its planning.md section 12): the PC's log-on is the check. Every account is recorded when its
session starts, allowed or refused; the admin page's Users lists them (*new* since Mark all reviewed, refusals with
their reason), and an account's own row overrides the defaults either way (Own row starts it as a copy). The review
time is kept in its own file, not the policy. The setup puts innot session on the common desktop (a new choice, on).
Nothing of innot's own changed: the pin and `copier update` (the same two conflicts as 0.1.1, resolved the same way).
For P0.4 at the tester: an account that has paired shows on the admin page's Users.

### 0.1.3 labt 2026.12.16.1 (2026-12-16)

From duettat: `innot connect` from the installed setup prints `innot-mcp` (the PATH entry, as the installer's
connect.txt), a pip install the full `python.exe` form; every `instrument` and `study_status` answer carries labt's
reporting note (each value by itself: no cause, no link between values, no "as expected"). innot's own line,
`studies.REPORTING`, stays empty until a kind returns Impressions' values; then a candidate: a hardness value with its
scale exactly as Impressions writes it (HV0.3, HRC...), never converted to another scale unless Impressions gave the
conversion. The check (GUIDE.md): in a new chat, ask for the instrument's state and read the answer for any link or
cause; for innot, at P1 on the tester. `copier update`: the same two conflicts as 0.1.1, resolved the same way.

### 0.1.4 labt 2026.12.16.3 (2026-12-16)

`copier update` no longer touches `CHANGELOG.md`, `planning.md` or `README.md` (copier's skip list), and
`pyproject.toml` keeps a fixed line under labt's pin ("the instrument's own libraries go below this line"): innot's
libraries (pywinauto) sit below it, so a pin move merges. This update's `pyproject.toml` conflict was the last (the
one-time move to that layout). innot's own reporting bullets will go in `studies.REPORTING_RULES` (none yet: 0.1.3).
**A pin move:** `copier update --vcs-ref <labt tag> -d labt_version=<labt tag>` (an update keeps the previous answer
for `labt_version` otherwise, and the pin stays).

### 0.2 Next, in order (step 6, then 7)

1. The commit command tags **2026.12.12.1** (2026.12.14.1 adds the first probe: `TESTING.md` P0 and P1): the `tests` and `release` workflows; the release must carry
   `innot-setup-2026.12.12.1.exe` and `labt-client-innot`.
2. At the tester's PC, as an Administrator: the setup; `install.log` should name Impressions and its version (1.0).
3. Windows' OpenSSH Server on that PC, his key authorized; `innot connect` prints the Claude app's entry; a chat runs
   `examples/studies.json` on the simulator (`INNOT_MODE=sim`), the go-ahead answered in the chat
   (`operator.chat_answers`, `innot profile`).
4. `innot admin init`, the profile reviewed (`innot profile set reviewed true`), `innot admin`.
5. Step 7: `innot session` in the account where Impressions runs; `innot bridge start` / `status` / `ping` from SSH.
   `ping` answers from the start; `status` answers once `instrument.local()` reaches Impressions (step 8 onward).

### 0.3 The tester's PC without administrator rights (2026-12-17)

**Found:** the tester PC's administrator account is locked: no setup (it installs to Program Files, as an
Administrator), no OpenSSH Server, no firewall rule. What works without administrator rights, and what does not:

| | Without an administrator | Why |
|---|---|---|
| innot from a copy of the repository, in that account | yes | Python 3.14 from python.org installed for that account only; a venv; `python installer/labt.py install`; `pip install -e .` (NEW_TRANSLATOR.md step 4) |
| `innot session`, the bridge, the go-ahead and STOP at the PC | yes | a window in that account's desktop, where Impressions runs; nothing listens beyond the PC |
| A chat **on the tester's PC** (the Claude desktop app, its MCP entry the venv's `innot-mcp.exe`) | yes | Claude installs for one account without administrator rights (without Cowork); the MCP server is a local process, no network. This is phase 4's single mode |
| `innot probe`, phases 1-4 (TESTING.md P1, ...) | yes, at the PC | through the session window's bridge |
| A chat **from another computer** (SSH, or labt-client pairing on port 8933) | **no** | a connection into the PC needs a listening port the firewall lets in: a rule only an administrator adds (or the OpenSSH Server, also an administrator's install) |
| The facility (`innot admin init` in `C:\ProgramData\innot`, the admin page, users' sessions) | not useful | its point is other computers reaching the PC |

**Not done:** a connection the PC opens outward to a relay, so that other computers reach it around the firewall. The
firewall and the locked account are the PC owner's controls (the facility's IT, or Innovatest's set-up of the
tester): access from other computers is theirs to allow, with one firewall rule (TCP 8933) or the OpenSSH Server.

**Open:** (1) who holds the tester PC's administrator account, and whether they will run the setup once, or add the
rule; (2) whether labt's setup should offer a per-account install (no administrator: `%LOCALAPPDATA%\innot`, the
account's PATH and Start menu, no firewall or facility choices), so the repository copy is not a second install path
(NEW_TRANSLATOR.md step 6: one install path on the PC). Every translator on a locked PC needs it: labt's chat;
(3) whether Impressions runs elevated: a bridge without administrator rights cannot drive an elevated window (Windows'
UIPI), so check it at P1.

## 1. The control surface

### 1.0 This tester (from the manuals and a copy of the tester's `D:\Impressions`, 2026-12-12; to confirm at the PC)

| | |
|---|---|
| Instrument | **NEMESIS 5100G2/A** (Impressions' log, "Product type"); the manual covers the NEMESIS 5100G2. The template's answer says "Nemesis 5100GS2" (Q1) |
| Software | **IMPRESSIONS 4, version 4.9.2.2** (its log), program `D:\Impressions\hardnessTester.exe`: a .NET WinForms application with DevExpress 19.2 controls (OpenCV, VTK, TensorFlow Lite for Brinell). It has its own user levels (3) and logins |
| PC | the tester's own embedded PC (i7-7600U, Windows 10, touch screen 1920x1080; RJ45 Ethernet, Wi-Fi, 4 USB, RS232 for the XY stage). It is the instrument PC: the setup goes on it |
| Hardware link | Impressions drives the tester's electronics over serial (`COM4`, "LCA"), its IDS uEye camera, GPIOs (laser, emergency switch, buttons) and the motorized XY stage over RS232 |

### 1.1 What Impressions offers, in GUIDE.md's order

| Order | Surface | What it offers | What it costs |
|---|---|---|---|
| 1. SDK / API | **a robotic interface, undocumented to us** (1.1.1) | no public SDK or API; Innovatest integrates with robots, MES and ERP on request; the program has a `RoboticInterfacePort` setting and network endpoints | its protocol is Innovatest's private documentation: asked of Innovatest's App Support (Q5); whether it is on here: the first probe (P1.2) |
| 2. Its files | **programs** `Programs\*.prg` (plain XML: scales, dwell times, limits); **exports** CSV and Q-DAS (AQDEF or DFD/DFX) to an export path, which may be a network folder, optionally clearing the batch after export; reports PDF and XLSX; **each indent's force-depth curve** `Data\<scale>\<time>.xml` (Time, Force, Depth) beside its image | results read back from exports and curves; nothing a test can be started by. **Never written by innot:** `settings.db`, `Data\*.db`, `counters.db`, test patterns `.pat` (encrypted, each guarded by an `.md5`) |
| 3. UI | Impressions' window by UI Automation, as dsxt's DSX-BSW | anything a person does; dsxt's cost (discovery, controls per version); how much of DevExpress 19.2's WinForms controls UI Automation sees is the first probe (Q4) |
| Never | the tester's serial protocol on `COM4` | would bypass Impressions' own checks; the tester's manual forbids changes to its programmable control |

#### 1.1.1 Innovatest's integration, and what the program holds (2026-12-12)

- **Innovatest's own pages** (checked 2026-12-12): no public API or SDK is named. The *Data Output and Report
  Generator* module exports PDF, CSV and XML ("custom XML or proprietary export formats") to USB, local or network
  folders, with "automated data transfer to external inspection systems"; ERP and MES integration is optional;
  "robotic system connectivity" is listed among bespoke solutions; a *BAR | QR code* module loads sample data from a
  scan; Q-DAS compatibility. No protocol (TCP/IP, OPC-UA, PLC) is named there: an AI summary he relayed named them,
  but Innovatest's pages do not, so they are unconfirmed.
- **The program itself** (Impressions 4.9.2.2, its .NET metadata): a machine setting **`RoboticInterfacePort`**,
  among the hardware settings (beside `HasVibrationSensor`, `QdasCatalogFile`), and the networking it would use
  (`IPEndPoint`, `RemoteEndPoint`, `SetRemote`, `MessageReceived`; also `SerialPort` with `Handshake`, and a
  `BarQrScanner`). No user-interface text names it in the English language file: a service-level setting. Its value
  here is in the encrypted `settings.db`. Its protocol is not reverse-engineered from the program: Innovatest's
  documentation is asked for (Q5).
- **The route, until that documentation arrives:** dsxt's shape: the bridge in Impressions' desktop session (the
  template's, as generated) reading Impressions' windows by UI Automation, with results read from its export and curve
  files. If the robotic interface is documented and enabled, it becomes tier 1 (GUIDE.md section 3: an API first) and
  UI Automation only fills its gaps.

What moves on the tester: the test head (Z, the load applied through the indenter), the turret (indenters and
objectives), the focus and the motorized XY stage. An indentation, a stage or turret move needs the go-ahead.
Calibration, user levels, the tester's settings ("tweaks") and Impressions' service functions stay a person's alone
(to confirm with the instrument's owner).

### 1.2 Questions

| # | Question | Answered by |
|---|---|---|
| Q1 | The instrument's name: "Nemesis 5100GS2" (the answers) or "NEMESIS 5100G2" (the software and the manual)? A copier answer: `copier update -d instrument_name=...` changes it everywhere | him |
| Q2 | May an administrator install on the tester's PC, and may it run Windows' OpenSSH Server (the chat's way in over SSH)? | him / the facility |
| Q3 | Which Windows account runs Impressions, and does it log in by itself? The session window and bridge must run in that desktop session | at the PC |
| Q4 | Does UI Automation see Impressions' controls (DevExpress 19.2) with names and automation ids? | the first probe, a bridge verb |
| Q5 | **Partly answered (1.1.1):** Impressions 4.9.2.2 has a robotic interface (`RoboticInterfacePort`); Innovatest documents it privately. Its protocol, commands, what it reports, and whether this tester's licence enables it | Innovatest App Support (with the serial number and Impressions' version), and P1.2 |
| Q6 | The export path and format set in Impressions, and "Clear measurements after export" | at the PC |
| Q7 | The vendor documents: kept out of git (`docs/vendor/README.md`) unless their terms allow a copy | him |

### 1.3 The first probe (2026.12.14.1, to run at the PC: TESTING.md P1)

`innot probe`, through the bridge, reads only: Impressions' process, program and version; its sockets (whether it
listens: the robotic interface); its top-level windows and their control trees as UI Automation and Win32 see them
(depth 6, at most 600 controls each, with the seconds it took); the newest files in `Data`, `Programs`, `Archive`.
`innovatest_translator/impressions.py`; pywinauto (UI Automation and Win32 backends, an established library) rather
than a reader of innot's own. dsxt has a fast UI Automation reader of its own (`dsx_translator/uia.py`: one cached
request per window): if innot keeps UI Automation, that reader belongs in labt for both (said to labt's chat).

The real instrument (`instrument.Impressions`) is read only: `wait` and `move` refuse ("read only on the tester so
far"); `connect()` reaches it through the bridge (`instrument.Bridged`); the bridge's heartbeat says whether
Impressions runs (the process table: never a window walk). `dialogs()` is provisional until P1 shows how a dialog
appears.

## 2. The study kinds

TEMPLATE: the kinds a person will ask for, their keys and units, which need the go-ahead.

## 3. Phases at the instrument

TEMPLATE: each phase written down before it is run (GUIDE.md, section 7).
