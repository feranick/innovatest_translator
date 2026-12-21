# Testing innot at the tester

Each phase is written down before it is run: what to do, what to look at, what counts as passed. Results go to
`planning.md` (section 3) with the date and, for a request, its id. innot is **read only** on the tester until phase 3:
nothing below clicks, types or moves anything.

## P0. The infrastructure (NEW_TRANSLATOR.md steps 6-7)

**On the tester (planning.md 0.3): C: resets at every boot, only D: lasts.** P0.1, P0.2, P0.5 and P0.6 are replaced
by P0.T; P0.3 and P0.4 follow it, through a paired chat.

### P0.T. The tester: installed to D:, the session window as the gateway

| # | Do | Look at | Passed when |
|---|---|---|---|
| T1 | Run `innot-setup-<version>.exe` as an Administrator; on its directory page choose `D:\innot`; untick "Make this a facility PC" | `D:\innot\install.log` | it ends "the MCP server loads" and names Impressions and its version |
| T2 | Run `D:\innot\bin\innot-start.cmd` (Explorer: double-click); answer the UAC prompt | the administrator's window | "Firewall: TCP 8933 open..."; the first time, `admin init` succeeds and the admin page opens: allow your account under Users (Own row, or Edit: allowed), then press a key in that window |
| T3 | Wait for innot-start's check | its window; the session window | the network's category shown (any: the rule covers every category since 2026.12.17.5); "Listening on 8933"; "This PC ... answers (HTTP ...)"; the session window shows the bridge, Impressions running, and the line to pair a chat |
| T4 | From your Mac: `curl -vk https://<the session line's name>:8933/` | its output | an HTTP answer (any status). A hang or timeout: the firewall, or the network between (MIT's subnets, VPN); "connection refused": nothing listens |
| T4b | If the session line's name does not answer from your Mac (T4 by name): `D:\innot\bin\innot-start.cmd address <the PC's DNS name or IP>` in a Command Prompt (UAC; the DNS name `brkrspc-hrdnss.mit.edu` if it answers, else the IP); End session, then innot-start.cmd again | the session window's line | it names the address that answered in T4 |
| T5 | From your Mac: pair a chat with labt-client, using the session window's line; ask for the instrument's state | the chat | it pairs; the answer comes through the session |
| T7 | (2026.12.18.3) After a reboot, without innot-start.cmd: double-click **innot session** in `D:\innot` | UAC; the session window | one UAC prompt (the rule); the window has the line to pair (not the single-PC window), with `brkrspc-hrdnss.mit.edu`; T4 and T5 pass. Cancel on the UAC prompt: the window still opens, for this PC only; End session and open it again: no second prompt until the next reboot |
| T6 | Reboot; run innot-start.cmd again | UAC, both windows | one UAC prompt (the rule only: no `admin init` this time); T3 to T5 pass again; `D:\innot-data` holds the facility, the profile and the earlier pairing's usage |

At the tester's PC, as an Administrator, Impressions running.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P0.1 | Run `innot-setup-<version>.exe` (the newest release) | `C:\Program Files\innot\install.log` | it ends "the MCP server loads", names `D:\Impressions\hardnessTester.exe` and its version (4.9.2.2 expected), and has no warning other than one you expected |
| P0.2 | Windows' OpenSSH Server on, your key authorized; `innot connect` in "innot PowerShell" | its output | the Claude app's entry and the check command are printed; the check works from your computer |
| P0.3 | From your computer's chat, with `INNOT_MODE=sim` in the entry's `env`: run `examples/studies.json`, answer the go-ahead in the chat (`innot profile set operator.chat_answers true` first) | the chat | the request finishes, `restored` shows the set-up put back |
| P0.4 | `innot admin init`, `innot profile show`, `innot profile set reviewed true`, `innot admin` | the admin page | it opens; the profile reads reviewed |
| P0.5 | In the account where Impressions runs: Start > innot > innot session. Then over SSH: `innot bridge status`, `innot bridge ping` | the session window; the two answers | the window shows the bridge alive and "Impressions runs (pid ...)"; `ping` answers |
| P0.6 | Over SSH, the session window closed: `innot bridge start`, then `innot bridge status` | the PC's screen | the window opens minimized in that account's desktop; `status` alive |

## P1. The first probe (planning.md 1.3)

Impressions running and idle (no test, no dialog open), the session window open. Over SSH:

```
innot probe > probe-1.json
```

Take a screenshot of Impressions' main screen at the same moment. Put both in `docs/discovery/P1/` (user names
removed).

| # | Look at, in `probe-1.json` | Answers |
|---|---|---|
| P1.1 | `through` is "the bridge"; `pid`, `program`, `version` | the bridge reaches Impressions in its session; the version to record (planning.md 1.0) |
| P1.2 | `network.tcp_listening`, `udp_bound`, `connections` | **whether Impressions listens for its robotic interface** (planning.md 1.1), and on which port; `connections` shows what it talks to |
| P1.3 | `uia[*].tree`: the main window's `controls`, `seconds`, and whether the buttons on the screenshot (MEASURE, the scale, the turret, the stage) appear with a `name` or an `id` | Q4: whether UI Automation can find Impressions' controls, and how fast it reads them |
| P1.4 | `win32[*].tree`: the same window as Win32 sees it (classes `WindowsForms10.*`) | the fallback if UI Automation sees little |
| P1.5 | `files`: the newest files in `Data`, `Programs`, `Archive` | where a result lands; after one test made by hand, run the probe again: the new files are the readback's source |

| P1.7 | The session window's "Always on top" ticked; tap in Impressions | the session window | it stays visible over Impressions (Impressions takes the foreground back from other programs: 2026-12-18) |
| P1.8 | (2026.12.18.3) Open Impressions' Help menu; from the chat, ask for any kind that is not admin-only (`wait`) | the chat | refused, naming "HelpMenu: Manual / Service"; close the menu and `diagnostics` lists no dialog |
| P1.6 | In a new chat (the Claude app's innot entry): ask for the instrument's state; read the answer | labt's reporting note (GUIDE.md): each value reported by itself, with no cause, no link between values, no "as expected", no step in Impressions the answer does not give |

Passed when the probe runs through the bridge and each row has an answer (an empty list is an answer). What it
finds decides planning.md section 1's route.


## P2. `read` (2026.12.18.9; read only, from the chat)

Impressions idle on its main screen, the session window open, a chat paired.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P2.1 | Ask for a `read` | its result; Impressions' screen | the scale (`results.scale`) and current result as on screen; `start.enabled` true; no dialog |
| P2.2 | `get_image` for `window.png`, `screen.png`, `live.png` | the three pictures beside the screen | each shows what the screen shows; write down whether `window.png`'s live view is black (then `live.png`, from the screen, is the one to use) and whether the session window covers part of `screen.png` |
| P2.3 | Open System > Settings... > Export, then `read`; close with Cancel | `export` | the export path read and kept (`export.json`); with Enable live csv or Auto Export on (his choice, at the PC), the newest export files listed |
| P2.4 | Open the Help menu, `read`; close it | `dialogs` | "HelpMenu: Manual / Service" while open, none after |

## P3. `hardness_test` (2026.12.18.9; the tester moves: a person at the PC who knows it)

A test block of a known scale on the stage, the method and scale set in Impressions to that block's, focused, the
start delay 0 s (Settings, General), the emergency stop within reach. innot presses START only: it moves nothing else.
**innot's STOP does not stop the tester**: Impressions' red STOP or the emergency stop does (planning.md 2).

| # | Do | Look at | Passed when |
|---|---|---|---|
| P3.1 | `read` first; then from the chat a `hardness_test` with the block's scale; answer **No** to the go-ahead | the session window; the result | the question names START, the scale, and how to stop the tester; nothing pressed; the result says the person said no |
| P3.2 | The same, answer **Yes** | the tester; Impressions; the session window | one test, as by hand; the result's `result` row is the screen's new row; `seconds_to_result`; `after` holds the pictures |
| P3.3 | During P3.2, the person watches and writes down | Impressions' START/STOP button and the screen | how long START shows red STOP; what else changes (photo); innot's result `start_seen_disabled` (true: UI Automation saw START unusable during the test: the first clue for a safe STOP) |
| P3.4 | A `hardness_test` with another scale than Impressions shows | the result | refused before anything is pressed: "Impressions is set to ..., not ..." |
| P3.5 | With the Help menu open, a `hardness_test` | the result | refused: "Impressions shows 'HelpMenu: ...'" |
| P3.6 | The files after P3.2 | `after.files` (Data\\<scale>\\ a new indentation picture?), `after.export` | which files a test writes: the readback's second source |

Results go to planning.md section 3, with each request's id.

Results, 2026-12-17 (innot 2026.12.17.4): T1, T2 passed; T3 listened, but on a Public network (not covered by the rule
then) and without curl.exe; T4 hung. planning.md 0.3 has the details and the fix (2026.12.17.5). After the rule by hand (the 2026.12.17.5 rule: innot's pythonw.exe, TCP 8933, every category): **T4 passed** (`curl -k https://10.53.0.250:8933/` from his Mac: innot's panel page).

Results, 2026-12-18 (innot 2026.12.18.1): **T4b passed** (`brkrspc-hrdnss.mit.edu`, the tester's DNS name, as the
session's address; curl by that name answered); **T5 passed** (a chat on his Mac paired through labt-client; the
instrument's state came back with labt's reporting note: "not running in any session", then, with Impressions open,
reachable, pid 4712, version 4.9.2.2). **P1 passed**, through the chat's `diagnostics` kind (the profile reviewed
first): P1.1 bridge, version 4.9.2.2; P1.2 TCP 3000 listening; P1.3 UI Automation sees every control by id, the main
window in 0.34 s; P1.4 Win32 sees 168 windows, most hidden; P1.5 the newest files (Data, Programs, Archive). Three
probes (Login, the initialization prompt, the main screen ready) and his screenshot: planning.md 1.4. Open: P1.7;
T6 (a reboot).

