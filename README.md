# Snowflake 2024 (UNC5537): investigation and trace analysis

[![tests](https://github.com/kash-talel/snowflake/actions/workflows/tests.yml/badge.svg)](https://github.com/kash-talel/snowflake/actions/workflows/tests.yml)
[![live dashboard](https://img.shields.io/badge/live-dashboard-1F6F8B)](https://kash-talel.github.io/snowflake/)
[![ATT&CK Navigator](https://img.shields.io/badge/ATT%26CK-Navigator%20layer-C8102E)](https://mitre-attack.github.io/attack-navigator/#layerURL=https%3A%2F%2Fkash-talel.github.io%2Fsnowflake%2Fattack%2Func5537_layer.json)

Cybersecurity DS project by **Mahdi Ghozzi & Amal Karaoud** (December 2026).

In 2024 the threat actor **UNC5537** logged in to about 165 organisations' Snowflake accounts. It used passwords stolen by infostealer malware, and the accounts had no MFA and no network policy. The actor then ran `SHOW TABLES → CREATE TEMPORARY STAGE → COPY INTO → GET` to steal their data. This project documents the attack and shows how it is **reconstructed and detected from Snowflake's authentication and query logs**.

### 🔎 [Open the interactive forensic dashboard](https://kash-talel.github.io/snowflake/)

Press **▶ Replay the attack** to watch it unfold event by event: failed logins, the `rapeflake` sign-in, recon, `CREATE STAGE`, `COPY INTO`, `GET`, while the stolen-rows counter climbs to 8,990,039. Then flip **Enforce MFA** or **Network policy** and replay it again: the attacker is rejected at sign-in and nothing leaves the account. Click any sign-in to follow the forensic join `LOGIN_HISTORY → SESSIONS → QUERY_HISTORY`.

Direct links: [replay as it happened](https://kash-talel.github.io/snowflake/#replay) · [replay with MFA enforced](https://kash-talel.github.io/snowflake/#mfa,replay) · [ATT&CK techniques in MITRE's Navigator](https://mitre-attack.github.io/attack-navigator/#layerURL=https%3A%2F%2Fkash-talel.github.io%2Fsnowflake%2Fattack%2Func5537_layer.json)

<p align="center">
  <a href="https://kash-talel.github.io/snowflake/"><img src="docs/img/dashboard.png" alt="Interactive dashboard: KPI tiles (4 days 6 hours exposure, 8,990,039 rows unloaded, 24 files exfiltrated), what-if switches for MFA and network policy, and a chart of every sign-in by day and hour where the attacker's two night-time logins stand out" width="100%"></a>
</p>

<p align="center">
  <img src="demo_output/demo.gif" alt="Terminal recording of python run_demo.py: detection findings, SQL hunts, the reconstructed attack timeline and the policy matrix where MFA and a network policy reject the attacker's sign-ins" width="100%">
  <br><sub>A real run of <code>python run_demo.py</code> (31 s). Re-record it with <code>python tools/record_demo.py</code>.</sub>
</p>

| Deliverable | Where |
|---|---|
| Report (Markdown + PDF) | [`report/report.md`](report/report.md), [`report/report.pdf`](report/report.pdf) |
| 10-minute presentation (11 slides + speaker notes) | [`presentation/snowflake_unc5537.pptx`](presentation/snowflake_unc5537.pptx), notes also in [`presentation/speaker_notes.md`](presentation/speaker_notes.md) |
| Detection / forensics demo | [`lab/`](lab), [`detection/`](detection), [`run_demo.py`](run_demo.py) |
| Interactive dashboard (GitHub Pages) | [https://kash-talel.github.io/snowflake/](https://kash-talel.github.io/snowflake/), source [`docs/index.html`](docs/index.html) |
| Saved demo output (fallback for class) | [`demo_output/demo_run.txt`](demo_output/demo_run.txt), recording [`demo_output/demo.gif`](demo_output/demo.gif) |

## The report at a glance

> **Read it:** [`report/report.pdf`](report/report.pdf) (9 pages, 3 figures) or [`report/report.md`](report/report.md)

**The attack chain, mapped to MITRE ATT&CK**

```mermaid
flowchart LR
    A["Infostealer on a<br/>contractor PC<br/><i>T1555.003</i>"] --> B["Credential dump<br/>sold / shared"]
    B --> C["Password-only login<br/>no MFA, no network policy<br/><i>T1078.004</i>"]
    C --> D["FROSTBITE recon<br/>'rapeflake'<br/><i>T1033 · T1087.004</i>"]
    D --> E["SHOW TABLES<br/>SELECT * LIMIT 10<br/><i>T1213</i>"]
    E --> F["CREATE TEMP STAGE<br/>COPY INTO @stage<br/><i>T1074.002 · T1560</i>"]
    F --> G["GET @stage<br/>to attacker host<br/><i>T1567</i>"]
    G --> H["Extortion<br/><i>T1657</i>"]
    classDef hot fill:#FBE9EC,stroke:#C8102E,color:#0B1F2E
    classDef base fill:#EAF2F6,stroke:#1F6F8B,color:#0B1F2E
    class A,B,C,D,E,H base
    class F,G hot
```

**What happened**

```mermaid
timeline
    title Snowflake / UNC5537
    Nov 2020   : Oldest infostealer credential later used
    Apr 2024   : Activity begins mid-April : AT&T data taken 14-25 Apr
    May 2024   : 23 May Snowflake becomes aware
    Jun 2024   : 2 Jun joint notice + IOCs : 3 Jun CISA alert : 10 Jun Mandiant names UNC5537 (~165 orgs)
    Jul 2024   : AT&T discloses (8-K)
    Nov 2024   : Moucka and Binns indicted
    2025-2026  : Guilty pleas : Snowflake makes MFA mandatory
```

**Key findings**

* **No exploit, just passwords.** At least 79.7 % of the accounts used had credentials already exposed by infostealers, some stolen in 2020. Snowflake itself had no vulnerability.
* **Three missing controls:** no MFA, no credential rotation, no network allow-list.
* **The whole attack is in the logs.** Joining `LOGIN_HISTORY → SESSIONS → QUERY_HISTORY` reveals the client fingerprint (`rapeflake`, DBeaver Ultimate), the password-only factors, the new IPs and the `TEMP STAGE → COPY INTO → GET` pattern.
* **In our lab** the rules rebuild the full timeline (4 days 6 h of exposure, 8,990,039 rows unloaded), and **MFA or a network policy alone rejects the same sign-ins**.

<p align="center">
  <a href="report/report.pdf"><img src="docs/img/report_pages.png" alt="Pages 1, 3 and 7 of the report: summary and incident context, the attack-chain figure, and the chart of every lab sign-in by day and hour" width="100%"></a>
</p>

## The presentation

> **Open it:** [`presentation/snowflake_unc5537.pptx`](presentation/snowflake_unc5537.pptx), 11 slides for 10 minutes, with speaker notes (also in [`speaker_notes.md`](presentation/speaker_notes.md))

<p align="center">
  <a href="presentation/snowflake_unc5537.pptx"><img src="docs/img/slides.png" alt="All 11 slides: title, key numbers, timeline, initial access, attack chain with ATT&CK, the attacker's SQL, the log views, lab detection results, the rebuilt timeline, the policy matrix, and lessons learned" width="100%"></a>
  <br><sub>Preview rendered by <code>tools/render_slides.py</code>; fonts may differ slightly from PowerPoint.</sub>
</p>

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
python -m pytest           # 47 tests
```

The tests check that each rule fires on the attacker's rows and stays quiet on the look-alike benign activity: a travelling analyst with MFA, a small legitimate temp-stage export, a scheduled unload. They also check that the timeline phases come out in the right order, that the SQL hunts agree with the Python rules, and that the policies reject the attacker while keeping legitimate users working. Finally, they check that the committed logs and `demo_output/demo_run.txt` match a fresh run, that the dashboard and the ATT&CK layer agree with the logs and the report, that no published file contains a local machine path, and that no code in the repo can open a network connection.

GitHub Actions runs the suite on every push (Python 3.10 and 3.13) and also regenerates the logs, the dashboard and the ATT&CK layer, failing if they differ from what is committed: [`.github/workflows/tests.yml`](.github/workflows/tests.yml).

## Rebuilding the documents

```bash
pip install reportlab && python report/build_pdf.py          # report/report.pdf from report.md
cd presentation && npm install && node build_deck.js          # snowflake_unc5537.pptx
pip install pillow && python tools/record_demo.py             # demo_output/demo.gif (terminal recording)
python tools/build_previews.py                                 # docs/img/*.png (README previews)
pip install matplotlib && python tools/build_figures.py       # report/figures/*.png (then rebuild the PDF)
python tools/build_dashboard.py                                # docs/index.html (interactive dashboard)
python tools/build_attack_layer.py                             # docs/attack/unc5537_layer.json (from the report's ATT&CK table)
pip install segno && python tools/build_qr.py                 # presentation/assets/qr_dashboard.png (closing slide)
```

## Scope and safety

This is a **descriptive and defensive** project. The attacker's actions exist only as **synthetic log entries** and as documented SQL in the report and slides. Every runnable script **reads local JSON and reports**: nothing connects to Snowflake or to any other system, and a test enforces it. All names are fictional (ExampleCo, CONTRACTOR_JSMITH…). All IP addresses come from the documentation ranges reserved by RFC 5737 / RFC 3849 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `2001:db8::/32`).

## Repository layout

```
report/          report.md, report.pdf, build_pdf.py, figures/
presentation/    snowflake_unc5537.pptx, speaker_notes.md, build_deck.js (+ apply_theme.js), assets/ (QR code)
lab/             generate_logs.py, data/*.jsonl, policy_sim.py, policies/*.json
detection/       logs.py (load + join), rules.py (SF-01..05), timeline.py, hunt_sql.py, cli.py
                 sql/sqlite/ (demo hunts), sql/snowflake/ (production hunts + mitigations)
tools/           record_demo.py, build_figures.py, build_dashboard.py (+ template), build_attack_layer.py,
                 build_qr.py, build_previews.py, render_slides.py
docs/            index.html (interactive dashboard, GitHub Pages), attack/ (ATT&CK Navigator layer), img/ (README previews)
.github/         workflows/tests.yml (CI)
tests/           pytest suite
demo_output/     demo_run.txt (captured terminal output), demo.gif (recording)
run_demo.py      one-command demo
```

## Main sources

* Mandiant, *UNC5537 Targets Snowflake Customer Instances for Data Theft and Extortion*, 10 June 2024
* Snowflake, *Detecting and Preventing Unauthorized User Access* (IOCs and hunting queries), May–June 2024
* CISA, *Snowflake Recommends Customers Take Steps to Prevent Unauthorized Access*, 3 June 2024

The full reference list is in the report.
