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

### 0.2 Next, in order (step 6, then 7)

1. The commit command tags **2026.12.12.1**: the `tests` and `release` workflows; the release must carry
   `innot-setup-2026.12.12.1.exe` and `labt-client-innot`.
2. At the tester's PC, as an Administrator: the setup; `install.log` should name Impressions and its version (1.0).
3. Windows' OpenSSH Server on that PC, his key authorized; `innot connect` prints the Claude app's entry; a chat runs
   `examples/studies.json` on the simulator (`INNOT_MODE=sim`), the go-ahead answered in the chat
   (`operator.chat_answers`, `innot profile`).
4. `innot admin init`, the profile reviewed (`innot profile set reviewed true`), `innot admin`.
5. Step 7: `innot session` in the account where Impressions runs; `innot bridge start` / `status` / `ping` from SSH.
   `ping` answers from the start; `status` answers once `instrument.local()` reaches Impressions (step 8 onward).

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
| 1. SDK / API | none found | no SDK in Innovatest's documents or beside the program; the program's strings name no listener (TCP, HTTP, pipes) or command line; the manual names none | ask Innovatest whether Impressions has a remote or automation option (Q5) |
| 2. Its files | **programs** `Programs\*.prg` (plain XML: scales, dwell times, limits); **exports** CSV and Q-DAS (AQDEF or DFD/DFX) to an export path, which may be a network folder, optionally clearing the batch after export; reports PDF and XLSX; **each indent's force-depth curve** `Data\<scale>\<time>.xml` (Time, Force, Depth) beside its image | results read back from exports and curves; nothing a test can be started by. **Never written by innot:** `settings.db`, `Data\*.db`, `counters.db`, test patterns `.pat` (encrypted, each guarded by an `.md5`) |
| 3. UI | Impressions' window by UI Automation, as dsxt's DSX-BSW | anything a person does; dsxt's cost (discovery, controls per version); how much of DevExpress 19.2's WinForms controls UI Automation sees is the first probe (Q4) |
| Never | the tester's serial protocol on `COM4` | would bypass Impressions' own checks; the tester's manual forbids changes to its programmable control |

So innot is likely dsxt's shape: the bridge in Impressions' desktop session (the template's, as generated) driving
Impressions' window, with results read from its export and curve files.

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
| Q5 | Does Impressions 4.9 have a remote, LIMS or automation interface not in the manual? | Innovatest |
| Q6 | The export path and format set in Impressions, and "Clear measurements after export" | at the PC |
| Q7 | The vendor documents: kept out of git (`docs/vendor/README.md`) unless their terms allow a copy | him |

## 2. The study kinds

TEMPLATE: the kinds a person will ask for, their keys and units, which need the go-ahead.

## 3. Phases at the instrument

TEMPLATE: each phase written down before it is run (GUIDE.md, section 7).