Results, 2026-12-18 afternoon (innot 2026.12.18.2): **P1.7 passed** (with Always on top ticked, the session window
stays over Impressions). His tour of every menu and dialog (planning.md 1.5): SettingsDlg and LimitsEditor were found
as dialogs, the popup menus were not, and the controls' list caused a false "left changed": fixed in 2026.12.18.3,
to test as P1.8. Open: T6, T7.

Results, 2026-12-18 13:44-13:52 (innot 2026.12.18.4, after a reboot): **T7 passed** without innot-start.cmd: the
**innot session** shortcut in `D:\innot` opened the facility window with the line `brkrspc-hrdnss.mit.edu:8933 ...`
(the folders in `D:\innot-data` found), and a chat on his Mac paired through it (T5 again). **No UAC prompt** came:
the firewall step found nothing to ask for (its answer was not recorded then; 2026.12.18.6 records it). **P1.8
passed:** with the Help menu open a `wait` was refused, "Impressions shows 'HelpMenu: Manual / Service'" (1.2 s); with
it closed, `diagnostics` listed no dialog. The first try (`20261218_134936_111_00e2`), the first read since the
session started, got no answer to `dialogs` within 40 s and was refused on that (a failed read counts as a dialog);
2026.12.18.6 reads once at the session's start. Open: T6 (innot-start.cmd after a reboot; now optional).

