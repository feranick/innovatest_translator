# innot: the Innovatest for LLM-based tools

innot (innovatest_translator) lets a chat run studies on the Innovatest (Innovatest Nemesis 5100GS2): it writes `{name: study}`,
innot checks it against the limits a person set, runs it one request at a time with a person's go-ahead before
anything moves, and reports what it read back. On a shared facility PC it runs on labt (lab_translator): each
account's limits, usage, sessions paired from the user's own computer, the admin page.

TEMPLATE: what the Innovatest is, what innot does with it today, and what it does not do yet.

## Install (development)

```
python installer/labt.py install
pip install -e ".[mcp,test]"
pytest -q tests                     # on the simulated instrument
```

## Use

| | |
|---|---|
| the instrument PC | `innot-setup-<version>.exe` from the releases (https://github.com/feranick/innovatest_translator/releases): `INSTALL.md` |
| a chat on the instrument PC or over SSH | `innot-mcp` (stdio); `innot connect` gives the Claude app's entry for another computer |
| the session window at the PC (the bridge to Impressions, the request, the go-ahead, STOP) | `innot session`; `innot bridge start` (from SSH), `bridge status`, `bridge ping` |
| a probe at the PC (everything readable, as JSON, to paste) | `innot probe` |
| a facility user's chat | `innot session` at the PC, then labt-client pairs (labt's USER_GUIDE) |
| the command line | `innot --help` |
| the simulator | `INNOT_MODE=sim` |

## Documents

`INSTALL.md` (installing on the instrument PC), `GUIDE.md` (how to build innot for the instrument),
`CHANGELOG.md`, `planning.md`.

Generated from labt's translator template (labt 2026.12.16.1); `copier update` brings its later changes.
