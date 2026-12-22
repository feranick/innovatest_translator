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

Since 2026.12.21.1 (planning.md 2): `hardness_test` is START pressed by the person at the PC; `hardness_test_remote`
(the admin's) is START pressed by innot after the go-ahead. P3.1, P3.2 and P3.4 are run with `hardness_test_remote`.

Results go to planning.md section 3, with each request's id.

## P4. `method` (2026.12.21.14; Impressions' Method popup: the pointer moves, the turret may turn)

Impressions on its main screen, no popup open, the emergency stop within reach. Each with the go-ahead.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P4.1 | `method` to another method's scale (HV 0.5 -> HR15T) | the pointer; the main screen | Method, then the method, then the scale pressed; the main screen shows the scale; no popup left open; the result's `steps` |
| P4.2 | `method` to the scale already shown | the result | `changed: false`, nothing pressed |
| P4.3 | `method` back (HR15T -> HV0.3) | as P4.1 | as P4.1 |
| P4.4 | `method` to a scale disabled on this tester (HV0.1) | the result; the screen | refused before the scale is pressed; since .17 the popup closed again by Escape |
| P4.5 | `method` HR15T then `hardness_test_remote` HR15T in one request, Impressions on HV 0.3 | the result | the test checked against HR15T, not refused for HV 0.3 before the go-ahead; then run |

## P5. `overview` (2026.12.22.1; the stage moves about 52 mm in Y and back)

The sample on the stage, the way around the stage clear, the emergency stop within reach. Each with the go-ahead.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P5.1 | `overview` | the stage; the result | the stage goes under the camera and back; `live.png` and `overview.png` show the whole sample; `returned.off_by_mm` <= 0.05; `camera_offset_mm` about (-0.25, 51.94) |
| P5.2 | Turn the overview on by hand, then a `hardness_test_remote` | the result | refused before the question: "overview is on" |
| P5.3 | With it still on, `overview` | the result | refused: "already on", nothing pressed; then leave it by hand |

## P11. `turret` (2026.12.22.23; an objective turned into place by a click on the wheel)

The indenter up, the way clear. Each with the go-ahead.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P11.1 | After a Rockwell test (Autofocus greyed, the live view dark): `turret` to "10x" | `from` (told from the export row), the click, `seconds`; the live view | "HR1/16" -> "10x"; Autofocus enabled; the live view shows the sample |
| P11.2 | `turret` to "10x" again | the result | `changed` false, nothing pressed |
| P11.3 | The sitting with `turret` 10x after its Rockwell test | the whole result | the next sitting's Vickers can follow at once |

## P12. `sample` (2026.12.22.24; the overview, then where a sitting's tests go)

A sample loaded and the stage under it (the cross on the sample in the overview). Each with the go-ahead.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P12.1 | `sample` with `vickers` HV0.3 count 3, `rockwell` HR15T, on a sample with old indents | `plan_picture` (get_image); `plan`; `sitting` | the outline on the sample's edge; the old indents ringed; the Vickers spots and the Rockwell spot inside, clear of them; the stage back within 0.05 mm |
| P12.2 | The same on a fresh sample, `new_sample` true | as P12.1 | the line near the sample's middle |
| P12.3 | `run_studies` with P12.1's `sitting`, unchanged | the whole result; the indents in the live view | one go-ahead; the indents where `plan` put them (`at`, within 0.01 mm); the turret back on 10x |
| P12.4 | `sample` again after P12.3 | `plan_picture` | P12.3's tests known (orange), the new plan clear of them |
| P12.6 | `sample` with `label` "brass 1" on the brass sample, its sitting run; then `sample` with `label` "brass 1" again, and with `new_sample` and another label (2026.12.22.33) | `indents_this_label`, `indents_other_samples`, `warning` | the sitting's tests carry `sample_label`; planned again with its label, kept clear of them; with another label and `new_sample`, no warning from them |
| P12.7 | `sample` on a sample of another thickness than the last focused one (2026.12.22.35) | `focus`; `overview_scale`; `plan.png` | Autofocus first (the head moves to the new surface); the outline on the sample's edge; a known size (the foil, the 1 cm sample) right in mm |
| P12.5 | `sample` on this sample with no `since` (2026.12.22.26) | `warning`, `off_sample` | the morning's tests (Y about 56.5-57.2) listed off the sample; then with `since` "16:00": `indents_before_since` counts them, no warning, P12.3's tests still known |

## P10. The archive question when the method changes (2026.12.22.16; `method`'s `archive`, `archive_name`)

Tests in RESULTS. Each with the go-ahead.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P10.1 | `method` to another scale, no `archive` | the result | refused before the question: "will ask whether to save its RESULTS ... say archive" |
| P10.2 | `method` HV0.3 `archive` "save" `archive_name` "innot P10 <date>" | `archive` in the result; Archive folder | Yes, the Name set (read back), Ok; the archive's files listed; RESULTS empty; the new scale shown |
| P10.3 | a test, then `method` back with `archive` "discard" | the result; RESULTS | No pressed; the new scale shown; what RESULTS shows after No recorded |
| P10.4 | the whole sitting in one request: `method` HV0.3; `hardness_test_remote` HV0.3 `count` 3; `method` HR15T `archive` "save" `archive_name`; `goto` dx_mm -2; `hardness_test_remote` HR15T | the whole result | one go-ahead; 3 Vickers, the archive saved, 1 Rockwell |

## P9. A series, and a sample's sitting in one request (2026.12.22.15; his aim: 3 Vickers and 1 Rockwell per sample)

A polished sample, the indenter up, the way clear, the emergency stop within reach; the stage on a clear area at
least 3 mm from the sample's edges (towards the sample's middle for P9.2's move). One go-ahead for each request.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P9.1 | `method` HV0.3 if needed, then `hardness_test_remote` HV0.3 `count` 3 | `tests` (each `at`), `moves`, `series`, the indentation pictures | 3 tests, 0.25 mm apart in X (from the export rows' X), each its own indent; diagonals checked; mean and spread |
| P9.2 | `method` HV0.3; `hardness_test_remote` HV0.3 `count` 3; `method` HR15T; `goto` dx_mm -2.0; `hardness_test_remote` HR15T | the whole result | one go-ahead; 3 Vickers and 1 Rockwell, the Rockwell 2 mm from the line's last Vickers indent; the scales right |