Results, 2026-12-18 14:14 (innot 2026.12.18.6, after a reboot): the session from the shortcut found its folders and
paired; **no UAC prompt from innot, but Windows' own question** ("Windows Firewall has blocked some features of this
app", `D:\innot\python\pythonw.exe`, Public ticked): he chose Allow access. `session_start`: firewall "asked once
since this boot (no firewall rule allows the port)"; first read failed after 0.11 s ("the innot bridge's heartbeat is
471 s old"). So the rule did not outlast the reboot, the marker did, and the first read came before the bridge ran:
fixed in 2026.12.18.7. T7 again after a reboot with .7: one UAC prompt from innot (not Windows' question), then
`session_start` shows `asked: true`, `after: ""`, and a first read with its `bridge_after_s`.

Results, 2026-12-18 14:36-14:45 (innot 2026.12.18.7, after a reboot): **T7 passed with the firewall step:**
`session_start` reads `asked: true`, because "no firewall rule allows the port", `accepted: true`, after "" (the port
open to other computers), and **no prompt was shown** (the account's elevation went through without one; at 13:44 the
same, which is why 2026.12.18.4 showed none either), nor Windows' own question; the chat paired. **The first read after
the reboot:** the bridge up 3.3 s after the session started, the read 91.69 s; the next one (inside a `diagnostics`
request at 14:38, `20261218_143809_401_4da5`) 90.76 s, the request 291.4 s with its dialogs check unanswered within
40 s; at 14:44 0.79 s (request 4.0 s). So for some minutes after a boot each UI Automation read of Impressions takes
about 90 s.

Results, 2026-12-18 15:04-15:08 (innot 2026.12.18.7 still: the 2026.12.18.8 setup was not built yet when installed,
the footer says so): after a reboot the firewall step asked, accepted, the port open, no prompt shown; the first read
91.26 s (the bridge up after 1.05 s); a request at 15:05 refused after 30 s ("no answer to status within 30 s"), the
next (15:05:43) finished in 141.1 s with its screen read 47.95 s: the reads get faster over some minutes. At the
session's start the window showed labt's reach check's "the innot bridge was stopped 503 s ago" (the window's own bridge
not yet started). The slow start's handling (2026.12.18.8) to test with 2026.12.18.9 after a reboot.

