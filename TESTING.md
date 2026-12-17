# Testing innot at the tester

Each phase is written down before it is run: what to do, what to look at, what counts as passed. Results go to
`planning.md` (section 3) with the date and, for a request, its id. innot is **read only** on the tester until phase 3:
nothing below clicks, types or moves anything.

## P0. The infrastructure (NEW_TRANSLATOR.md steps 6-7)

**On the tester (planning.md 0.3): C: resets at every boot, only D: lasts.** P0.1 installs to `D:\innot`; P0.2 and P0.6 (SSH) do not apply; P0.5 opens the session with `D:\innot-start.cmd`; after a reboot, check that the profile, a request's results and the facility (if initialised) are still there, under `D:\innot-data`.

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

| P1.6 | In a new chat (the Claude app's innot entry): ask for the instrument's state; read the answer | labt's reporting note (GUIDE.md): each value reported by itself, with no cause, no link between values, no "as expected", no step in Impressions the answer does not give |

Passed when the probe runs through the bridge and each row has an answer (an empty list is an answer). What it
finds decides planning.md section 1's route.
