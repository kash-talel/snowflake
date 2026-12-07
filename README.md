# Snowflake 2024 (UNC5537): investigation and trace analysis

Cybersecurity DS project by **Mahdi Ghozzi & Amal Karaoud** (December 2026).

In 2024 the threat actor **UNC5537** logged in to about 165 organisations' Snowflake accounts. It used passwords stolen by infostealer malware, and the accounts had no MFA and no network policy. The actor then ran `SHOW TABLES → CREATE TEMPORARY STAGE → COPY INTO → GET` to steal their data. This project documents the attack and shows how it is **reconstructed and detected from Snowflake's authentication and query logs**.

<p align="center">
  <img src="demo_output/demo.gif" alt="Terminal recording of python run_demo.py: detection findings, SQL hunts, the reconstructed attack timeline and the policy matrix where MFA and a network policy reject the attacker's sign-ins" width="100%">
  <br><sub>A real run of <code>python run_demo.py</code> (31 s). Re-record it with <code>python tools/record_demo.py</code>.</sub>
</p>

| Deliverable | Where |
|---|---|
| Report (Markdown + PDF) | [`report/report.md`](report/report.md), [`report/report.pdf`](report/report.pdf) |
| 10-minute presentation (11 slides + speaker notes) | [`presentation/snowflake_unc5537.pptx`](presentation/snowflake_unc5537.pptx), notes also in [`presentation/speaker_notes.md`](presentation/speaker_notes.md) |
| Detection / forensics demo | [`lab/`](lab), [`detection/`](detection), [`run_demo.py`](run_demo.py) |
| Saved demo output (fallback for class) | [`demo_output/demo_run.txt`](demo_output/demo_run.txt), recording [`demo_output/demo.gif`](demo_output/demo.gif) |

## Run the whole demo (one command)

Requires Python 3.10+. The demo uses only the standard library.

```bash
python run_demo.py            # runs all 5 steps, saves demo_output/demo_run.txt
python run_demo.py --pause    # waits for Enter between steps (for presenting live)
```

What it does:

1. **Builds the simulated environment.** `lab/generate_logs.py` writes deterministic, synthetic `LOGIN_HISTORY`, `SESSIONS` and `QUERY_HISTORY` logs for a fictional account (ExampleCo, April 2024): 171 sign-ins, 813 queries, 6 users.
2. **Runs five detection rules** (`detection/rules.py`):
   * **SF-01** flags the suspicious client string: FROSTBITE `rapeflake`, and `DBeaver_DBeaverUltimate` on Windows Server 2022
   * **SF-02** flags password-only (no MFA) logins from an IP never seen for that user, escalated after failed logins
   * **SF-03** lists accounts that sign in without MFA (the root cause)
   * **SF-04** detects the staging-and-exfiltration chain `CREATE TEMP STAGE → COPY INTO @stage → GET`, scored by context
   * **SF-05** reports sign-ins rejected by a network policy (error 390422)
3. **Runs the same hunts as SQL** (`detection/sql/sqlite/`, on an in-memory SQLite copy of the logs).
4. **Reconstructs and prints the attack timeline** (`detection/timeline.py`): each event with its phase and ATT&CK technique, plus a summary (exposure window, rows unloaded, files retrieved).
5. **Replays the attacker's recorded sign-ins against four policies** (`lab/policy_sim.py`): as breached, MFA only, network policy only, and MFA + network policy. With the controls on, the same logins are **rejected**.

Other entry points:

```bash
python -m detection --section timeline            # just one part: findings | sql | timeline
python -m detection --json findings.json          # machine-readable output
python lab/generate_logs.py                       # regenerate lab/data/*.jsonl
```

For a **real** Snowflake account, the equivalent hunting queries and the mitigation DDL are in [`detection/sql/snowflake/`](detection/sql/snowflake) (they read `SNOWFLAKE.ACCOUNT_USAGE`).

## Tests

```bash
pip install pytest
python -m pytest           # 39 tests
```

The tests check that each rule fires on the attacker's rows and stays quiet on the look-alike benign activity: a travelling analyst with MFA, a small legitimate temp-stage export, a scheduled unload. They also check that the timeline phases come out in the right order, that the SQL hunts agree with the Python rules, and that the policies reject the attacker while keeping legitimate users working. Finally, they check that the committed logs and `demo_output/demo_run.txt` match a fresh run, and that no code in the repo can open a network connection.

## Rebuilding the documents

```bash
pip install reportlab && python report/build_pdf.py          # report/report.pdf from report.md
cd presentation && npm install && node build_deck.js          # snowflake_unc5537.pptx
pip install pillow && python tools/record_demo.py             # demo_output/demo.gif (terminal recording)
```

## Scope and safety

This is a **descriptive and defensive** project. The attacker's actions exist only as **synthetic log entries** and as documented SQL in the report and slides. Every runnable script **reads local JSON and reports**: nothing connects to Snowflake or to any other system, and a test enforces it. All names are fictional (ExampleCo, CONTRACTOR_JSMITH…). All IP addresses come from the documentation ranges reserved by RFC 5737 / RFC 3849 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `2001:db8::/32`).

## Repository layout

```
report/          report.md, report.pdf, build_pdf.py
presentation/    snowflake_unc5537.pptx, speaker_notes.md, build_deck.js (+ apply_theme.js)
lab/             generate_logs.py, data/*.jsonl, policy_sim.py, policies/*.json
detection/       logs.py (load + join), rules.py (SF-01..05), timeline.py, hunt_sql.py, cli.py
                 sql/sqlite/ (demo hunts), sql/snowflake/ (production hunts + mitigations)
tools/           record_demo.py (renders the terminal recording)
tests/           pytest suite
demo_output/     demo_run.txt (captured terminal output), demo.gif (recording)
run_demo.py      one-command demo
```

## Main sources

* Mandiant, *UNC5537 Targets Snowflake Customer Instances for Data Theft and Extortion*, 10 June 2024
* Snowflake, *Detecting and Preventing Unauthorized User Access* (IOCs and hunting queries), May–June 2024
* CISA, *Snowflake Recommends Customers Take Steps to Prevent Unauthorized Access*, 3 June 2024

The full reference list is in the report.