Results, 2026-12-18 15:15-15:22 (innot 2026.12.18.8 in `D:\\innot`, after a reboot): **the slow start's handling
passed.** Pairing at 15:15 already said "innot is still on its first reads of Impressions since the session started at
15:15 ...", and every request until 15:19:39 (`20261218_151543_059_a80b` and three more) was refused in 0.1-0.2 s with
that reason (from the second on, "the last took 91 s"); at 15:22:35 a `diagnostics` ran normally (4.1 s, the screen
read 0.84 s). `session_start`: the firewall asked, accepted, the port open after it, no prompt shown; first reads 91.01
s (the bridge up after 2.01 s), 90.88, 90.88, 90.88, 70.26, then 0.94 s: "done", about 7 minutes after the session's
start. Three reads of exactly 90.88 s.

Results, 2026-12-18 15:28-15:33 (innot 2026.12.18.9): the setup offered `D:\\innot` by itself (no installation on
record after the reboot); its welcome page still said "It goes to C:\\Program Files\\innot" (fixed in .10: the folder
it will use). **P2 passed.** P2.1 (`20261218_153025_254_8952`, 6.5 s): scale "HR15T", current "0.0 HR15T", RESULTS
empty, START enabled, no dialog. P2.2: `window.png` (PrintWindow) is Impressions' whole main screen though the session
window, Explorer and Firefox were over it, the camera's picture in its live view, the force "0.0 kgf", the statistics
line and the turret dial (position 1) readable; `screen.png` shows what covered it; `live.png`, cut from screen.png,
showed Explorer (fixed in .10: cut from window.png). P2.4 (`20261218_153225_868_41de`): with the Help menu open the
`read` ran and listed "HelpMenu: Manual / Service". P2.3 (`20261218_153252_078_b1c6`): Settings, Export read
("SettingsDlg: SYSTEM SETTINGS / Export"): export path `Y:\\_COURSES\\3.042\\Coke dust group\\Hardness` (kept),
Enable live csv ticked, Auto Export not, Ask configuration before export and Custom export filename ticked; in the
folder `LiveExport.csv` (2026-11-05), one row per indentation with 71 columns (Result, Scale, Force, X, Y, d1, d2,
Objective, Indenter, the date and time, tPA/tPF/tTA/tTF/tR, ImagePath and Filename of the indentation's picture).

Results, 2026-12-18 17:09-17:23 (innot 2026.12.18.14 in `D:\\innot`, UI Automation's cache since .11). The setup
offered `C:\\Program Files\\innot` again; he chose `D:\\innot` by hand (fixed in .15: the record used only if its folder
still holds innot, D: to Z: checked directly). **P2 passed again**, every screen read "uia cache":
P2.1 (`20261218_171140_047_4755`): 3.2 s (6.5 s on .9), the study 1.45 s (4.32 s on .10), the screen 0.58 s; scale
"HR15T", current "0.0 HR15T", RESULTS empty, START enabled, no dialog. P2.2: `window.png` whole as on .10, came to the
chat scaled to 1600 px (from 1920: get_image's chat copy); `live.png` (780x624) cut from window.png: the live view,
crosshair, 580 µm bar and statistics line. P2.3 (`20261218_171220_469_54be`, 3.1 s, screen 0.7 s): "SettingsDlg:
SYSTEM SETTINGS / Export", the path, Enable live csv true, Auto Export false, Always ask and Custom export filename
true, Clear measurements after export false, the Q-DAS radio buttons (AQDEF true, DFD/DFX false, both disabled): the
cached values as pywinauto's. P2.4: a `wait` refused in 1.0 s (`20261218_171243_832_793b`: "Impressions shows
'HelpMenu: Manual / Service': close it at the PC first"); a `read` ran (`20261218_171245_574_1570`, 2.9 s) and listed
it, `btnService` disabled.

After a reboot (session 17:15:39, `20261218_172327_118_23f9`): the firewall asked and accepted; refused at once until
ready; first reads 91.0 s (the bridge up after 1.07 s), 90.7, 90.63, 90.63, 58.76, then 0.69 s: ready about 17:22:43,
7 min 4 s after the session's start (7 min 20 s at 15:15 on .8). **The cache did not change the slow start:** each read
stalls the same ~90.6 s however little it reads, and the stall ends about 7 minutes in, not after a number of reads:
not innot's reading (planning.md 0.3).

Next (week of 2026-12-21): after a reboot, log in and wait about 8 minutes before opening the session: a quick first
read then means the slow minutes belong to the PC's start-up (Impressions or Windows), counted from the boot; slow
again means they belong to the session. The setup's folder page offering `D:\\innot` by itself (.15). P3 with the
colleague.

Results, 2026-12-21 12:04-12:23 (innot 2026.12.19.5, labt 2026.12.19.5, in `D:\\innot`): `study_format` offers `read`,
`hardness_test` and `diagnostics` (`wait`, `move`: simulator only since 2026.12.19.3). P2.1 again
(`20261221_120500_656_b67f`): 3.3 s, the screen 0.64 s by "uia cache"; scale "HR15T", current "0.0 HR15T", RESULTS
empty, START enabled, pictures taken. **The dialog check of 2026.12.19.3** (dialog windows only, not MainForm's whole
tree), through `instrument`'s warnings: nothing open, none; the Help menu open, "Impressions shows 'HelpMenu: Manual /
Service'"; Settings > Export open, "Impressions shows 'SettingsDlg: SYSTEM SETTINGS / Export'" (a dialog inside
MainForm): **passed**, no dialog seen where none is open.

**After a reboot, the session opened later:** logged in at 12:13, the session started at 12:21:49; the firewall asked and
accepted; one first read, 0.88 s (the bridge up after 2.0 s), and requests ran at once
(`20261221_122248_338_c0e7`, 3.2 s). With the session opened right after the login (2026-12-18, twice) the reads took
~91 s each for ~7 minutes. **The slow minutes belong to the PC's start-up, counted from the login, not to innot's
session**: about 7 minutes after logging in innot is ready at once.

The setup (2026.12.19.5) offered `D:\\innot` by itself on its folder page: **.15's fix passed**.

Next: P3 with the colleague (the handover).

