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

### 0.1.5 labt 2026.12.17.7 (2026-12-17)

The first pin move on the fixed line (0.1.4): no conflict. It brought `innot view` (labt's view window, beside the
session window): it draws what `viewer.collect()` returns, read only from files, never Impressions. innot's own
`collect()` says "no data yet" for now; the natural data later: Impressions' force-depth curve of the running or
newest indent (`Data\<scale>\<time>.xml`: Time, Force, Depth, 1.2), once a kind makes indents. A view window from an
older installation says so in its footer and is replaced by the next `innot view`. Checked: 69 tests, and the window
tests under a virtual display (`innot view --check`: Tk 9.0, a window made and destroyed).

### 0.1.6 labt 2026.12.18.1 (2026-12-18)

From duettat: `innot-mcp` now reports innot's version in `serverInfo` (checked: `{'name': 'innot', 'version': ...}`
in answer to `initialize`); a map's unit is drawn above its colour bar (no maps in innot yet). No conflict, 74 tests.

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

### 0.3 The tester's PC: only D: keeps what is written (2026-12-17, corrected twice the same day)

**Found:** administrator rights exist on the tester's PC, but a write filter resets **C:** at every reboot, and it
cannot be turned off or given exceptions by us. **D: keeps what is written** (Impressions' data in
`D:\Impressions` lasts). So at each boot everything innot or Windows keeps on C: is back as delivered: Program
Files, the registry (PATH, machine variables, firewall rules), services (OpenSSH Server), scheduled tasks, Startup
folders, every account's home (`~\innot`, `~\innot_runs`), `C:\ProgramData`, and apps installed for an account
(the Claude desktop app).

**Consequences:** the setup as it installs today does not last a reboot; SSH and a chat on the PC itself (the Claude
app) do not either; nothing on C: can start innot at log-on. What can last: files on D:, run by a person after each
boot.

**The route: the session window as the gateway, run from D:, with today's setup** (his first idea):

- **The setup, installed to `D:\innot`** (its directory page). Its Python is python.org's embeddable one (its
  `._pth`, every package in its own `Lib\site-packages`, no registry) and its commands call it by a relative path
  (`"%~dp0..\python\python.exe"`), so the folder runs with nothing on C:. What the setup also writes on C: (PATH,
  Start menu, registry, the rule) is forgotten at the next boot, harmlessly. `connect.txt` is written beside it.
- **`D:\innot\bin\innot-start.cmd`, in the setup (2026.12.17.3), run by a person after each boot:** innot's
  folders beside the installation (`D:\innot-data\home`, `\runs`, `\facility`, from its own place, so its
  elevated part finds the same ones); **one UAC prompt** for what needs an administrator: the firewall rule for TCP
  8933 (gone at each boot) and, the first time only, `innot admin init` on D: and the admin page, to allow the
  account; then `innot session` with `pythonw.exe` (never elevated, nor its bridge), and a check: the network's
  category, whether the port listens, this PC's own HTTPS answer,
  and the command for the test from another computer. Refuses to run from Program Files (an ordinary PC: the Start
  menu's session). Its test: TESTING.md P0.T.
- Chats from other computers pair through labt-client (the port and the session window: nothing else).
- **Updates:** the setup again, choosing `D:\innot` each time (after a reboot it offers Program Files).
- **The session's address: `brkrspc-hrdnss.mit.edu`** (2026-12-18): the tester's name in MIT's DNS (10.53.0.250), set
  with `innot-start.cmd elevated-address` in an administrator's PowerShell; `curl -k https://brkrspc-hrdnss.mit.edu:8933/`
  from his Mac answered with innot's panel page; a chat paired with that line.

**At the tester, 2026-12-17 (innot 2026.12.17.4, TESTING.md P0.T):** T1 passed (the setup in `D:\innot`); T2
passed (one UAC prompt; `admin init` made `D:\innot-data\facility` with its policy and certificate; the admin page
allowed the account); T3: the session window opened (account `DESKTOP-VIF98CB\HardnessTester`, line
`desktop-vif98cb.mit.edu:8933 ...`, "unsupervised runs allowed", innot 2026.12.17.4, labt 2026.12.17.7) and listened
on 8933, but **the network's category is Public**, which the rule (Domain, Private) did not cover; Windows also asked
about `pythonw.exe` (its own firewall question); `curl.exe` is missing (a Windows 10 older than the builds that ship
it). T4 failed: `curl` from his Mac hung (dropped by the firewall). **Fixed in 2026.12.17.5:** the rule is for innot's
`pythonw.exe` on TCP 8933 on every network category, after removing any earlier rule for that program (a Cancel on
Windows' question adds a block rule, which wins); the local check uses innot's Python (`portcheck`). Workaround
until then: the same three `netsh` commands by hand, as an administrator. **With them, T4 passed** (2026-12-17 15:46:
`curl -k https://10.53.0.250:8933/` from his Mac answered with innot's panel page): the session window is the gateway,
through the PC's firewall and MIT's network. **The PC's Windows name is not in MIT's DNS** (`DESKTOP-VIF98CB`, `desktop-vif98cb.mit.edu`: the session line's name,
not resolved from the Mac). **A DNS name to try: `brkrspc-hrdnss.mit.edu`** (his, 2026-12-17: the PC's registered
name, to confirm it resolves to 10.53.0.250 and answers). The session's address is set on the admin page (For users;
the policy's `address`, in `D:\\innot-data\\facility`, so it lasts; labt lists it in the session's certificate): that
DNS name if it answers (it outlasts a DHCP change), else `10.53.0.250`. `innot-start.cmd admin` opens that page on D:'s
facility (an administrator's own Command Prompt would look in `C:\\ProgramData`), but **the tester has no browser registered** (only `D:\\FirefoxPortable`, which Windows does not open for it, and nothing can be installed on C:): `innot-start.cmd address NAME-OR-IP` (2026.12.17.6) does what the page's Save does, labt's `set_address`, without the page. Next: T5 (a chat paired through labt-client), then T6.

**No start script, since 2026.12.18.3** (his request, 2026-12-18): every innot process sets innot's folders itself
when its installation is outside Program Files (`dataroot.py`, on importing the package: `D:\innot` ->
`D:\innot-data`), and `innot session` asks for the firewall rule itself (`firewall.py`: one UAC prompt when the rule
for TCP 8933 on Public networks is missing, at most once per boot, the session going on whatever the answer). The
setup also puts an "innot session" shortcut in `D:\innot` itself, which outlasts a reboot. `innot-start.cmd` stays
for the first time (`admin init`) and for `address`. Test: TESTING.md T7.

**labt's answer (2026-12-18):** the folders (`dataroot`) and the shortcut in the install folder stay in innot (labt
has no write-filter support), with their hooks where they are (the end of `__init__.py`, the start of
`session.main()`, a separate `.nsi` section: no template lines touched, so `copier update` merges them). The per-boot
UAC ask stays in innot. The rule itself not covering Public networks, and the block rule left by a Cancel on Windows'
question about `pythonw.exe`, are labt's to fix (the setup's rule, `tls.firewall_command`, the admin page's check),
waiting for Nicola's OK on covering Public networks. Once labt has it, `firewall.ensure()` keeps only the reboot case
(the rule lost at boot), with labt's commands. **Done in labt 2026.12.18.2, innot 2026.12.18.5:** the setup's rule on every network,
for the setup's `pythonw.exe` and `python.exe`; `firewall.ensure()` asks for the same rules (labt's commands), when
labt's check finds a problem (a block rule included). **After a reboot (2026-12-18 13:44, innot 2026.12.18.4):** the session from the shortcut
in `D:\innot` found its folders and paired from his Mac with **no UAC prompt**: the firewall step found nothing
missing. That the rule outlasts a reboot (the firewall's settings not reset with the rest of C:) is likely, not
known: 2026.12.18.6 records the step's answer (`session_start.json`, shown by `diagnostics`). **Second reboot (14:14, innot 2026.12.18.6):** the rule did **not** outlast it (labt's check: "no
firewall rule allows the port"; Windows asked about pythonw.exe, he allowed it), but innot's "asked this boot" marker
in `%TEMP%` did, so innot asked nothing. 2026.12.18.7 keys the marker to the boot time and waits for the UAC answer
before the session listens. **Third reboot (14:36, innot 2026.12.18.7):** the step asked and the port was open after it, with no
prompt on screen (this account is elevated without one), and no Windows question. **Open:** after a boot, each UI
Automation read of Impressions took about 90 s for some minutes (91.69 s, then 90.76 s; 0.79 s at 14:44); a request
then waits minutes or is refused with "dialogs could not be read". To decide: the session showing "reading Impressions
for the first time" until its first read returns, and requests refused with that reason meanwhile, rather than the
dialog wording. **Decided, 2026.12.18.8:** that, with the session reading again until a read takes under 10 s
(at most 15 minutes). **At the tester (15:15, after a reboot):** reads 91.01, 90.88, 90.88, 90.88, 70.26, 0.94 s:
about 7 minutes; requests refused at once meanwhile. The equal 90.88 s suggest a fixed wait inside each read (something
that does not answer and is given up on), not a slow screen: **open**, to look into with a timed read of each window
(Win32 first, then UI Automation per window) during the slow minutes. **2026.12.18.11 (an independent audit):** innot itself made each read
heavy: pywinauto's several cross-process calls per control over ~800 controls, and the main window walked 7-9 times
per `read` (4 times a second while a test is polled). Now UI Automation's cache (one call a window, as dsxt) and one
pass per read: whether the post-boot reads shrink with it is the next reboot's measure (`session_start`, `screen_read`).
**Measured (17:15, innot 2026.12.18.14):** reads 91.0, 90.7, 90.63, 90.63, 58.76, 0.69 s: the same ~7 minutes, while
each read after it took 0.6 s by the cache (4.3 s before). So the stall is not innot's reading: something does not
answer UI Automation for about 7 minutes, then does. Candidates: Impressions starting up (the tester's initialization,
its export folder on Y:) or Windows'. **Next (week of 2026-12-21):** a session opened about 8 minutes after logging in;
a quick first read puts it on the PC's start-up (then the handover's wait counts from the login).
**Answered (2026-12-21, innot 2026.12.19.5):** logged in at 12:13, the session opened at 12:21:49: its first read took
0.88 s. The slow minutes are the PC's start-up (Impressions or Windows not answering UI Automation for ~7 minutes after
the login), not innot's session: the handover's wait counts from the login, and the sample can be prepared meanwhile.
Nothing more for innot to do here; its refusal stays for a session opened sooner.

