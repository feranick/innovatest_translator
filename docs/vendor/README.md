# The Innovatest's vendor documents

What Innovatest provides for the NEMESIS 5100G2 and Impressions 4. They stay out of the Python package and out of git
(Innovatest's documents and software; the software's folder also holds the lab's measurements and its licence file):
`.gitignore` keeps any copy put here out of commits. What innot concluded from them is in
[../../planning.md](../../planning.md), section 1.

| File | What it is | Where |
|---|---|---|
| `INNOVATEST_User Manual_IMPRESSIONS 4 [EN] V1.0.pdf` | Impressions 4's user manual (also `Manual.pdf` in the software's folder) | his copy, `~/Desktop/innovatest` |
| `INNOVATEST_User Manual_NEMESIS 5100G2 [EN] V1.0.pdf` | the tester's user manual (installation, network, safety, specifications) | his copy, `~/Desktop/innovatest` |
| `Impressions/` | a copy of the tester's `D:\Impressions` (Impressions 4.9.2.2: program, settings, logs, data) | his copy, `~/Desktop/innovatest`; never committed |

Probe results from the tester's PC (`innot probe`) go to `../discovery/`, one folder per round, with user names removed
before the commit.
