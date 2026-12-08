---
title: "The 2024 Snowflake Customer Data Theft (UNC5537): Investigation and Trace Analysis"
authors: "Mahdi Ghozzi & Amal Karaoud"
date: "December 2026"
---

# The 2024 Snowflake Customer Data Theft (UNC5537)

**Investigation and trace analysis of a credential-based cloud data breach**

Mahdi Ghozzi & Amal Karaoud. Cybersecurity DS project, December 2026.

## Summary

Between April and June 2024 a financially motivated group tracked by Mandiant as **UNC5537** signed in to the Snowflake data-warehouse accounts of around 165 organisations. The group stole large volumes of data and then tried to extort the victims. Victims included Ticketmaster/Live Nation, Santander, AT&T, Advance Auto Parts, Neiman Marcus and LendingTree. Snowflake itself was not hacked. The attackers used ordinary usernames and passwords that infostealer malware had harvested from employees' and contractors' computers, some as early as 2020. They signed in the front door because three controls were missing: **multi-factor authentication (MFA)**, **credential rotation** and **network allow-lists**.

This report reconstructs the incident from the published investigations of Mandiant, Snowflake and CISA. It maps the attack to MITRE ATT&CK. Its focus is the course question: **how is such an attack reconstructed and detected from authentication and server logs?** To answer it we built a small simulated Snowflake environment with synthetic `LOGIN_HISTORY`, `SESSIONS` and `QUERY_HISTORY` logs. We wrote five detection rules and an automatic timeline reconstruction, and we modelled access policies to show that MFA plus a network policy reject the attacker's sign-ins. The code, tests and saved demo output are in this repository.

## 1. Incident context

**Snowflake** is a cloud data-warehouse platform. Each customer has its own *account* (instance), reached over HTTPS at `<account>.snowflakecomputing.com`. Users connect through the web UI (Snowsight) or through drivers (JDBC, ODBC, Python) used by tools such as Tableau, DBeaver or custom scripts. In 2024 Snowflake used a **shared-responsibility model**: Snowflake secures the platform, and the customer configures identities, authentication methods and network restrictions. MFA was available but **optional and off by default**. Network policies (IP allow-lists) were also optional.

The campaign became public at the end of May 2024:

* Snowflake says it became aware of possibly unauthorised access to some customer accounts on **23 May 2024**. It saw threat activity beginning mid-April from a set of IP addresses and suspicious clients.
* On **30 May–2 June 2024** Snowflake, CrowdStrike and Mandiant published a joint notice: there was no vulnerability or breach in Snowflake's platform. It was a targeted campaign against customer accounts that used **single-factor authentication**. Snowflake published indicators of compromise (IOCs) and hunting queries.
* On **3 June 2024** CISA relayed the notice and urged organisations to hunt for malicious activity and report it.
* On **10 June 2024** Mandiant published its analysis, naming the actor **UNC5537** and reporting that about **165 potentially exposed organisations** had been notified.

The data taken was very sensitive: ticketing and payment-related records (Ticketmaster), bank customer and staff data (Santander), and the **call and text metadata of nearly all AT&T wireless customers** (AT&T 8-K filing, 12 July 2024). The actors advertised data on cybercrime forums and demanded ransoms. Wired and TechCrunch reported that AT&T paid about **US$370,000** to have its copy deleted.

## 2. Timeline of the real incident

![Timeline of the real incident](figures/fig2_incident_timeline.png)

*Figure 1. From the oldest stolen credential (2020) to guilty pleas and mandatory MFA (2025 to 2026). Sequence of events, not to scale.*

