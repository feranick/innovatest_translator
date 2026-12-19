# Installing innot on the instrument PC

innot lets LLM apps run the Innovatest (Innovatest Nemesis 5100GS2): each request checked against the limits a person set,
anything that changes the instrument done only after a person's go-ahead, and what the instrument did read back. This
guide installs it on the PC that runs Impressions. People who will use the instrument from their own computers read
labt's [USER_GUIDE.md](https://github.com/feranick/lab_translator/blob/main/USER_GUIDE.md) instead.

Tested on the Innovatest NEMESIS 5100G2 with Impressions 4 (`4.9.2.2` in `D:\Impressions`). For a tester whose `C:`
drive resets at every boot, see the portable `D:\innot` section below; `planning.md` keeps the dates and findings.

## 1. What is needed

- 64-bit Windows 10 or 11, with Impressions installed: on the NEMESIS 5100G2 this is the tester's own PC, with
  Impressions 4 in `D:\Impressions`. The setup looks for `hardnessTester.exe` there (then `C:\Impressions` and
  Program Files) and warns if it is not found; if it is elsewhere, set the machine variable `INNOT_IMPRESSIONS` to
  its folder first.
- An account with Administrator rights for the installation (the setup asks Windows for them).
- For the Claude app on another computer: Windows' OpenSSH Server (Settings > System > Optional features), and the
  other computer's SSH key in the account's `authorized_keys` (an administrator account:
  `C:\ProgramData\ssh\administrators_authorized_keys`). Step by step: the
  [administrator's guide](https://github.com/feranick/lab_translator/blob/main/lab_translator/guides/ADMIN_GUIDE.md), section 5 (installed beside this guide as ADMIN_GUIDE.html).

Nothing else: the setup carries its own Python and every package.

## 2. Install, or update

1. Download `innot-setup-<version>.exe` from the newest release on https://github.com/feranick/innovatest_translator/releases (its `.sha256` beside it).
2. Run it. Windows SmartScreen may say "Windows protected your PC" (the setup is not code-signed): More info > Run
   anyway.
3. The choices:

| Choice | What it does | Default |
|---|---|---|
| innot (required) | `C:\Program Files\innot`: the commands, the MCP server, a private Python with every package, the guides and examples | on |
| Add innot to every account's PATH | `innot` and `innot-mcp` in any terminal, also over SSH | on |
| Start menu for every account | innot session, innot PowerShell, the guides, Connect from another computer; for administrators, the admin page, their guide and Uninstall | on |
| Session on every account's desktop | innot session on the common desktop (Public Desktop): every account that logs on sees it | on |
| Start the session at log-in | the session window (with its bridge) at every log-in of every account, minimized | off |
| Open port 8933 for users' chats | the firewall rule for the facility session (a facility PC): every network (domain, private, public), this setup's Python only | on |
| Make this a facility PC | `innot admin init`, once (section 5) | off |

An update is the same: run the newer setup. It ends innot's running processes first (a running request is asked to
stop, and puts the set-up back, before anything is ended) and keeps every account's profile and results
(`~\innot`, `~\innot_runs`) and the facility folder. `install.log` in the install folder says what the setup
checked.

## 3. First steps at the PC

1. **The session window**, in the account where Impressions runs: Start > innot > innot session, or tick
   "the session at log-in". It runs the bridge (the way to Impressions) and shows the Innovatest now, the request with
   its go-ahead question (Yes / No) and STOP; End session stops the bridge, after a running request has put the set-up
   back. Over SSH, while that account is logged on at the PC: `innot bridge start` opens it, minimized. Check it:
   `innot bridge status`, then `innot bridge ping`. Leaving the PC: lock the screen or disconnect; logging
   off ends the session and its bridge, as it ends Impressions.
2. **The profile**: a person who knows the Innovatest reviews the limits: `innot profile show`, then
   `innot profile set reviewed true`.
3. **A first look**: Start > innot > innot PowerShell, then `innot instrument`.

The simulator works anywhere, with no instrument: `set INNOT_MODE=sim` in that PowerShell, then
`innot session` (the window, on the simulator), and `innot run examples\studies.json` in that PowerShell.

## 4. The Claude app

- **On this PC:** in the Claude app's MCP settings, `{"mcpServers": {"innot": {"command": "innot-mcp"}}}`.
- **On another computer**, over SSH: `connect.txt` in the install folder (Start > innot > Connect from another
  computer) has the entry and a command that checks it. `innot connect` writes the same for another account.

Quit the Claude app completely and open it again after changing its settings, and after each update of this PC's
setup (it ends the running server; the app does not always reconnect). Replace any older "innot" entry: one that
names a `python.exe` (a pip install from before the setup) stops working once that Python is gone.

## 5. A facility PC (several people, from their own computers)

As an administrator, once: `innot admin init` (or the setup's choice) makes `C:\ProgramData\innot`: the
policy (who may use the instrument, each one's limits), usage, the session's certificate. `innot admin` opens the
admin page. A user's chat reaches the instrument through a session started at the PC (Start > innot >
innot session: the line and QR code to pair with, and the same bridge, request and STOP), on port 8933.
The line gives this PC's own name; if users' computers cannot reach the PC by that name (only by its IP, say), set
the address they can reach on the admin page, under "For users": the session's line and its certificate then carry it.
The [administrator's guide](https://github.com/feranick/lab_translator/blob/main/lab_translator/guides/ADMIN_GUIDE.md) (Start > innot > innot guide for administrators) has the rest: the admin
page, users' accounts and limits, the certificate, SSH.

## 6. Uninstall

Settings > Apps > innovatest-translator (innot), or Start > innot > Uninstall innot
(administrators). Profiles, results and the facility folder are kept; an account that ran
`innot bridge at-logon` runs `innot bridge stop` first to remove its scheduled task.

## A PC whose C: is reset at every boot (the tester)

Some instrument PCs have a write filter: every change to C: is gone after a reboot, and only another drive (D:)
keeps what is written. There:

1. Run the setup as an Administrator and choose `D:\innot` on its directory page (its Python and commands need
   nothing on C:). Leave "Make this a facility PC" unticked.
2. The first time only, run `D:\innot\bin\innot-start.cmd`. It makes the facility in `D:\innot-data`
   (`innot admin init`, one UAC prompt) and opens the admin page, to allow your account, then opens innot session.
   `innot-start.cmd address NAME-OR-IP` sets the address other computers reach this PC at.
3. After each boot, double-click **innot session** at the top of `D:` (or in `D:\innot`) (the Start menu and desktop shortcuts are gone after a
   reboot). Installed outside Program Files, innot keeps its folders in `D:\innot-data` by itself, and the session asks
   once per boot (UAC) for the firewall rule for TCP 8933. Without it the session still opens, for this PC only.
4. Updates: run the newer setup. Since 2026.12.18.9 it offers `D:\innot` by itself when it finds innot there (Windows
   has forgotten the installation after a reboot); check its directory page says `D:\innot` before going on.

## When something goes wrong

| What you see | What to do |
|---|---|
| "innot is being updated on this PC" | the setup is replacing the files: try again in a minute |
| the setup cannot end a innot process | most likely the Claude app's connection over SSH (run with administrator rights): let the setup end it as an administrator, or quit the Claude app on the other computer, then Retry |
| `innot bridge status`: never run, or stopped | open the session window in the account where Impressions runs (section 3) |
| the Claude app does not show innot's tools | run the check command in `connect.txt` from the other computer's terminal; it must print the instrument's JSON without asking for a password |