**Open:** (1) at P0, that nothing innot needs is still written to C: (then labt is asked only for what is missing;
optional: the session window adding its own rule at start, replacing the `netsh` line); (2) whether Impressions runs
elevated: a bridge without elevation cannot drive an elevated window (Windows' UIPI): P1.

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
| Q4 | **Answered (1.4, 2026-12-18): yes.** Every WinForms control has its name as automation id (`MainForm`, `btnStartTest`, `labXpos`...); the main window reads in 0.34 s. Four things Impressions draws itself are not exposed: the force readout, the method button's text, the statistics line, the turret dial | P1, probes 1-3 |
| Q5 | **Partly answered (1.1.1, 1.4):** Impressions 4.9.2.2 has a robotic interface (`RoboticInterfacePort`) and on this tester **listens on TCP 3000** (all addresses; no connection; nothing was sent to it). Innovatest documents it privately: its protocol, commands and what it reports | Innovatest App Support (with the serial number and Impressions' version) |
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

### 1.4 Impressions as the probes saw it (2026-12-18, innot 2026.12.18.1 at the tester)

Three `diagnostics` studies from a chat paired through labt-client (requests `20261218_122449_335_62da` and the two
after it), each read only, 3.8 to 6 s, nothing left changed (`restored` empty):

| Probe | Impressions showing | What it found |
| --- | --- | --- |
| 1 | its Login | Impressions 4.9.2.2, `D:\Impressions\hardnessTester.exe`; **TCP 3000 listening** (0.0.0.0, no connection); windows: `LoginForm` "Login" (75 controls: username and password fields, an on-screen keyboard `GrayOnScreenKeyboard`, `btnOk`, `btnExit`), a full-screen `SplashWindow`, `MainForm` "IMPRESSIONS" (1920x1080, 120 controls, all disabled behind the Login) |
| 2 | after logging in: "Tester starts initializing, keep hands away" | **the prompt is a window inside MainForm**: `WarningForm`, text `labWarningMessage`, Ok = `btnYes`, Cancel = `btnNo`, the only two enabled controls; stage readouts `labXpos` 100.5283mm, `labYpos` 100.3328mm, `labZpos` 100.3328mm |
| 3 | after Ok, the tester initialized, main screen idle | `labCurrentUser` "Operator: MIT Hardness [Default]", "Depth: 0.0 µm", "0.0 HR15T", `labXpos` "X:60.2965 mm", `labYpos` "Y:60.7473 mm", `labZpos` "Z:9.6977 mm"; 41 enabled buttons, among them `btnStartTest`, `btnHeadUp`/`btnHeadDown`, `btnFocusUp`/`btnFocusDown`, `btnAutoFocus`, `btnTurret`, `btnLaser`, the eight stage arrows and `btnCentre`, `btnProgram`, `btnTestSettings`, `btnTestPattern`, `btnMethod`, `btnArchive`, `btnTester`, `btnSystem` |

Against his screenshot of the main screen (12:28): X, Z, depth, result and operator the same; Y 60.7474 on the screen,
60.7473 in the probe. **Not in UI Automation** (drawn by Impressions itself): the force readout ("0.0 kgf"), the
method button's text ("Rockwell HR15T"; `btnMethod` has no name), the statistics line (Nr, Average, Std.dev, Min, Max,
Range), the turret dial's positions. Their sources, to choose: Impressions' result files, the robotic interface
(Q5), or a picture of the screen.

Found at the PC: Impressions takes the foreground back when another program is picked from the taskbar (not a
kiosk: the Windows key shows the taskbar), so a console cannot be used while it runs; chats reach innot through the
session instead. The session window's "Always on top" had been turned off by hand: whether it keeps the window over
Impressions when on is TESTING.md P1.7 (its STOP must stay in reach before innot does more than read).

**Decided, 2026.12.18.2:** the snapshot is compact (the screen's words by control id, each window's controls with
their state, the dialogs with their words, sockets, newest files: a few thousand characters, not 600 000); the full
trees only with `probe(full=True)`. Dialogs are a titled window other than `MainForm` (Login) and any window inside
`MainForm` (WarningForm), quoted with their words; a dialog read that fails counts as a dialog (the runner refuses).
The before/after comparison ignores the clock, the process id, the newest files and connections, and the three stage
readouts (Y moved by 0.0001 mm with nothing moving): when innot moves the stage, compare them with a tolerance
instead. Never by innot: the Login (credentials are a person's), the initialization prompt's Ok (it moves the tester).

### 1.5 Impressions' menus and dialogs, read by hand and by innot (2026-12-18, innot 2026.12.18.2)

He opened each menu and dialog and closed it again with Cancel or Escape. innot read each one (`diagnostics`, requests
`20261218_125317_962_23e2` to `20261218_131026_810_0294`), and his photos covered the rest. What is where:

| Opened from | innot sees | Contents (labels as shown) |
| --- | --- | --- |
| Help | popup `HelpMenu` | Manual, Service (disabled) |
| Tester | popup `TesterMenu` | Turret configuration, Test head retraction, Working distance, Auto save, Info |
| Tester > Info | `Info` inside MainForm (also a titled window) | Model NEMESIS 5100G2/A, Serial Number 5100G2AA122300212, Hardware S/N, Hardware revision 2.2, Ip address 10.53.0.250, Dongle 10.53.0.250, Mechanical and Software version 4.9.2.2, Build date 17 November 2023 14:12: all as Text, readable |
| System | popup `SystemMenu` | Language, User Levels (disabled), Users (disabled), Password, Logout, Settings..., Exit |
| System > Settings... | `SettingsDlg` inside MainForm, one tab page at a time; the tab headers are not controls | General: Decimal Places, Start delay "0 Seconds", ten check boxes (ASTM E29 rounding, XY Stage, Suggest Job creation, Scales only with indenter, Student Mode, Statistics, Point Cycle, Enable "In Focus" button, Interruption detection, Show image scale), Archive path. Units: Inches/Millimetres, Shape correction Astm/Iso, Diameters Check Astm/Iso, Standard deviation "Sample based". Export: Ask configuration before export, Custom export filename, Configuration, Auto Export, Clear measurements after export, Export path, Enable live csv, Qdas export format (disabled). Scanflow: all disabled (Delay (ms), Timeout (ms), End on ENTER key). Sensors: all disabled (vibration, humidity, temperature thresholds, each 0) |
| Method button | popup `Method` | `btnVickers`, `btnKnoop`, `btnBrinell`, `btnRockwell`, `btnHbt`, `btnHvt`, `btnHBall` (Ball 2039/1), `btnDin51917`, `btnKc` (Kic, disabled) |
| Settings (bottom) | popup `TestSettingsMenu` | Dwell time, Conversions, Limits, Diagrams, Shape correction, Grid |
| > Dwell time | popup `DwelltimeSelect`, then popup `DwellTime` (a number field `nudDwellTime`, no unit, no Ok) | Preload 2, Mainload 4, Recovery 4 (by hand) |
| > Conversions | popup `ConversionMenu` | five slots, each "None" |
| > Limits | `LimitsEditor` inside MainForm | Tolerance +/-, Lower limit, Upper limit (all 0, by hand), Active (ticked, by hand), Ok/Cancel |
| > Diagrams | popup `DiagramsMenu` (option buttons) | Hardness diagram, Case depth diagram, Jominy test, Multiple lines; Force time and Color mapping disabled |
| > Shape correction | a dialog (photo) | Convex, Concave, Sphere, Off (selected); Diameter 0.0 mm |
| > Grid | a dialog (photo), Ok only | Visible, Follow XY stage, Global grid unticked; Grid size 1.1465 mm; Opacity 20; Line Color yellow |
| Pattern | a menu, then the Pattern Editor (photos) | Single point, Test Pattern; the editor: Pattern1, 1 x 1 Grid Pattern, Start at current position, Pattern properties, Modify pattern, All Patterns, Stored patterns, Indent and Measure (unticked), Up/Home/Down, Save/Cancel/Ok |
| Program, Archive | menus (photos) | View, Save, Close |
| Tools | a panel inside MainForm (`labTitleMeasureObjectDlg` "TOOLS") | `btnAddLine`, `btnAddLine2`, `btnAddAngle`, `btnDelete`, `btnConfigure`, `btnGoto` (disabled), `editName`, `lbObjects` |
| Visual | a menu (photo) | Contrast, Autofocus, Resolution, Illumination, Edge detection, Turret Light, Stitching |

Also seen: the turret dial's labels (positions 1-9; Probe, 20x, 10x, 2.5x, HV, HB2.5; Laser), the force readout
"0.0 kgf" and the statistics line: on screen, not in UI Automation. After the tour, `Data\HR15T.db`, `.md5` and `.new`
read 13:06:33 (12:31:45 before).

**What 2026.12.18.2 missed, fixed in 2026.12.18.3:**

- Popups (`HelpMenu`, `TesterMenu`, `SystemMenu`, `Method`, `TestSettingsMenu` and those below it) are untitled
  windows of their own: not listed as dialogs (`dialogs` was `[]`). Now every visible window of Impressions other than
  `MainForm` and the splash is a dialog, named by its first id; empty ones (a menu's shadow, the disabled window behind
  a dialog) are left out.
- Dialog names strung every label together ("SettingsDlg: Max / mg / 0 / ..."). Now: the id, then the heading in
  capitals and the tab shown, else the first words, else the buttons, at most three parts and 90 characters
  ("SettingsDlg: SYSTEM SETTINGS / Sensors", "HelpMenu: Manual / Service").
- Settings were not read (ticks, selections, numbers, paths). Now `values`, per window: check boxes and option buttons
  True/False, text and number fields their text, a number field under its own id (`nudDwellTime`, `editLowerLimit`),
  never a password field.
- The before/after comparison reported "left changed" from the controls' list, whose names carry the stage readouts
  (`panelMetalloscopeButton 'Z:19.3953  mm'`). Now `controls` is for reading only; compared are the texts, `values`,
  `disabled` (the ids that cannot be used now) and the dialogs.

**Decided:** innot never presses Logout, Exit, Goto, Delete, Start, or anything that moves the head, stage or turret,
until phase 3 says how. The settings a study needs (method and scale, dwell times, Auto Export, Enable live csv, the
export path) are read as `values`; setting them waits for the study kinds (section 2).

### 1.6 The menus innot will set, read at the tester (2026-12-21, innot 2026.12.21.13, with his colleague)

His colleague opened each menu; innot read it (`read`, or `diagnostics` for plain buttons' ids); his photos
(`Desktop/instruments/innovatest/Photos-1-001`, PXL_20261221_2123* to _2134*, and four screenshots in the chat) show
the rest. A popup's window has **no id of its own**: its panel inside has (`Pane -`, then `Pane Method`).

**Method** (`btnMethod`, top left): popup `Method`, a button per method (`btnVickers`, `btnKnoop`, `btnBrinell`,
`btnRockwell`, `btnHbt`, `btnHvt`, `btnHBall` "Ball 2039/1", `btnDin51917`; `btnKc` "Kic" disabled). By hand the
pointer resting on a method opens its grid; for innot (a jump, or a glide in real moves) it did not, pressing the
method did. Each grid is a popup of its own, its option buttons the scales or loads, the one set True:

| Grid | Ids | Disabled on this tester |
| --- | --- | --- |
| `Vickers` | `btn1gf` ... `btn500gf`, `btn1Kgf` ... `btn150Kgf` (`btn2_5Kgf`: "_" for the point) | 1 gf to 100 gf |
| `Knoop` | `btn1gf` ... `btn500gf`, `btn1Kgf`, `btn2Kgf`, `btn5Kgf` | 1 gf to 100 gf |
| `Brinell` | `btn<load>Kgf_<ball>mm` (`btn62_5Kgf_2_5mm`); four spelled `Kg` (`btn1_25Kg_1mm`, `btn7_8125Kg_2_5mm`, `btn31_25Kg_5mm`, `btn125Kg_10mm`); headings `lab1mmBall` ... `lab10mmBall` | 750 kgf (5 mm); 500, 1000, 1500, 3000 kgf (10 mm) |
| `Rockwell` | `btnHRA` ... `btnHRV`, `btnHR15N` ... `btnHR45Y` (30) | none |
| `Hbt` | `btn<load>Kgf` only, the ball by column: 1 mm 5/10/30; 2.5 mm 6.25/15.625/31.25/62.5/187.5; 5 mm 25/125/250/750; 10 mm 100/500/1000/1500/3000 | 750, 500, 1000, 1500, 3000 |
| `Hvt` | `btn5Kgf` ... `btn120Kgf` (5, 10, 20, 30, 50, 100, 120) | none |
| `HBall` | `btn49N`, `btn132N`, `btn358N`, `btn961N` | none |
| `Din51917` | `btnHR025_7`, `btnHR5_7` ... `btnHR5_150`, `btnHR10_20` ... `btnHR10_150` | none |

Ids repeat between grids (Vickers' and Knoop's): always the method first, then its own grid. Picking a scale sets the
method and scale together; the main screen's result line then shows it ("0.0 HV 0.5"), and RESULTS shows that scale's
list (empty for a new one). Dwell times are kept per scale (HV 0.3: 14 s; HV 0.5: 10 s).

**Visual** (`VisualMenu`): `btnContrast`, `btnAutoFocus` "Autofocus" (**the same id as the main screen's
Autofocus**: innot looks on the main screen only since 2026.12.21.14), `btnResolution`, `btnAutoBrightness`
"Illumination", `btnEdgeDetection`; `btnTurretLight`, `btnStitching` disabled.
- Autofocus opens **AUTOFOCUS SETTINGS** (`AutoFocusMenu`, a panel inside MainForm; the main screen locked): tabs per
  objective (2.5x, 10x, 20x, 40x); Search speed -10..10 (0), Search range [times initial range] 0.1..3.0 (0.200),
  Focus correction -10..10 (0), Focus Delay 1 frame (`comboBoxFocusDelay`), "Disable autofocus during test" and
  "Disable autofocus after probing" (`nDisableAF`, `chkDisableAterProbing`, both off), Autofocus objective between
  jobs "Disabled" (`comboBoxAutoFocusObjective`), Ignore noise (off); Reset, Cancel, Ok (`btnSave`). Nothing here turns
  Autofocus off after a Rockwell test (rw1 left it greyed): still open.
- Illumination opens **AUTO ILLUMINATION**: Automatic (off), Auto brightness result 0-100 (80); Reset, Ok.
- Edge detection opens **EDGE DETECTION**: tabs Camera, Contour, Thresholding, Contour Tracking; Camera "Objective",
  Enabled, Region of interest 100 %, Line width 2 px, Averaged frames 2, Snap-to-edge radius 100 px; Defaults, Cancel, Ok.

**Pattern** (`btnTestPattern`, the bottom bar's second): popup `PatternMenu`, `btnSinglePoint` (set) and
`btnTestPattern`. Test Pattern opens the **Pattern Editor**, a panel inside MainForm (`PatternEditor`: not a window,
so 2026.12.21.13 did not name it as a dialog; 2026.12.21.14 does, by its title `labTitlePatternEditor`), START and
70 controls disabled while it shows. Its buttons: `btnPatternType` (the type), `btnPatternGrid`, `btnSnapToEdge`
"Start at current position", `btnOnFail` "Pattern properties", `btnCustomPattern` "Modify pattern", `btnAllPatterns`;
`checkBoxIndentAndMeasure`; `btnHome`/`btnUp`/`btnDown`; `textBoxPatternName`, `textBoxAngle` (0.0); stored
patterns `btnPatterns`, `btnSavePattern`, `btnDeleteStoredPattern`; `btnAdd`/`btnDelete`/`btnClone` (the same ids as
the main screen's: innot must look inside `PatternEditor`); `btnLineColor`; `btnOk`, `btnCancel`. Buttons drawn grey
read enabled (as START during Autofocus). The type (`PatternSelection`): `btnSinglePoint`, `btnLine`, `btnSquare`,
`btnTriangle`, `btnCircle`, `btnArea`, `btnZigZag`, `btnWelding`, `btnCHDpattern`, `btnCustomPoints`;
`btnCarburization` "ISO 898-1" and `btnEdge` disabled. With **Line**: `btnOrientationFrame` "Normal",
`btnPointsPerLine` "5 Points per line", `btnSwitchPoint`, `btnNrOfLines` "1 lines / 1.00 mm"; Points per line opens
`PointsPerLine`: `textBoxPointsPerLine` 5, `textBoxPointDistance` 1.000 mm, each a number control (`tbValue_textbox`
with `btnDown`/`btnUp`, the same inner ids: addressed through the parent), Ok. One START then makes every indent,
**the stage moving between them**: a pattern kind is its own, the admin's first, the row's length in its question.

**Settings** (bottom, `btnTestSettings`): popup `TestSettingsMenu` (`btnDwell`, `btnConversions`, `btnLimits`,
`btnDiagrams`, `btnShapeCorrection`, `btnGrid`).
- Dwell time: `DwelltimeSelect` (`btnPreloadDwelltime`, `btnMainloadDwelltime`, `btnRecoveryDwelltime`; on Vickers only
  the mainload one enabled), then `DwellTime`: `nudDwellTime` (HV 0.5: 10), a number control, no Ok. **A change holds
  at once:** + to 11, the popups closed, opened again: 11; - back to 10, read 10.
- Shape correction: `ShapeCorrectionSettings` (a panel inside MainForm): `btnConvex`, `btnConcave`, `btnSphere`,
  `btnOff` (set); Diameter 0.0 mm (`btnDiameterDown`/`Up`, `maxSlider`) disabled while Off; Cancel, Ok.
- Grid: `GridSize`: `checkBoxVisible`, `cbFollowStage`, `cbGlobalGrid` (all off), `udGridSize` 0.2870 mm (1.1465 on
  2026-12-18), `numericUpDownTransparency` 20, Line Color yellow; Ok only.

### 1.7 The overview camera (2026-12-22, his colleague at the PC, innot 2026.12.21.16 reading)

A low-magnification camera beside the turret images the whole sample (his photos PXL_20261222_1459*). Its button,
`btnOverview` (the camera icon under the live view), turns it on and off; on, the button blinks and **the stage moves**
to put the sample under that camera, and back when pressed again. START stays enabled while it is on. Read by innot:

| | Overview on (`20261222_100803_655_6668`) | Overview off (`20261222_100909_191_bd4e`) |
| --- | --- | --- |
| Stage | X 60.0475, Y 112.6884 mm | X 60.2962, Y 60.7484 mm |
| Disabled (MainForm) | `cameraView`, `BtnColorSwitch`, `btnLaser`, `btnMeasure`, `btnMode`, `btnInFocus` | `btnInFocus`, `directShowCamera` |
| `live.png` | the whole mount and sample, the stage's holes, a 1000 µm bar, the red cross | the objective's view |

Impressions writes `Data\<scale>\Overview.bmp` (12.2 MB, 2016 x 1512) when the overview is turned **off** (P5.1:
11:19:09, as the stage came back). The overview is told by `cameraView` disabled with START enabled
(`directShowCamera` read disabled at 10:09 and enabled at 11:03 with it off). **Measured by innot (P5.1, the
`overview` kind): the camera's offset from the indenter X -0.2489, Y +51.9404 mm; the stage back within 0.0004 mm.** The camera's offset from the
indenter is about 51.94 mm in Y (and 0.25 mm in X), from these two readings: to measure with innot pressing the
button (the `overview` kind returns `camera_offset_mm`). His idea: a person marks spots on the overview, innot turns
each into a stage position (the scale bar, the cross as the point under the indenter after leaving) and tests there:
after the stage moves (a later phase).

**Leaving the overview takes a while (2026-12-22 11:58, his colleague by hand).** A read 0-10 s after he pressed it
(`20261222_115833_138_8ad2`): the stage still at Y 112.69, `overview` false, **78 controls disabled (Method and
Overview among them) but START enabled**, no scale shown; 25 s later (`20261222_115857_622_bb8a`) the stage back
(Y 60.7491), still 78 disabled; 52 s later (`20261222_115924_884_2132`) settled (`btnInFocus`, `directShowCamera`).
`check_ready` reads START enabled in that window: since 2026.12.22.10 a test (and a `nudge`) is refused while
Method is disabled ("Impressions is busy"; `overview_state` returns `busy`).

### 1.8 Finding a new area (his request, 2026-12-22 11:59)

"It would be good to automate this process of searching for a new area." So far the tests landed where the stage
was (P4.5: where leaving the overview put it back, X 60.2962, Y 60.7490, untested); a further test there would
hit the same spot, so each new one needs the stage moved. What innot already has: every past test's stage X, Y (Impressions' RESULTS
and export rows, e.g. P4.5 at X 60.2962, Y 60.7490), the stage's position now, and the overview picture
(`overview.png`, 2016 x 1512: the mount, the sample, earlier indents visible) with the camera's measured offset
(X -0.2487, Y +51.9402 mm). What it lacks:

1. **Moving the stage.** innot presses nothing that moves X, Y yet. To explore at the PC: the arrow buttons
   (`btnLeft`, `btnRightUp`...), `xyControl`, a typed position, and whether clicking on the overview sends the
   stage there.
2. **The overview's scale** (mm per pixel): from two overview pictures a known stage shift apart, or from the
   1000 µm bar in `live.png`.

**The stage's controls (his photos and the diagnostics `20261222_120433_089_372c`, 2026-12-22 12:04).** Two ways:
the tester's own **joystick** (with the head's up/down buttons and wheel), beyond innot's reach; and Impressions'
on-screen pad, `panelCursorControlsXy` > `xyControl` > `panelCursor`: `btnUp`, `btnDown`, `btnLeft`, `btnRight`,
the diagonals `btnLeftUp`, `btnRightUp`, `btnLeftDown`, `btnRightDown` (the corner marks), and `btnCentre` (the
"O"). No field to type a position in. The position is read from `labXpos`, `labYpos` (in `panelXyPos`). To learn,
at the PC, by innot pressing with the go-ahead (the `nudge` kind, 2026.12.22.10; TESTING.md P6): what one short press moves (a fixed step? the
same at each zoom?), whether holding keeps it moving, which way +X and +Y go, and what "O" does. Also seen:
Impressions listens on TCP port 3000 on all addresses; what it serves is not known (not probed).

**What moves the stage (2026-12-22 12:24-12:39).** innot's `nudge` (P6): one press of a pad arrow is one step of
about 4 µm (+0.0038 to +0.0042 mm in X for `right`), however long held; 8 s a press. His colleague, by hand: no
setting for that step anywhere; the Tools panel's Zoom Controls (+/-: 104 % to 366 %; 1x/2x/3x; arrows) zoom and
pan the picture only, and while open the zoom icon blinks and nothing else can be pressed (Method disabled: innot
reads it as busy); a double-click on the small overview picture (bottom right) does nothing; **a double-click on
the live view moves the stage to that spot**, and **with the overview on, a double-click on the big view moves the
stage around the sample**. Hence the `goto` kind (2026.12.22.11): a real double-click at fx, fy from the cross,
through the live view (within the field) or the overview (on, the double-click, off: at most 10 mm, his limit).
P7 measures mm per px in both, and whether the move made under the overview camera is kept after it is turned off.

**Measured (P7, 2026-12-22 12:53-13:07):** live view 0.72 µm/px (X 0.000732/0.000703, Y 0.000717/0.000716;
780 x 624 px, about 0.56 x 0.45 mm at 100 %); overview 0.0993 mm/px in X; screen right +X, screen down -Y; the
move made under the overview camera kept within 0.0005 mm after it is turned off. Hence `goto` by a distance
(2026.12.22.13): `dx_mm`, `dy_mm` turned into a point of the view; within the live view's reach (about 0.25 x
0.2 mm) one live double-click, beyond it through the overview (0.1 mm pixels), then the rest by a live
double-click. **P8 (13:22-13:25): passed**: 0.1, 1.5 and -1.0 mm, and back, each within 0.0005 mm of
its target; the round trip within 0.0002 mm; the overview's Y 0.09927 mm/px, screen down -Y; 45-53 s through the
overview, 3-6 s live only.

**His aim (2026-12-22 13:28):** "a sample is loaded, and 3 vickers tests and one Rockwell are done in one sitting,
automatically." In two steps: (1) **several tests in one request** (2026.12.22.15): `hardness_test_remote` takes
`count` (1-5) and `step_mm` (default by the scale: Vickers/Knoop 0.25 mm in X, Rockwell 2 mm, Brinell 4 mm; to
check against the standards' spacings), the stage moved by `goto` before each test after the first; and two tests
in one request are allowed with a `goto` between them (hand tests as before: the person moves the sample). A
sitting is then one request: method HV0.3, 3 Vickers, method HR15T, a goto, 1 Rockwell (TESTING.md P9). (2) **the
`sample` kind**: the overview read for the sample's outline and old indents, the spots picked, and (1)'s steps run;
needs the overview picture's mm scale (Overview.bmp 2016 x 1512 against the view's 780 x 624 at 0.0993 mm/px).

**The archive question (P9.2, 2026-12-22 13:56).** Changing the method with tests in RESULTS, Impressions asks
"Do you want to save your results into an archive?" (Cancel, No, Yes) and keeps the old scale until answered. Yes:
SAVE ARCHIVE (Name, Operator, Scale, Test Pattern; Location; Cancel, Ok; an on-screen keyboard); Ok writes
`Archive\<name>.tar/.db/.md5` and empties RESULTS, then the new scale shows. A choice about his data, so the
request makes it: `method`'s `archive` "save" (with `archive_name`) or "discard" (No; what No does to RESULTS to be
seen, P10.3); refused before the go-ahead when RESULTS has tests now or from tests earlier in the request and no
choice is given; a name already in the Archive folder refused. The P9.2 sitting otherwise ran: 3 Vickers 0.25 mm
apart and 1 Rockwell 2 mm away, all moves by innot. **2026.12.22.20: done in one request** (P10.4, 15:24-15:33: 3 Vickers, the archive
saved by innot, 2 mm, 1 Rockwell; 431.5 s). On the way, Impressions' SAVE ARCHIVE taught three things: the
question's text has line breaks; the form sits inside MainForm (not a top window); after Ok it stays in the tree,
hidden. P10.3 (15:33): "discard" answers No: RESULTS emptied, the scale's .db emptied, no archive,
the row kept in LiveExport.csv. **Autofocus greyed out after a Rockwell test stays greyed out after a method change
to HV 0.3** (15:34): what enables it again is to find at the PC; till then a Vickers test after a Rockwell one would
be refused when innot presses Autofocus. **His answer (15:35):** "If you want to go back to live view the turret has to change to
10X (or 2.5X)", by clicking that position on Quick Controls' wheel. The wheel turns so that the tool in place is at
its bottom (the white circle); its nine positions (1 2.5x, 2 HV, 3 HB/2.5, 4 HR1/16, 5 HRDIA, 6 40x, 7 Probe, 8
20x, 9 10x) sit 40.0 deg apart on a circle 60 px from `btnTurret`'s centre, numbers rising counterclockwise from
the bottom (measured from the window picture at 15:36). The `turret` kind (2026.12.22.23) clicks the target's
position (from the tool in place: given, or told from the newest export row: a Vickers row's Objective, a Rockwell
row's IndenterSize) and waits for Autofocus to be enabled.

Then, in steps: (a) **the next spot from the last**: the last test's X, Y plus a spacing (a few indent widths, from
the scale's indent size; to check against the ISO 6507/6508 spacings), inside limits the admin sets; (b) **inside
the sample**: its outline found in `overview.png` (the bright square on the dark mount); (c) **away from old
indents**: those in RESULTS/export rows, and the bright spots in `overview.png`; (d) a person marks spots on the
overview instead (his earlier idea). Each move with the go-ahead, like the other kinds that move.

**Done as the `sample` kind (2026.12.22.24), (b) and (c) together, planned before anything is tested.** From the
overview view (`live.png` read while the overview is on, 780 x 624 px at 0.0993 mm/px, its red cross the spot under
the indenter once the overview is off, P7-P8): Otsu's threshold over the middle (the 11:43 overview: stage ~30, mount
~28-43, sample ~56; threshold 44), the bright region nearest the cross, its holes filled (25,000 px, 249 mm2); the
bright specks inside it (raw minus an 8 px blur > 35: the Rockwell and HV 25 indents; HV 0.3's are under a pixel);
plus every test innot knows of: its own run records of the last 24 h and every row of LiveExport.csv (Impressions
rewrites it, so the records count too). Candidates on a 0.1 mm grid within 10 mm of the cross (goto's limit): the
Vickers line nearest the sample's middle that is 1.0 mm inside the edge, 1.0 mm from Rockwell/heavy indents and 0.3
mm from HV0.3 ones; the Rockwell spot nearest the line's end, 1.5 mm inside and 2.0 mm from every indent and the line.
Its answer is a plan (`plan.png`) and a request: the go-ahead for the tests stays with the person who looked at it.
Under 1.5 s on the cloud's two cores. The sitting's order as P10.4, with the turret to 10x first when a Rockwell
indenter is in place (Autofocus greyed) and after the Rockwell test.

**A moved sample (P12.1, his answer at 16:20: "yes it was moved once").** innot's records and the export hold stage
X, Y, not places on the sample: after a move they point at the wrong spots, and the indents too small to see (HV0.3)
are no longer avoided. innot cannot tell when a sample was moved, so (2026.12.22.26): `since` counts only the tests
made from a time (the sample put back then; tests without a time left out), and a `warning` with `off_sample` lists
known tests on the overview that fall off the sample's outline (grown by 3 px): made on another sample, or this one
was moved.

**A glare (P12.5, 16:36).** The second overview of the day had a bright reflection (~181) on the mount below the
sample: Otsu's threshold over the middle went to 78, above the sample (~55), and the region nearest the cross was the
glare (34 mm2): "no room". Below 48 the sample merged with the mount's lit lower edge; only 48-50 kept it apart. Since
2026.12.22.27 the threshold is scanned (20-158, at half size, ~0.7 s): the region grown from the cross, closed (not
reaching the picture's edge) and of a sample's size, at the threshold where it is most compact (area over bounding
box; the middle one of those within 0.03 of the best: 48 there, 44 on the 11:43 overview); Otsu's two thresholds
only when nothing closed lies under the cross. Its convex hull taken when at most 15 % larger (a darker part of the
sample at its left edge made a notch at 48). So the cross must be on the sample. When no spot fits, `plan.png` is
still drawn and the error says what was found.

**Samples by label (2026.12.22.33, his choice at 17:49).** innot's records hold stage X, Y, so on a new sample the
old sample's tests counted as if on it (17:38: the `new_sample` warning fired on 22 recorded positions of the old
one). A sitting's tests now carry the sample's `label` (`sample_label` in the test studies `sitting` writes, kept in
their results), and `sample` with a label sets aside the tests another label made (`indents_other_samples`); tests
with this label or none (by hand, or before .33) count as before (`indents_this_label`). With `new_sample` the
warning names only those, and says so when the spots fall on tests made with this very label. The default label
("innot sample") is one for all samples: give each sample its own.

## 2. The study kinds

2026.12.18.9 the first two; since then (2026-12-21) as follows. `wait` and `move` are the simulator's only.

| Kind | Keys | Go-ahead | Who | What it does |
| --- | --- | --- | --- | --- |
| `read` | `pictures` (default true) | no | a facility user's by default | reads only: the screen's words, `values`, `disabled`, the dialogs; `results` (RESULTS rows, the current result, the scale); `start`; the newest files; `export` and `live_csv`; pictures (`window.png`, `screen.png`, `live.png`) |
| `hardness_test` | `scale`, `timeout_s` (20-600, 180), `pictures`, `diagonal_tolerance_pct` (5), `autofocus` (true: the person is asked to press Autofocus first) | no: **the person at the PC presses START** (safety, his decision 2026-12-21) | a facility user's by default | checks the scale, START and no dialog before anything; asks the person to press (Autofocus, then) START; follows TEST PROGRESS (`StatusForm`) and returns the test's row, the export row, Vickers' diagonals, the indentation's picture, the series |
| `hardness_test_remote` | the same, and `press` (`point`, the default), `autofocus_press` (`click`), `count` (1-5), `step_mm`, `sample_label` (kept in the result: 2026.12.22.33) | yes: the admin's, or a user's where the admin page allows it | admin | the same, innot pressing Autofocus (by default) and START; `count` tests, the stage moved by `step_mm` between them (2026.12.22.15); two in one request only with a `goto` between them |
| `method` | `scale` (Rockwell `HR15T`, `HRC`...; Vickers `HV0.3`; Knoop `HK0.2`; Brinell `HBW2.5/62.5`), `archive` (`save` with `archive_name`, or `discard`: Impressions' question when RESULTS has tests, 2026.12.22.16) | yes (the turret may turn) | admin | Method pressed, the method pressed, the scale's button pressed; done when the main screen shows it; nothing pressed when it already does; a disabled or missing scale refused before it is pressed, the popup then closed with Escape (2026.12.21.17). A test after it in the same request is checked against the new scale |
| `overview` | `pictures` | yes (the stage moves ~52 mm) | admin | the overview camera on, `live.png` and Impressions' `Overview.bmp` (`overview.png`), then off; the stage checked back within 0.05 mm; refused when already on. Tests are refused while the overview is on (2026.12.22.1) |
| `nudge` | `direction` (`up`, `down`, `left`, `right`, `left_up`, `right_up`, `left_down`, `right_down`), `hold_s` (0.05-1.0, 0.15), `times` (1-5, 1) | yes (the stage moves) | admin | the pad's button pressed with the pointer on it, `times` times, X, Y followed until still after each; no further press 2 mm from the start; refused while the overview is on, Impressions busy (Method disabled) or a test runs (2026.12.22.10; to learn the step, planning.md 1.8) |
| `goto` | `dx_mm`, `dy_mm` (a distance, ±10 mm; `view` `auto` by default: live within its reach, else the overview then live) or `view` (`live`, the default, or `overview`), `fx`, `fy` (±0.95: from the red cross, fractions of the view's half size, right and down positive), `pictures` | yes (the stage moves) | admin | a real double-click on `cameraView` there (Impressions moves the stage to that spot), the stage followed until still; through the overview: on, the double-click, off (whatever happened), the move kept checked; at most 2 mm (live) or 10 mm (overview); refused while the overview is on, Impressions busy or a test runs (2026.12.22.11) |
| `turret` | `to` (`10x`, `2.5x`, `20x`, `40x`), `now` (the tool in place, else told) | yes (the turret turns) | admin | a real click on the target's position on Quick Controls' wheel; done when Autofocus is enabled (2026.12.22.23). The tool in place: `now`, else the one innot last turned into place (`<home>\turret.json`) unless a test was made since, else the newest export row; refused, nothing pressed, when Autofocus disagrees (enabled with an indenter, greyed with an objective: 2026.12.22.24) |
| `sample` | `vickers` {`scale`, `count` (3), `step_mm`}, `rockwell` {`scale`, `count` (1), `step_mm`} or none, `label`, `new_sample`, `hours` (24), `since` (`YYYY-MM-DD HH:MM` or `HH:MM`: only the tests from then count), `turret_after` (`10x`), margins and clearances (mm) | yes (the overview: the stage moves ~52 mm and back) | admin | the overview, then the planning from its `live.png` (`sample.py`, numpy and Pillow): the sample's outline, the indents it shows, the tests known (innot's records, the live export), a Vickers line and a Rockwell spot inside and clear of them; returns `plan.png`, the spots, and `sitting`, the request for the tests, run as it is after a look at the plan (2026.12.22.24) |
| `diagnostics` | none | no | admin | everything readable, every control's id (plain buttons too) |

**Series and diagonals (his practice, 2026-12-21).** Rockwell: the first test on a sample is often off, so 3-5 tests
are run and compared: each result carries `series` (this request's rows: n, values, mean, std, min, max, range),
none chosen by innot. Vickers: the indentation's diagonals d1, d2 (mm, from the export row) compared, `|d1 - d2| <=
5 %` of their mean (ISO 6507-1 7.7, flat surfaces; `diagonal_tolerance_pct`), flagged, no test dropped.

**Pressing Impressions' buttons (2026-12-21).** START took innot's press only while the PC's real pointer rested on it
(r12-r15): `point` moves the pointer onto it, then its mouse-down (held 0.15 s) and mouse-up. Autofocus starts only on
a real click. The method's grid opens when innot presses the method. While innot moves the pointer nobody touches the
mouse (the go-ahead question says so). START is drawn grey for a while after Autofocus though UI Automation reads it
enabled: innot waits until it is drawn blue (its colour on screen).

**The go-ahead from the chat.** With the profile's `operator.chat_answers` true (set at the PC: `innot profile set
operator.chat_answers true`), a chat may pass on the person's own answer (`confirm`); the chat asked it with a Yes/No
card (he wants that as labt's default: relayed). For the admin only: a user's go-ahead stays at the PC.

**STOP during a test.** Manual 5.4.30: the START/STOP button is blue START when ready, red STOP while the machine is
busy (pressing it then stops the machine), disabled START when not ready. UI Automation does not give its colour, so
innot cannot yet tell "busy" from "ready": pressing it to stop could start a second test if the first has just ended.
So innot's STOP ends innot's waiting only, and says so; the tester is stopped with Impressions' red STOP or the
emergency stop (manual 3.1.1). What changes on the screen while a test runs (which ids are disabled, START's name,
the force readout in `screen.png`) is P3's first record; from it, an innot STOP that is safe.

**Where a result comes from (2026.12.18.10, from P2.3).** Impressions' **live export**: with Settings, Export,
Enable live csv ticked (it is, at the tester), `LiveExport.csv` in the export path (`Y:\\_COURSES\\3.042\\Coke dust
group\\Hardness`) gets one row per indentation, 71 columns in Impressions' own names: Result, Scale, Force, X, Y,
SurfaceDepth, IndentationDepth, d1, d2, Objective, Indenter, Method, the date and time, the pattern, limits,
conversions, the timings tPA/tPF/tTA/tTF/tR, and ImagePath with Filename (the indentation's picture under
`D:\\Impressions\\Data\\<scale>`). `hardness_test` returns the test's new row (`export_row`) and copies its picture
(`indentation_picture`, for get_image); `read` returns the newest row (`live_csv`). If the live export is turned off,
`export_row` says so and the RESULTS row and pictures remain. The export path is a network drive (Y:): reachable from
the session's account; it must be there when a test runs.

Impressions' `.db` files (Data, Archive, Database) are encrypted (no readable header), so not read. The sources: the RESULTS list (UI Automation), the pictures, and Impressions' own export
(Settings, Export: Auto Export, Enable live csv, Export path), whose newest files `read` lists once the export path is
known (read from the Settings dialog's Export tab during any read, then kept in `<home>\\export.json`).

**Not yet:** dwell times (read; a change holds at once: planning.md 1.6), test patterns (the stage moves between
indents), HBT/HVT/Ball/DIN 51917 in `method`, the stage, head, turret; Escape on the main screen (manual 5.4.15).

## 3. Phases at the instrument

TEMPLATE: each phase written down before it is run (GUIDE.md, section 7).

**P2 passed** (2026-12-18, again 2026-12-21 12:05). **P3 passed** (2026-12-21, with his colleague): a test started by
the person at the PC (`hardness_test`) and by innot after the go-ahead (`hardness_test_remote`, Autofocus then START by
`point`, nobody at the mouse), Vickers and Rockwell, the series and diagonals returned. **P4.1-P4.4 passed** (the
`method` kind). TESTING.md has each request.

**The overview's zoom (2026.12.22.34).** At 18:03 the overview came in magnified x1.17: the brass sample 266 px
across (227 at 17:38), the stage's inner holes 392 px apart (336 at 16:36, 334 at 11:43), the "1000 µm" bar
unchanged (11 px). innot's 0.0993 mm/px (P7.3, P8) holds only at the zoom it was measured at, so the plan's outline
and the indents seen were 17 % off in millimetres (a Vickers spot 0.64 mm from a seen indent instead of 1.0). The
scale is now told from the stage's holes: their distances do not change as the stage moves; those of 16:36
(`REF_HOLES_PX`, 15 holes) are matched over scales 0.70-1.60, and `sample` refuses when the best is more than 2 %
from 1 (`overview_scale` in the result; "not checked" when fewer than 5 holes show or none matches 60 % of the
distances). Not yet known: where Impressions keeps the overview's zoom, and whether its own double-click (`goto`
through the overview) follows it.

**Not the zoom: the head's height (18:10, his answers).** "The zoom never moved"; "The brass sample is a thin foil,
while the first we tested was 1 cm thick." The overview camera sits on the head, which moves in Z to focus: on the
foil the first Autofocus took the head from Z 6.147 down to -12.200 mm (17:40), where on the 1 cm sample it settled
near 0. Closer to the stage, the camera shows the stage's holes x1.17 (18:03); with the head focused on a sample, its
surface is at the calibrated 0.0993 mm/px (P7.3, P8 were measured so, on the 1 cm sample). So the 18:03 plan's scale
was right at the foil's surface, and the 17:38 one (the head still at the 1 cm sample's height, about 12 mm above
the foil) was the one 17 % off: the foil showed 227 px across at 17:38, 266 at 18:03; its sitting ran on it (on a
fresh foil, deep inside: no harm). (From the two: the camera about 72 mm from the foil's surface when focused, 12.2 /
0.17.) Since 2026.12.22.35 `sample` presses Autofocus on the sample under the cross first (the turret to 10x first if
an indenter is in place), so the overview always sees the surface at its calibrated scale; `focus: false` skips it
when the head is already focused on this sample. The holes' scale (2026.12.22.34) is reported only
(`overview_scale`): it tells the head's height above the stage, not a fault.