| Date | Event | Source |
|---|---|---|
| Nov 2020 onwards | Infostealer infections (VIDAR, RISEPRO, REDLINE, RACOON STEALER, LUMMA, METASTEALER) harvest Snowflake credentials from personal and contractor machines. The oldest credential used dates to Nov 2020. | Mandiant |
| mid-Apr 2024 | Threat activity against customer accounts begins from a set of IPs and suspicious clients. | Snowflake |
| 14–25 Apr 2024 | AT&T data exfiltrated from its Snowflake workspace (AT&T aware 19 April). | AT&T 8-K |
| Apr 2024 | Mandiant receives threat intelligence about stolen database records and traces them to a victim's Snowflake instance. | Mandiant |
| 20–31 May 2024 | Live Nation detects unauthorised activity (20 May); data is offered for sale; 8-K filed 31 May. | Live Nation 8-K |
| 23 May 2024 | Snowflake becomes aware of possibly unauthorised access. | Snowflake |
| 30 May–2 Jun 2024 | Snowflake / CrowdStrike / Mandiant joint notice; IOCs and hunting queries published. | Snowflake |
| 3 Jun 2024 | CISA alert. | CISA |
| 10 Jun 2024 | Mandiant report: UNC5537, ~165 organisations notified, FROSTBITE tool described. | Mandiant |
| Jul 2024 | Snowflake lets administrators require MFA for all users of an account. | Snowflake |
| 12 Jul 2024 | AT&T discloses theft of call/text records of nearly all wireless customers. | AT&T 8-K |
| Oct–Nov 2024 | Connor Moucka arrested in Canada; indictment of Moucka and John Binns unsealed (Nov 2024). | US DoJ via TechCrunch |
| Dec 2024 | US soldier Cameron Wagenius arrested, later linked to the same case. Snowflake announces it will phase out single-factor password sign-ins. | TechCrunch, Snowflake |
| 2025 | Wagenius pleads guilty; Snowflake's MFA rollout proceeds (timeline revised in Oct 2025, final enforcement moved into 2026). | Snowflake docs |
| Aug 2026 | Moucka pleads guilty in the Snowflake extortion case. | KrebsOnSecurity |

## 3. How the attackers got in

The intrusion did not use a software exploit. It was **credential misuse at scale**:

1. **Credential harvesting (outside Snowflake).** Infostealer malware on Windows machines collects saved browser passwords, cookies and form data, and uploads them to the operator. The logs are then sold or shared. Mandiant found that **at least 79.7 %** of the Snowflake accounts UNC5537 used had **prior credential exposure** in such logs. Several came from **contractor** laptops also used for personal activity such as games and pirated software. One contractor's infected machine can hold credentials for many client organisations.
2. **No MFA.** The affected accounts accepted a **password alone**. A harvested username and password was therefore enough to sign in.
3. **No credential rotation.** Many credentials had stayed **valid for years** after they were stolen. Nobody had rotated them.
4. **No network policy.** The accounts had **no IP allow-list**. Sign-ins from commercial VPN exits (Mullvad and Private Internet Access, per Mandiant) and rented VPS hosts were accepted like any other.

Once signed in, UNC5537 ran its own reconnaissance utility, which Mandiant tracks as **FROSTBITE**. Its .NET and Java versions identify themselves to Snowflake with the client application name **`rapeflake`**. FROSTBITE collects the current user, role, IP address, session and organisation name and lists accessible objects. For bulk queries and exports the group also used **DBeaver Ultimate**, a legitimate database tool, from **Windows Server 2022** hosts. Snowflake listed both client strings as IOCs.

![Attack chain](figures/fig1_attack_flow.png)

*Figure 2. The attack chain with its ATT&CK techniques. The first two steps happen outside Snowflake; from the password-only sign-in onwards, every step is recorded in the victim's audit logs.*

### 3.1 The attacker's SQL, step by step

Mandiant documented the commands used to find, stage and steal data. Each statement below is a normal, legitimate Snowflake feature. What made it malicious was the combination, the account, the source and the volume.

```sql
-- 1. Discovery: what can this account see?
SHOW TABLES;
SELECT * FROM <db>.<schema>.<table> LIMIT 10;      -- sample the contents

-- 2. Staging: create a temporary internal stage (scratch storage that
--    lives only for the session and disappears afterwards).
CREATE OR REPLACE TEMPORARY STAGE <db>.PUBLIC.<stage_name>;

-- 3. Unload whole tables into the stage as compressed CSV files.
COPY INTO @<stage_name>/<table>/
  FROM (SELECT * FROM <db>.<schema>.<table>)
  FILE_FORMAT = (TYPE = CSV COMPRESSION = GZIP)
  OVERWRITE = TRUE;

-- 4. Exfiltration: download the staged files to the attacker's machine.
GET @<stage_name>/<table>/ file:///<local path>/;
```