## P8. `goto` by a distance (2026.12.22.13; `dx_mm`, `dy_mm`: the route chosen, the rest by a live double-click)

As P7. Each with the go-ahead; each result gives `route`, `moved_mm` and `off_target_mm`.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P8.1 | `goto` dx_mm 0.1 | `route`, `off_target_mm` | `["live"]`; within 0.01 mm |
| P8.2 | `goto` dx_mm 1.5 | the same | `["overview", "live"]` (or `["overview"]` when the overview lands within 0.005 mm); within 0.01 mm |
| P8.3 | `goto` dy_mm -1.0 | the same; the overview step's `mm_per_px.y` | the overview's Y scale and sign measured (taken as X's until then); within 0.01 mm |
| P8.4 | `goto` dx_mm -1.6, dy_mm 1.0 | the stage | back within 0.01 mm of where P8.1 began |

## P7. `goto` (2026.12.22.11; a double-click on Impressions' view moves the stage there)

The indenter up, the way around the stage clear, the emergency stop within reach, Impressions on the main screen
(Tools closed), the live view at 100 % zoom. Each with the go-ahead.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P7.1 | `goto` live, fx 0.5, fy 0 | `moved_mm`, `mm_per_px`, `live.png` | the stage moves in one axis only (which, and its sign, recorded); mm per px recorded |
| P7.2 | `goto` live, fx 0, fy 0.5; then fx -0.5, fy -0.5 | the same | the other axis; back near the start: the scale the same both ways |
| P7.3 | `goto` overview, fx 0.2, fy 0 (a spot on the sample) | `move` (under the camera), `kept`, `read` (the live view after) | the stage keeps the move after the overview is off (`kept.off_by_mm` <= 0.05); mm per px of the overview recorded |
| P7.4 | `goto` while the zoom panel is open | the result | refused before the question: "busy" |

## P6. `nudge` (2026.12.22.10; the stage moves with Impressions' on-screen pad)

The indenter up, the way around the stage clear, the emergency stop within reach, Impressions on the main screen.
Each with the go-ahead; each result's `presses` give the move of every press (`moved_mm`) and its timeline.

| # | Do | Look at | Passed when |
|---|---|---|---|
| P6.1 | `nudge` right, once (0.15 s) | `moved_mm`; the live view | the stage moves a small step, X only; the step's size recorded |
| P6.2 | `nudge` right, 3 times | each press's `moved_mm` | each the same step (a fixed step per press), or not (recorded) |
| P6.3 | `nudge` right, once, `hold_s` 1.0 | `moved_mm`, the timeline | the same step as P6.1 (a step per press) or longer (it moves while held): recorded |
| P6.4 | `nudge` up once, then left, down, `right_up` | the signs of `moved_mm` | which way +X and +Y go on the pad, recorded |
| P6.5 | P6.1 at another zoom (`btnZoom`) or objective, if any | `moved_mm` | the step the same or scaled with the zoom: recorded |
| P6.6 | Turn the overview on by hand, then `nudge`; leave it, then at once `nudge` | the result | refused before the question: "overview is on", then "busy" (Method disabled) |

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

Results, 2026-12-21 12:36-17:35 (innot 2026.12.21.1 to .16, with his colleague; P3 and P4). Every test asked for the
go-ahead; from 15:30 the go-ahead was answered in the chat (`operator.chat_answers` on, a Yes/No card), else in the
session window.
- **By hand:** Rockwell HR15T 87.2 (12:36, depth 0.0128); Autofocus ~13 s (the screen locks, Z moves, then unlocks;
  START works as soon as it ends); a Vickers HV 0.3 series of three started at the PC through `hardness_test`
  (`20261221_134619_314_66d2`): 228.6, 199.9, 185.0, diagonals 3.51, 1.36, 4.45 % (within 5 %).
- **P3.1 passed** (answered No: "the person said no", nothing pressed). **P3.4 passed** (another scale: refused before
  the question, since .21.1). **P3.5 passed** (the Help menu open: refused in 0.7 s).
- **P3.2, START by innot.** Invoke did nothing (.21.1). START by its mouse messages started r1 (196.2, 0.45 %) and r2
  (`20261221_140901_790_5d94`: 198.9 HV 0.3, TEST PROGRESS seen 3.7 s after the press, the result at 39.9 s, d1/d2 0.91
  %), right after the series by hand; later presses did nothing (r7-r14), by message, a quick click or after Autofocus,
  START drawn blue or not. **With the pointer resting on START, the press worked** (r15, `20261221_152905_296_a15a`:
  198.9, 3.71 %): `point` (.11) moves the pointer onto START first. r16 ran but innot gave up on it (its 15 s counted
  from before Autofocus: fixed .12); r18 (`20261221_160014_457_6053`: 183.3, 0.91 %) returned no row (TEST PROGRESS
  closed ~3 s before RESULTS had it: fixed .13). **Passed on .13:** Autofocus by click (18-21 s), then START by
  `point`, nobody at the mouse, three times at fresh spots: s1 181.7 (3.56 %, `20261221_161257_947_416d`), s2 187.2
  (0.42 %, `..._161430_727_215f`), s3 208.5 (0.95 %, `..._161623_835_220b`, the go-ahead from the chat card); TEST
  PROGRESS 2.2 s after the press, the result 39-41 s after it; their series 192.5 mean, 14.2 std, 181.7-208.5 (range
  26.8). Rockwell rw1 (`20261221_161946_103_f3a5`, HR15T after Autofocus): 87.6, depth 12.4 µm, the result 24.5 s
  after the press; afterwards Autofocus greyed (with Visual, Tools, the colour switch): still unexplained.
- **The menus** (16:24-16:46, requests `20261221_162850_807_7259` to `20261221_164620_474_3db6`, read only, except the
  dwell time stepped to 11 and back to 10 by hand): planning.md 1.6.
- **P4 (method).** .14: the Method popup "did not open" (`20261221_170509_834_58ae`: a popup's id is its panel's;
  fixed .15). .15: the popup seen, Rockwell's grid not opened by the pointer resting on it (`..._171952_620_239e`).
  .16: **P4.1 passed** (`20261221_173127_190_01a1`, 7.1 s: the grid opened when Rockwell was pressed, after the glide
  did not); **P4.2 and P4.3 passed** (`20261221_173210_169_ce8e`: HR15T "already shows it", 1.6 s; HV 0.3 in 7.6 s,
  again by pressing Vickers); **P4.4 passed** (`20261221_173245_177_e910`: "'HV0.1' is disabled in Vickers's grid",
  nothing pressed; the popup left open, closed by hand: .17 closes it). Impressions left on HV 0.3.

Next: P4 on .17 (the method pressed at once; P4.4's popup closed by innot), P4.5; a pattern kind (Line) planned
(planning.md 1.6).

Results, 2026-12-22 10:08-10:09 (innot 2026.12.21.16, read only): the overview camera, turned on and off by his
colleague, read in both states (planning.md 1.7). `live.png` with it on shows the whole sample.

Next: P4 on .17 (now 2026.12.22.1), P4.5, P5.

Results, 2026-12-22 11:02 (innot 2026.12.22.3): P5.1 (`20261222_110244_468_12c5`, the go-ahead from the chat card)
refused before pressing: "innot cannot tell whether Impressions' overview is on". The read after it
(`20261222_110355_269_aee0`): the overview off, the stage X 60.2964, Y 60.7483 mm, only `btnInFocus` disabled
(`directShowCamera` enabled, disabled at 10:09). Fixed in 2026.12.22.4 (`cameraView` disabled with START enabled).

Results, 2026-12-22 11:18 (innot 2026.12.22.4): **P5.1 passed** (`20261222_111811_356_06cd`, the go-ahead from the chat
card; his colleague watched): the overview on in 10.0 s, the stage from X 60.2964, Y 60.7483 to X 60.0475, Y
112.6887 mm (through Y 87.78), `overview: true`, `live.png` the whole sample; off in 7.6 s, back at X 60.2962, Y
60.7487 (off by 0.0004 mm, limit 0.05); `camera_offset_mm` X -0.2489, Y +51.9404. `overview.png` was the Overview.bmp
of 10:09: Impressions wrote a new one at 11:19:09, when the overview was turned off (read `20261222_111943_262_5e2f`).
Fixed in 2026.12.22.5 (saved after "off", only one newer than the request).

Results, 2026-12-22 11:43-11:46 (innot 2026.12.22.5, go-aheads from the chat card):

- **P5.1 again: passed** (`20261222_114358_478_2480`): on in 11.2 s (X 60.2962, Y 60.7486 -> X 60.0475, Y 112.6888
  mm), off in 7.5 s, back off by 0.0001 mm; `camera_offset_mm` X -0.2487, Y +51.9402. `overview.png` 2016 x 1512
  from the Overview.bmp of **11:45:17** (this request's): the whole mount, the sample square in it, indents seen.
- **P5.2: passed** (`20261222_114604_970_f728`): the overview on by hand, a `hardness_test_remote` HV0.3 refused in
  3.7 s, no question: "Impressions' overview is on (its button blinks): ... leave the overview first".
- **P5.3: half** (`20261222_114611_119_ae66`): the overview still on, an `overview` asked the go-ahead question;
  after "yes" it failed in 1.51 s "Impressions' overview is already on ...", nothing pressed. Fixed in 2026.12.22.7:
  refused before the question (`overview_ready`).

Results, 2026-12-22 11:57 (innot 2026.12.22.7): **P5.3 passed** (`20261222_115742_277_e2b6`): the overview still on
(Y 112.6893), an `overview` refused in 3.7 s with no question: "Impressions' overview is already on (its button
blinks): leave it at the PC, then ask again". **P5 done.**

Results, 2026-12-22 11:58-12:01 (innot 2026.12.22.7, the go-ahead from the chat card; nothing moved by hand but the
overview left, which put the stage back at X 60.2962, Y 60.7490, a spot not tested before):

- Reads while his colleague left the overview by hand: for about a minute 78 controls disabled (Method among them)
  with START enabled; settled at 11:59:24 (planning.md 1.7).
- **P4.5: passed** (`20261222_115935_290_28aa`): `method` HR15T then `hardness_test_remote` HR15T, Impressions on
  HV 0.3: not refused before the question (one question for both); the method set in 5.2 s (Method, the popup,
  `btnRockwell`, the grid, `btnHR15T`, shows HR15T); Autofocus 17.5 s, START pressed by innot (point), the result
  in 28.5 s: **87.5 HR15T** (depth 12.5 µm), at X 60.2962, Y 60.7490 mm; the export row read. After it
  `btnAutoFocus` disabled again (as after rw1 on 2026-12-21, still unexplained).

Next: a check that refuses a test while Impressions is busy (Method disabled); the stage moves for finding a new
area (planning.md 1.8).

Results, 2026-12-22 12:24-12:26 (innot 2026.12.22.10, the go-aheads from the chat card):

- Before them the stage was at X 60.3126 (X 60.2962 at 12:04): moved between, not by innot.
- **P6.1 passed** (`20261222_122433_053_08ba`): `right` once, 0.15 s: **X +0.0038 mm**, Y 0; the new X read 2.4 s
  after the press, still at 5.5 s; 8.3 s for the press.
- **P6.2 passed** (`20261222_122509_676_2ea6`, n2): `right` 3 times, 0.15 s: X +0.0042, +0.0037, +0.0040 mm (a
  fixed step of about 4 µm per press), 8.1-8.5 s each.
- **P6.3 passed** (same request, n3): `right` once held 1.0 s: X +0.0042 mm, the same step: **the stage does not
  move while held**; one press, one step.

At about 4 µm and 8 s a press, 1 mm takes about 250 presses (half an hour): the pad's arrows are a fine
adjustment, not the way to a new area. To find at the PC: a setting for the arrows' step, whether the step
depends on the zoom (P6.5), what "O" does, whether clicking or double-clicking on the live view or the overview
moves the stage there, and what Impressions serves on TCP port 3000.

Results, 2026-12-22 12:53-12:55 (innot 2026.12.22.11, Tools closed, zoom 100 %, the go-aheads from the chat card;
the stage at X 73.6043, Y 57.6695, where his colleague left it):

- **P7.1 passed** (`20261222_125321_160_61af`): live, fx 0.5 (195 px right of the cross, the view 780 x 624 px):
  **X +0.1427 mm**, Y 0, in 3.8 s: screen right is +X, **0.000732 mm/px**.
- **P7.2 passed** (`20261222_125347_260_2f65`): live, fy 0.5 (156 px down): **Y -0.1119 mm** (X +0.0028): screen
  down is -Y, 0.000717 mm/px; then (-0.5, -0.5): X -0.1370 (0.000703 mm/px), Y +0.1117; back at X 73.6128, Y
  57.6693: 0.0085 mm in X and 0.0002 mm in Y from the start of P7.1.
- **P7.3 failed safe** (`20261222_125426_446_d7b0`): overview on, then refused before the double-click: "another
  window is over Impressions' cameraView there"; the overview off again, the stage back at X 73.6126, Y 57.6698.
  With the overview on, the picture is another control's: fixed in 2026.12.22.12 (`directShowCamera` double-clicked
  when the overview is on; the refusal names the window found).

Results, 2026-12-22 13:07 (innot 2026.12.22.12, the go-ahead from the chat card): **P7.3 passed**
(`20261222_130652_973_c2a7`): the overview on in 9.1 s (X 73.6126, Y 57.6698 -> X 73.3637, Y 109.6101); the
double-click on `directShowCamera` 78 px left of the cross: **X -7.7425 mm** under the camera in 2.6 s (**0.0993
mm/px**); the overview off in 8.6 s: the stage at X 65.8698, Y 57.6703, **the move kept** (-7.7428, +0.0005 mm:
off by 0.0005 mm). The live view after it: the sample's surface (scale bar 140 µm at 100 %); the small overview's
red cross on the sample. P7.4 (refused while the zoom panel is open) is the same check as the `nudge` refused at
12:33 (`20261222_123358_405_8b5b`: "busy").

So innot moves the stage: through the live view by up to about 0.28 mm in X and 0.22 mm in Y a double-click
(0.72 µm/px), and through the overview by up to about 38 mm in X a double-click (0.099 mm/px; the 10 mm limit
applies), the move kept within 0.001 mm. Screen right is +X; screen down is -Y (live view; the overview's Y to
measure).

Results, 2026-12-22 13:22-13:25 (innot 2026.12.22.13, the go-aheads from the chat card):

- **P8.1 passed** (`20261222_132206_574_ce7f`, p81): dx_mm 0.1: route `["live"]`, X +0.0995 mm (off 0.0005), 5.9 s.
- **P8.2 passed** (p82): dx_mm 1.5: route `["overview", "live"]`: under the overview camera X +1.4886 (15 px,
  0.09924 mm/px), kept within 0.0004 mm; the live double-click X +0.0116: **X +1.5004 mm** (off 0.0004), 45.9 s.
- **P8.3 passed** (`20261222_132318_694_4d1a`, p83): dy_mm -1.0: under the camera Y -0.9927 (10 px down: **the
  overview's Y 0.09927 mm/px, screen down -Y**, as the live view's); the live double-click Y -0.0071: **Y -0.9996
  mm** (off 0.0004), 44.3 s.
- **P8.4 passed** (p84): dx_mm -1.6, dy_mm 1.0: X -1.5997, Y +1.0000 (off 0.0003); the stage at X 65.8701, Y
  57.6700: **within 0.0002 mm of where P8.1 began** (X 65.8699, Y 57.6701), 52.8 s.

Results, 2026-12-22 13:45-13:49 (innot 2026.12.22.15, the go-ahead from the chat card): **P9.1 passed**
(`20261222_134547_006_fa39`, 243.6 s): `method` HV0.3 (already shown: nothing pressed), then `hardness_test_remote`
HV0.3 `count` 3, one go-ahead:

| Test | X, Y (mm, export row) | HV 0.3 | d1, d2 (mm) | d1-d2 (% of mean) |
|---|---|---|---|---|
| 1 | 65.8699, 57.6701 | 159.1 | 0.05791, 0.06035 | 4.13 (within 5) |
| 2 | 66.1198, 57.6700 | 172.9 | 0.05650, 0.05694 | 0.78 (within 5) |
| 3 | 66.3698, 57.6701 | 127.8 | 0.06278, 0.06919 | **9.71 (beyond 5: flagged)** |

The moves: X +0.2498 and +0.2499 mm, live view only (off target 0.0002, 0.0001). The series: mean 153.267, std
23.109, range 45.1 HV 0.3. Autofocus 17-18 s each; test to result 37.8-39.7 s. Test 3's indentation picture shows
its indent in the middle and test 2's at the left edge, 0.25 mm apart. Tests 2 and 3: START's colour read as
`null` after Autofocus (test 1: blue), START pressed after the wait as before.

Results, 2026-12-22 13:50-14:03 (innot 2026.12.22.15, the go-aheads from the chat card): **P9.2 in two parts.**

- `20261222_135024_244_6583`: `goto` dy_mm -0.5 (through the overview: Y -0.4963 under the camera, kept within
  0.0002; off target 0.0037: no live step, within 0.005), `method` HV0.3 (already shown), `hardness_test_remote`
  HV0.3 `count` 3: **145.0** (X 66.3698, Y 57.1738; d 4.76 %), **173.0** (X 66.6197; 2.57 %), **153.7** (X
  66.8695; **5.50 %, flagged**); mean 157.233, std 14.331, range 28.0 HV 0.3; moves +0.2498, +0.2498 mm. Then
  `method` HR15T **failed**: after `btnHR15T` Impressions showed a WarningForm "Do you want to save your results into
  an archive?" (Cancel, No, Yes) and stayed on HV 0.3; innot answered nothing, `goto` and the Rockwell test were
  skipped. His colleague pressed Yes: SAVE ARCHIVE (Name, Operator "MIT Hardness", Scale "HV 0.3", Test Pattern
  "Single point"; Location; Cancel, Ok; an on-screen keyboard; ids read by diagnostics
  `20261222_135917_065_182f`), typed a name, Ok: `Archive\innot test.tar` (141,475,840 bytes), `.db`, `.md5` at
  13:59:52-53; RESULTS emptied (`HV0.3.db` 21,680 -> 2,744 bytes); Impressions on HR15T (`20261222_140039_193_8792`).
- `20261222_140051_083_c37b`: `goto` dx_mm -2.0 (overview X -1.9851, kept within 0.0002; live -0.0148: X -1.9999,
  off 0.0001) and `hardness_test_remote` HR15T: **87.6 HR15T** (depth 12.4 µm) at X 64.8697, Y 57.1739; Autofocus
  18.6 s; result 27.8 s after START; after it `btnAutoFocus` disabled (as on 2026-12-21).

So one sample's 3 Vickers and 1 Rockwell ran with innot moving the stage throughout; the archive question is answered
by the request from 2026.12.22.16 (P10).

Results, 2026-12-22 14:19 (innot 2026.12.22.16): **P10.1 passed** (`20261222_141924_863_6501`): `method` HV0.3 with
RESULTS holding the 14:02 Rockwell test and no `archive`: refused in 3.8 s, no question: "Impressions will ask
whether to save its RESULTS (1 now) into an archive ... say archive". **P10.4 refused before the question**
(`20261222_141934_932_5a5f`): its Vickers series' check read Autofocus "covered by 'IMPRESSIONS'": Autofocus is
greyed out after a Rockwell test, and a disabled button takes no point (WindowFromPoint names the main window); the
series came after a method change, which changes the screen. Fixed in 2026.12.22.17: a greyed-out Autofocus is
named so; a test after a `method` in the same request is not checked for Autofocus beforehand (it is when pressed).

Results, 2026-12-22 14:35-14:36 (innot 2026.12.22.17): **P10.4 passed its checks** and the go-ahead
(`20261222_143503_915_f836`): `goto` dy_mm -1.0 from X 65.7231, Y 67.8038 (where his colleague left it, RESULTS
holding a 105.0 HV 25 test made at 14:32): overview Y -0.9930, kept within 0.0003, live -0.0072: Y -0.9999 (off
0.0001). Then `method` HV0.3 `archive` "save" **failed**: after `btn300gf` Impressions asked the archive question and
innot did not see it: the question's text is "Do you want to save\nyour results\ninto an archive?" (line breaks;
diagnostics `20261222_143640_691_083b`: WarningForm > panelBackround > btnNo, btnCancel, btnYes, labWarningMessage).
The question left open at the PC. Fixed in 2026.12.22.18 (the text's whitespace made single spaces).

Results, 2026-12-22 14:51-14:54 (innot 2026.12.22.18). Before it a read (`20261222_145150_356_c7a0`): the stage at X
65.7235, Y 66.8037, the live view on the sample, the small overview's red cross near the sample's top edge; so the
line was started 2 mm in. **P10.4** (`20261222_145206_224_a367`): `goto` dy_mm -2.0: overview Y -1.9856, kept within
0.0006, live -0.0148: Y -1.9998 (X 65.7235, Y 64.8038). `method` HV0.3 `archive` "save": the question seen and Yes
pressed; SAVE ARCHIVE opened (read after: the window "Save Archive"), but innot's wait for it (`top_ids`) did not see
it in 10 s: it sits inside MainForm, whose tree `top_ids` does not read. Nothing typed; SAVE ARCHIVE left open at the
PC. Fixed in 2026.12.22.19 (`find`, as the diagnostics found it).

Results, 2026-12-22 15:05-15:10 (innot 2026.12.22.19): **P10.4** (`20261222_150526_917_64c4`, from X 65.7236, Y
64.8035, no first move): `method` HV0.3 `archive` "save": the question seen, Yes, SAVE ARCHIVE found, the Name set,
Ok: **`Archive\innot P10 before 2026-12-22.tar` (97,894,400 bytes), `.db`, `.md5` written at 15:09:13**; RESULTS
emptied (`HV25.db` 5,896 -> 2,744 bytes); Impressions on HV 0.3 (read `20261222_151019_348_dd65`). But innot then
waited 60 s for SAVE ARCHIVE to go and failed: the form stays in the tree (hidden) after Ok. The Vickers series and
the rest skipped. Fixed in 2026.12.22.20: the form counts as gone when hidden, or when the new scale shows; a written
archive is taken as done.

Results, 2026-12-22 15:24-15:33 (innot 2026.12.22.20, the go-ahead from the chat card): **P10.4 passed (and
P10.2 within it)** (`20261222_152425_308_b9e9`, 431.5 s, one go-ahead): `method` HV0.3 (already shown); 3 Vickers
0.25 mm apart (moves +0.2497, +0.2499, live only): **140.8** (X 65.7236, Y 64.8035; d 1.80 %), **167.1** (X 65.9735;
0.85 %), **187.2** (X 66.2236; 1.78 %) HV 0.3, mean 165.033, std 23.269, range 46.4; `method` HR15T `archive` "save"
in 12.6 s: the question answered Yes, SAVE ARCHIVE's Name set, Ok, **`innot P10 vickers 2026-12-22` .db, .md5, .tar
written**, HR15T shown; `goto` dx_mm -2.0 (overview, live): X -1.9995 (off 0.0005), 52.9 s; **87.3 HR15T** (depth
12.7 µm) at X 64.2240, Y 64.8033, Autofocus 17.7 s, result 28.1 s after START. **His aim reached: a sample's 3
Vickers and 1 Rockwell in one request, the stage, the methods and the archive all by innot.** Left: P10.3
(`archive` "discard"), the `sample` kind (the starting spot from the overview).

Results, 2026-12-22 15:33-15:35 (innot 2026.12.22.20): **P10.3 passed** (`20261222_153312_850_00ff`): RESULTS holding
the 15:31 87.3 HR15T test, `method` HV0.3 `archive` "discard": Method, Vickers, `btn300gf`, at 8.5 s "archive
question: no (btnNo) pressed", HV 0.3 shown at 9.9 s. After No (read `20261222_153453_989_6a28`): RESULTS empty,
`HR15T.db` 2,736 bytes (15:34:46), no new archive; `LiveExport.csv` (Y:) still holds the 87.3 HR15T row.
`btnAutoFocus` still disabled on HV 0.3 (disabled after the Rockwell test at 15:31; not enabled by the method
change).

Results, 2026-12-22 15:50 (innot 2026.12.22.23, the go-ahead from the chat card): **P11.1 passed**
(`20261222_155004_740_5ce5`, 27.6 s, the study 4.1 s): `turret` to "10x", `from` "HR1/16" (from the newest export
row, the 15:31 HR15T test), the click at (-21, -56) px from `btnTurret`'s centre (pointer 1702, 217); Autofocus
enabled; `left_changed`: MainForm's disabled controls from BtnColorSwitch, btnAutoFocus, btnInFocus, btnMeasure,
btnTools, btnVisual, directShowCamera to btnInFocus, directShowCamera. He confirmed at the PC: "current position is
10X". Found then: the export's newest row still names HR1/16, so P11.2 (to "10x" again) would have been told
HR1/16 and clicked the position 200 deg round from 10x. Fixed in 2026.12.22.24 before P11.2: innot remembers the
tool it turned into place (`turret.json`) until a test is made, and refuses when Autofocus disagrees with the tool
it is told.

Results, 2026-12-22 16:06-16:19 (innot 2026.12.22.24, the go-ahead from the chat card each time). **P12.1 passed**
(`20261222_160627_257_cc24`, 73.6 s, the study 35.5 s): the overview from X 64.2240, Y 64.8033, back within 0.0007
mm (camera offset X -0.2488, Y 51.9405); the sample found (251.2 mm2, threshold 39), 7 indents seen, 17 known (16
from innot's records, 1 export row); `plan.png`: the outline on the sample's edge, the P10.4 tests ringed at and right
of the cross; 7 known tests (P9 and his colleague's HV 25, Y about 56.5-57.2) ringed below the sample, on the mount
(not answered: whether the sample was moved since the morning). The tool in place not told: HR1/16 from the export
row, Autofocus enabled (the 2026.12.22.24 check), so no turret first. The plan: Vickers at X 61.2241-61.7241, Y
67.2040; Rockwell at X 62.9241, Y 68.8040. **P12.3 passed** (`20261222_160907_391_7cde`, the sitting unchanged, one
go-ahead, 587.2 s): `method` HV0.3 already shown; `goto` X -3.0, Y +2.4 (overview, live): off X 0.0001, Y 0.0;
**157.4** (X 61.2242, Y 67.2041; diagonals 5.00 %, within), **169.8** (X 61.4740; 2.55 %), **159.4** (X 61.7240;
8.89 %, flagged) HV 0.3, mean 162.2, std 6.657, range 12.4, moves +0.2496, +0.2498 (live); `method` HR15T: the
archive `innot P12 vickers 2026-12-22 1607` (.db, .md5, .tar); `goto` X +1.2, Y +1.6: off X -0.0006, Y -0.0002;
**87.6 HR15T** at X 62.9235, Y 68.8040 (Autofocus 17.7 s); `turret` 10x from HR1/16 (the new export row), 3.2 s,
Autofocus enabled. Every test within 0.0006 mm of where the plan put it. `left_changed`: btnMeasure and btnMode
disabled after it, MainForm's text "1". **His aim, from loading the sample on: the overview, the plan and the sitting
by innot, two go-aheads.** Left: P11.2, P12.2 (a fresh sample), P12.4 (the plan again, clear of P12.3's tests).
He answered at 16:20 that the sample was moved once since the morning: the 7 tests off its outline were made before
that. Hence 2026.12.22.26 (`since`, the warning; P12.5).

Results, 2026-12-22 16:35-16:36 (innot 2026.12.22.26, `20261222_163517_449_1629`, one go-ahead from the chat card):
**P11.2 passed**: `turret` to "10x": `changed` false, "10x already in place (turned into place by innot at
2026-12-22 16:18:53)", Autofocus enabled, nothing pressed (1.97 s). **P12.5 failed**: `sample` without `since`: "no
room on this sample for the Vickers line and the Rockwell spot". Its `live.png`: a glare on the mount below the
sample put Otsu's threshold at 78 (the sample ~52-58, the mount 27-45, the glare ~181), so the region taken was the
glare, 33.9 mm2 at X -1.0, Y -15.0 mm from the cross (found again from the picture in the cloud). Fixed in
2026.12.22.27 (planning.md 1.8, "A glare"): on that picture the sample found, 246.4 mm2, threshold 48, its outline on
the edge. P12.5 to repeat.

Results, 2026-12-22 16:52-17:02 (innot 2026.12.22.27, the go-ahead from the chat card each time). `20261222_165234_162_cc66`:
refused after the go-ahead, nothing pressed: "Impressions' overview button is covered by 'Data (D:)' at the PC"
(an Explorer window); moved away. **P12.5 passed** (`20261222_165637_764_a03b`, no `since`): the overview back within
0.0009 mm; the sample found under the cross (246.3 mm2, threshold 48, convex hull), 7 indents seen, 18 known; the
`warning` with `off_sample` listing 9 tests: 87.6 HR15T of 2026-12-21 16:20, the six HV0.3 of 13:47-13:55, 87.6
HR15T of 14:02, 105.0 HV25 of 14:32 (Y 56.6-57.7). Then (`20261222_165814_655_2690`) `since` "15:00" (the move
after 14:32: P10.4's tests from 15:24 are on the sample): `indents_before_since` 12, 8 known, no warning; the
Vickers line at X 61.3239-61.8239, Y 66.9052 (0.3 mm below P12.3's), the Rockwell spot at X 59.8239, Y 65.2052.
**P12.4 passed within it**: P12.3's tests known (the line, the HR15T at the cross) and kept clear of. Seen: one
faint bright spot at X +0.34, Y -2.34 mm from the cross counted as an indent at 17:01 and not at 16:57 (8 seen, not
7), which moved the Rockwell spot from X +0.9, Y -1.9 (0.68 mm from it) to X -3.1, Y -3.6: a spot near the
detection's limit (raw 35 above an 8 px blur) can come and go between two overviews; each plan uses the picture it
took.

Results, 2026-12-22 17:05-17:13 (innot 2026.12.22.27, `20261222_170451_355_0a22`, the 17:01 plan's sitting unchanged,
one go-ahead from the chat card, 467.6 s): **P12.3 passed again.** `method` HV0.3 from HR15T (Impressions was on
HR15T after the 16:18 Rockwell test, not on HV 0.3 as the chat's card said; the request's own question named the
archive): the archive question answered, `innot P12 before 2026-12-22 1701` written (the 16:18 HR15T test); `goto` X
-1.6, Y -1.9: off X -0.0002, Y 0.0005; **187.1** (X 61.3236, Y 66.9051; diagonals 1.78 %), **128.8** (X 61.5733;
2.89 %), **162.6** (X 61.8231; 3.27 %) HV 0.3, moves +0.2496, +0.2497 (live); `method` HR15T: `innot P12 vickers
2026-12-22 1701` written; `goto` X -2.0, Y -1.7: off X 0.0004, Y -0.0002; **87.6 HR15T** at X 59.8233, Y 65.2045;
`turret` 10x from HR1/16, 4.2 s. **Found:** the Vickers `series` had n 2 (128.8, 162.6), without the first test:
its start was the RESULTS rows before the request (1, the 16:18 test), but the method change had emptied RESULTS;
the Rockwell's `series` was null the same way. Fixed in 2026.12.22.29: a test after a method change counts its
series from RESULTS' first row. (P10.4 and P12.3 began with RESULTS empty.)

Results, 2026-12-22 17:16-17:17 (innot 2026.12.22.27, `20261222_171617_558_15b8`, the go-ahead from the chat card):
**P12.2 not passed: no fresh sample was under the cross.** `sample` with `new_sample` true from X 59.8233, Y
65.2045 (where the 17:05 sitting's Rockwell test left the stage): the same sample (the same cluster of four Rockwell
indents in `plan.png`), found at threshold 40 (253.5 mm2, the region under the cross), 9 indents seen, none known.
The plan put the Vickers line at X 61.2232-61.7232, Y 67.2050 and the Rockwell spot at X 62.9232, Y 68.8050: P12.3's
own spots (16:09: X 61.2242-61.7242, Y 67.2041; X 62.9235, Y 68.8040) to within 1 µm, its HV0.3 indents too small to
show and its HR15T one not seen. The sitting was not run. Shown: the plan is the same each time for the same sample
and records; `new_sample` on a used sample tests the same spots again. Since 2026.12.22.30 the tests innot knows of
are still checked when `new_sample` ignores them: drawn grey in `plan.png`, `indents_ignored`, and a `warning` with
`on_ignored` when planned spots fall on them. P12.2 to repeat with a fresh sample.

Results, 2026-12-22 17:29-17:31 (innot 2026.12.22.30, `20261222_172941_128_0e77`, the go-ahead from the chat card):
`sample` with `new_sample` true, again on the P12.3 sample (still under the cross): the same plan as at 17:17 (the
Vickers line X 61.2232-61.7232, Y 67.2053; the Rockwell spot X 62.9232, Y 68.8053), now with `indents_ignored` 13
and the **`warning`** "new_sample: 13 of innot's tests of the last 24 h lie on this sample's outline, and the
planned spots fall on 4 of them", `on_ignored` naming P12.3's 157.4, 169.8, 159.4 HV0.3 (16:14-16:16) and 87.6
HR15T (16:18); the warning first in `next`. **The 2026.12.22.30 check passed.** P12.2 itself (a fresh sample) still
to do.

Results, 2026-12-22 17:33-17:47 (innot 2026.12.22.30, the go-ahead from the chat card each time).
`20261222_173333_776_f0d6`: `new_sample` after the stage was moved 1.844 mm in X with the joystick, the same sample:
its 7 visible indents shifted by the stage's move, the warning naming 7 earlier tests (P12.3's and the 17:05
sitting's); not run (he confirmed: the same sample, moved with the joystick). **P12.2 passed** with a new sample
(`20261222_173812_182_d746`): a brass square, no mount, 470.4 mm2 at threshold 66 (the region under the cross,
convex hull), 1 indent seen; the Vickers line at X 62.2684-62.7684, Y 62.0704, the sample's middle at X +0.57, Y
-3.39 mm from the cross; the Rockwell spot at X 64.3684, Y 63.2704. The `new_sample` warning fired on a fresh
sample: 22 of the afternoon's recorded positions fall within its larger outline, the Rockwell spot near the 15:31
HR15T's: the warning cannot tell a fresh sample from a used one, as its words say; he confirmed it new. **P12.3
passed on it** (`20261222_173959_445_96b4`, 440.2 s, one go-ahead): `method` HV0.3 from HR15T, `innot P12 fresh
before 2026-12-22 1738` written; `goto` X +0.6, Y -3.1: off X 0.0005, Y 0.0002; **259.7** (X 62.2690, Y 62.0702;
diagonals 2.14 %), **100.7** (X 62.5191; 2.26 %), **246.4** (X 62.7690; 11.37 %, flagged) HV 0.3, `series` n 3,
mean 202.267, std 88.21 (2026.12.22.29's fix: the first test counted after the method change); `method` HR15T,
`innot P12 fresh vickers 2026-12-22 1738` written; `goto` X +1.6, Y +1.2: off X -0.0004, Y -0.0001; **80.4 HR15T** at
X 64.3689, Y 63.2697, `series` n 1; `turret` 10x from HR1/16, 3.2 s.

Results, 2026-12-22 18:02-18:03 (innot 2026.12.22.33, `20261222_180219_585_c7d5`, the go-ahead from the chat card):
P12.6, its first `sample` with `label` "brass 1" and `since` "17:38": the overview back within 0.0004 mm; 4 known
(the 17:40-17:47 sitting's), 24 before `since`, `indents_other_samples` 0, `indents_this_label` 0 (no test labelled
yet); the sample 648.7 mm2 (470.4 at 17:38): **the overview was zoomed x1.17** (the stage holes, measured in the
cloud from `plan.png`), so the plan's millimetres were off; **not run.** Fixed in 2026.12.22.34: `sample` refuses a
zoomed overview. P12.6 to repeat with the zoom set back.


18:09-18:10, his answers: the overview's zoom never moved; the brass sample is a thin foil, the first sample 1 cm
thick. The autofocus timelines agree: on the 1 cm sample Autofocus settled near Z 0 (16:14-17:11), on the foil the
first one went to Z -12.200 mm (17:40). So the 18:03 magnification was the head's height (the overview camera is on
the head), and 2026.12.22.34's refusal was wrong: 2026.12.22.35 focuses first and reports the holes' scale only.

Results, 2026-12-22 18:22-18:36 (innot 2026.12.22.35, the go-ahead from the chat card each time). **P12.7 passed**
(`20261222_182259_065_2a3b`): `focus` (Autofocus, 17.8 s) on the foil, the overview, `overview_scale` 1.17 (10
holes), the foil 651.3 mm2, about 25.5 mm a side at 0.0993 mm/px; he measured it: "About 25 mm". The plan with
`label` "brass 1", `since` "17:38": 4 known (the 17:40-17:47 sitting's), 0 of other samples, 0 of this label. Its
sitting (`20261222_182509_812_3dc3`, 444.0 s): **66.4** (X 62.2693, Y 61.4701; 0.99 %), **86.7** (X 62.5191; 0.96
%), **113.8** (X 62.7691; 5.05 %, flagged) HV 0.3, `series` n 3, mean 88.967, std 23.781; **80.2 HR15T** at X
64.7691, Y 61.2697; each move within 0.0002 mm; the archives `brass 1 before 2026-12-22 1824` and `brass 1 vickers
2026-12-22 1824`; the turret back to 10x; the Vickers and Rockwell results carry `sample_label` "brass 1". Then
(`20261222_183312_684_7479`, one go-ahead) **P12.6**: `sample` "brass 1" again: `indents_this_label` 6 (4 the
sitting's, 2 not: see below), 8 known, the plan clear of them; `sample` "brass 2" with `new_sample`: 6 of other
samples set aside, the warning on the 4 unlabelled tests its spots fall on (the 17:43-17:47 sitting on this foil,
and the 15:31 HR15T of the 1 cm sample). **Found:** a test's result also quotes the newest export files' last rows;
two of those (an old export, X -12.5, Y 8.3) were taken as the sitting's tests and labelled "brass 1". Fixed in
2026.12.22.37: only each test's own `export_row` counts.