* `SHOW TABLES` and `SELECT … LIMIT 10` show what is valuable without running a large, expensive query.
* `CREATE TEMPORARY STAGE` makes a private staging area. Because it is temporary it is dropped when the session ends, which leaves fewer artefacts behind.
* `COPY INTO @stage` (query type `UNLOAD`) runs inside Snowflake's compute. It writes millions of rows into compressed files in seconds, much faster than streaming results to a client.
* `GET` is the client command that downloads files from a stage over HTTPS. **It is the moment the data leaves the organisation.**

## 4. MITRE ATT&CK mapping

The mapping is ours, built from the behaviours Mandiant and Snowflake describe (Enterprise ATT&CK). Where no technique fits exactly we note the best fit.

| Tactic | Technique | Evidence in the incident |
|---|---|---|
| Resource Development | T1588.002 Obtain Capabilities: Tool | Use of DBeaver Ultimate; custom FROSTBITE utility |
| Resource Development | T1583.003 Acquire Infrastructure: Virtual Private Server | VPS hosts used for exfiltration (Mandiant) |
| Credential Access (upstream) | T1555.003 Credentials from Web Browsers | Infostealers harvesting saved passwords on victims' PCs |
| Credential Access | T1110.004 Brute Force: Credential Stuffing | Trying harvested username/password pairs against Snowflake accounts |
| Initial Access / Persistence | T1078.004 Valid Accounts: Cloud Accounts | Password-only sign-ins with stolen credentials |
| Command and Control | T1090 Proxy | Mullvad / PIA VPN exits hide the operators' origin |
| Discovery | T1033 System Owner/User Discovery | FROSTBITE: `CURRENT_USER()`, `CURRENT_ROLE()`, `CURRENT_IP_ADDRESS()` |
| Discovery | T1087.004 Account Discovery: Cloud Account | Listing users (`SHOW USERS`) |
| Discovery | T1069.003 Permission Groups Discovery: Cloud Groups | `SHOW GRANTS`, role enumeration |
| Discovery | T1619 Cloud Storage Object Discovery (best fit) | `SHOW DATABASES / SCHEMAS / TABLES` |
| Collection | T1213 Data from Information Repositories | `SELECT * … LIMIT 10`, then full-table reads |
| Collection | T1074.002 Data Staged: Remote Data Staging | `CREATE TEMPORARY STAGE` + `COPY INTO @stage` |
| Collection | T1560 Archive Collected Data | `COMPRESSION = GZIP` on unload |
| Exfiltration | T1567 Exfiltration Over Web Service (best fit) | `GET @stage` downloads over Snowflake's HTTPS API |
| Impact | T1657 Financial Theft | Extortion demands and sale of data on forums |

Mitigations used later in this report: **M1032** Multi-factor Authentication, **M1035** Limit Access to Resource Over Network, **M1026** Privileged Account Management, **M1027** Password Policies, **M1047** Audit.

The same mapping is published as a MITRE ATT&CK Navigator layer ([open it in the Navigator](https://mitre-attack.github.io/attack-navigator/#layerURL=https%3A%2F%2Fkash-talel.github.io%2Fsnowflake%2Fattack%2Func5537_layer.json); file `docs/attack/unc5537_layer.json`, checked against ATT&CK v20.1). Red marks the 12 techniques that appear in the victim's own Snowflake logs and that our lab detects. Grey marks the 3 that happen outside the account and leave no trace there: harvesting passwords from browsers, renting VPS infrastructure, and the extortion itself.

## 5. Forensic and detection analysis

### 5.1 Which logs tell the story

Snowflake keeps a detailed audit trail in the `SNOWFLAKE.ACCOUNT_USAGE` schema, retained for **365 days**, with a latency of up to about 2 hours. The `INFORMATION_SCHEMA` table functions return the last 7 days with no delay. Three views are central, and a fourth helps with scoping:

| View | One row per… | Key fields for this case |
|---|---|---|
| `LOGIN_HISTORY` | sign-in attempt | `EVENT_TIMESTAMP`, `USER_NAME`, `CLIENT_IP`, `REPORTED_CLIENT_TYPE`, `FIRST_AUTHENTICATION_FACTOR`, `SECOND_AUTHENTICATION_FACTOR`, `IS_SUCCESS`, `ERROR_CODE` |
| `SESSIONS` | session | `SESSION_ID`, `LOGIN_EVENT_ID`, `CLIENT_APPLICATION_ID`, `CLIENT_ENVIRONMENT` (JSON with `APPLICATION`, `OS`) |
| `QUERY_HISTORY` | SQL statement | `SESSION_ID`, `QUERY_TEXT`, `QUERY_TYPE` (`UNLOAD`, `GET_FILES` …), `ROWS_UNLOADED`, `EXECUTION_STATUS` |
| `ACCESS_HISTORY` (Enterprise) | query | the tables and **columns** each query read, used to scope what was exposed |

**The pivot is the join.** `QUERY_HISTORY` has no IP address and `LOGIN_HISTORY` has no SQL. An investigator walks
`LOGIN_HISTORY.EVENT_ID → SESSIONS.LOGIN_EVENT_ID → SESSIONS.SESSION_ID → QUERY_HISTORY.SESSION_ID`
to answer: *who* signed in, *from where*, *with what tool*, *with which factors*, and *what they ran*.

### 5.2 What the logs revealed in the real investigations

Snowflake's and Mandiant's hunting guidance focused on the same small set of signals, all visible in those views:

1. **Client fingerprint.** Sessions whose `CLIENT_ENVIRONMENT:APPLICATION` was `rapeflake`, or `DBeaver_DBeaverUltimate` with OS `Windows Server 2022`.
2. **Source address.** Sign-ins from the published IOC IP list, mostly VPN and VPS ranges. Many of those IPs were shared commercial VPN exits, so IP matches alone were weak evidence.
3. **Authentication factors.** `FIRST_AUTHENTICATION_FACTOR = 'PASSWORD'` with `SECOND_AUTHENTICATION_FACTOR` empty, for users that normally came from corporate ranges.
4. **Query behaviour.** `SHOW TABLES`, small `SELECT * … LIMIT` samples, then `CREATE TEMPORARY STAGE`, `COPY INTO @stage` and `GET`, often with very large `ROWS_UNLOADED`.

### 5.3 Our reconstruction (lab)

The repository contains a **simulated environment**: a fictional company, *ExampleCo*, with 6 users over 30 days (April 2024). It has 171 sign-ins, 167 sessions and 813 queries, generated deterministically by `lab/generate_logs.py`. All IP addresses come from the documentation ranges (RFC 5737/3849). The benign baseline deliberately includes **look-alikes** that a naive rule would flag: an analyst travelling with MFA, an analyst doing a small legitimate temp-stage export, a nightly ETL job that loads data with `COPY INTO`, and a month-end unload to a named external stage.

Following the documented pattern, the attacker activity appears **only as log entries**. A contractor account whose password was in an infostealer log is used password-only from a VPN exit. FROSTBITE runs reconnaissance, and the next night a DBeaver Ultimate session from a VPS stages and downloads three tables. Then the defenders respond and the attacker's return attempt is rejected.

Five rules (`detection/rules.py`) plus SQL equivalents (`detection/sql/`) analyse the logs:

| Rule | Logic | Result on the lab data |
|---|---|---|
| **SF-01** Suspicious client | `CLIENT_ENVIRONMENT:APPLICATION` in {`rapeflake`, `DBeaver_DBeaverUltimate`}; server OS noted | 2 sessions: `rapeflake` **CRITICAL**, DBeaver **HIGH**. No benign session flagged |
| **SF-02** No-MFA login from unusual IP | password-only success from an IP outside corporate ranges and never seen for that user in a 7-day baseline; escalated if failed logins came from the same IP just before | 2 sign-ins by `CONTRACTOR_JSMITH`. The first is **CRITICAL**: Sunday 03:12 UTC, preceded by 2 failures against another user (credential stuffing). The travelling analyst is *not* flagged because MFA was used |
| **SF-03** Accounts without MFA | every account that ever signed in with a password only | `BI_SVC` (a service account using a password) and `CONTRACTOR_JSMITH`: the root cause |
| **SF-04** Staging → exfiltration | per session: `CREATE TEMP STAGE` → `COPY INTO @stage` → `GET @stage`, scored by volume, `SELECT *`, missing MFA, IP and client | attacker session **CRITICAL** (score 10, 8,990,039 rows from 3 tables). The analyst's look-alike export is **MEDIUM** (verify). The ETL named-stage unload is not flagged |
| **SF-05** Rejected by network policy | `ERROR_CODE = 390422` | 2 attacker attempts on 19 April blocked after the response |

The **timeline module** (`detection/timeline.py`) starts from the high-confidence findings. It collects their pivots (attacker IPs, sessions, compromised user), pulls every related sign-in and statement, adds the defenders' response, and labels each event with a phase and ATT&CK technique. Its summary for the lab data:

```
Compromised account : CONTRACTOR_JSMITH
Attacker IPs        : 198.51.100.23, 203.0.113.61
First activity      : 2024-04-14 03:11 UTC   (credential testing)
Last malicious act  : 2024-04-15 23:12 UTC   (last GET)
Containment         : 2024-04-18 10:04 UTC   (account disabled, policies set)
Exposure window     : 4 days 6 h
Data unloaded       : 8,990,039 rows from 3 tables (CUSTOMERS, ORDERS, LOYALTY_MEMBERS)
Files retrieved     : 24 compressed CSV files via GET
```

![Sign-ins by day and hour](figures/fig3_signins.png)

*Figure 3. Every sign-in in the lab logs, by day and time of day. Normal activity forms regular bands inside business hours. The two flagged password-only logins stand out at 03:12 on a Sunday and 22:47 on a Monday. After containment on 18 April, the attacker's return attempts are rejected by the network policy.*

Finally, `lab/policy_sim.py` replays the attacker's two *recorded* sign-ins against four configurations: as breached, MFA only, network policy only, and both. Under the April 2024 configuration both succeed. With **MFA alone** they fail, because a stolen password cannot complete the second factor. With a **network policy alone** they fail with error `390422`. With **both**, they fail at the network layer before credentials are even checked. Legitimate corporate users keep working. The travelling analyst is also blocked by the network policy, an honest trade-off that organisations handle with VPN/ZTNA egress or SSO.

### 5.4 Limits of log-based detection

* **Client names are self-reported.** `APPLICATION` is whatever the client sends. An attacker who renames the tool defeats SF-01, so it is a cheap, high-precision signal but not a robust one.
* **IP reputation is noisy.** VPN exits are shared with legitimate users, and an attacker can rent infrastructure close to the victim.
* **Legitimate tools look the same.** DBeaver, `COPY INTO` and `GET` are used every day by data teams. Context (MFA, source, volume, time, account type) is what separates them, which is why SF-04 scores instead of matching.
* **Latency and retention.** `ACCOUNT_USAGE` lags by up to hours, and an exfiltration such as the one in the lab takes about 25 minutes, so these rules support hunting and alerting rather than in-line blocking. Prevention has to come from access policy.
* **What was taken?** `ROWS_UNLOADED` and `ACCESS_HISTORY` measure the exposure. Victims need this for breach-notification obligations.

## 6. Lessons learned and mitigations

1. **Enforce MFA for every human sign-in.** This alone would have stopped the campaign. An authentication policy with `MFA_ENROLLMENT = REQUIRED` applied at account level enforces it. Snowflake has since made MFA the default and is phasing out single-factor password sign-ins (announced Dec 2024, timeline revised in Oct 2025 with final enforcement in 2026).
2. **Restrict where sign-ins can come from.** Use network policies (`ALLOWED_IP_LIST`) or private connectivity. This second, independent layer also blocks a credential that has been phished with its MFA.
3. **Machine accounts must not use passwords.** Make them `TYPE = SERVICE` with key-pair or OAuth authentication, scoped to their own network ranges.
4. **Rotate and expire credentials, and remove dormant accounts.** Some stolen passwords still worked more than three years after the infection.
5. **Least privilege.** The compromised contractor role could read entire customer tables. Restrict `CREATE STAGE` and unload rights, and set `PREVENT_UNLOAD_TO_INTERNAL_STAGES` where internal unloads are not needed.
6. **Monitor the audit trail.** Run the hunts in `detection/sql/snowflake/` on a schedule, or use Snowflake Trust Center detections, and alert on SF-01…SF-04 patterns. Send `ACCOUNT_USAGE` data to the SIEM.
7. **Treat infostealers as a cloud-identity risk.** Third-party and contractor endpoints that hold access to your SaaS must be managed devices. Watch infostealer-log feeds for your domains and reset exposed credentials at once.
8. **Shared responsibility needs safe defaults.** The platform was secure, yet hundreds of customers were exposed because security features were optional. The lasting industry response was to make them mandatory.

## 7. Conclusion

The Snowflake campaign shows that a "cloud breach" can happen without any vulnerability: stolen passwords, missing MFA and open network access were enough to take billions of records. It also shows the value of good logs. Every step of the attack, from the failed sign-ins and the `rapeflake` client to the `COPY INTO` and `GET` statements, was recorded in views the customer could query. Our lab shows that a few joins and simple, explainable rules rebuild the full attack timeline, and that two configuration changes, MFA and a network policy, reject the same sign-ins outright.

## References

1. Mandiant (Google Cloud), *UNC5537 Targets Snowflake Customer Instances for Data Theft and Extortion*, 10 June 2024. <https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion>
2. Mandiant, *Snowflake Threat Hunting Guide*, June 2024. <https://services.google.com/fh/files/misc/snowflake-threat-hunting-guide.pdf>
3. Snowflake, *Detecting and Preventing Unauthorized User Access*, 30 May 2024, updated June 2024 (republished on Snowflake's Medium publication). <https://medium.com/snowflake/detecting-and-preventing-unauthorized-user-access-d67be8bd66f6>
4. CISA, *Snowflake Recommends Customers Take Steps to Prevent Unauthorized Access*, 3 June 2024. <https://www.cisa.gov/news-events/alerts/2024/06/03/snowflake-recommends-customers-take-steps-prevent-unauthorized-access>
5. Canadian Centre for Cyber Security, *Unauthorized user access to Snowflake customer accounts*, June 2024. <https://www.cyber.gc.ca/en/alerts-advisories/unauthorized-user-access-snowflake-customer-accounts>
6. HHS HC3, *Snowflake Sector Alert*, June 2024. <https://www.hhs.gov/sites/default/files/snowflake-sector-alert.pdf>
7. AT&T Inc., Form 8-K, 12 July 2024 (reported by TechTarget). <https://www.techtarget.com/cybersecurity/news/366593692/ATT-breach-affects-nearly-all-customers-call-text-records>
8. TechCrunch, *Snowflake hackers identified and charged with stealing 50 billion AT&T records*, 12 November 2024. <https://techcrunch.com/2024/11/12/snowflake-hackers-identified-and-charged-with-stealing-50-billion-att-records>
9. KrebsOnSecurity, *Canadian man pleads guilty in Snowflake extortions*, August 2026. <https://krebsonsecurity.com/2026/08/canadian-man-pleads-guilty-in-snowflake-extortions/>
10. Snowflake, *Snowflake Will Block Single-Factor Password Authentication by November 2025*, 2024. <https://www.snowflake.com/en/blog/blocking-single-factor-password-authentification/>
11. Snowflake Documentation, *Planning for the deprecation of single-factor password sign-ins*. <https://docs.snowflake.com/en/user-guide/security-mfa-rollout>
12. Snowflake Documentation, *LOGIN_HISTORY view*, *SESSIONS view*, *QUERY_HISTORY view*, *Network policies*, *Authentication policies*. <https://docs.snowflake.com/>
13. MITRE ATT&CK, Enterprise Matrix. <https://attack.mitre.org/>

*Lab data is synthetic. Names such as ExampleCo, CONTRACTOR_JSMITH and all IP addresses are fictional and use reserved documentation ranges.*
