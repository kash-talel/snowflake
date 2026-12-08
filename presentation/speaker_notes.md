# Speaker notes: Snowflake 2024 (UNC5537)

Mahdi Ghozzi & Amal Karaoud. About 10 minutes, ~55 s per slide.

## 1. 

Hello. Our case is the 2024 theft of customer data from Snowflake, the cloud data warehouse, by a group Mandiant calls UNC5537. It is a good case for this course because nothing was exploited. The attackers simply logged in with stolen passwords. Everything they did was recorded in Snowflake's own audit logs. In the next ten minutes: what happened, how they got in, the exact SQL they ran, how investigators rebuilt the attack from the logs, and our own lab, where we detect the attack and show that two controls would have stopped it. The five circles on the right are the attack chain we will follow: log in, discover, stage, unload, exfiltrate.

## 2. 

Four numbers summarise the case. About 165 organisations were notified. Mandiant found that at least 79.7 percent of the accounts used had credentials that had already leaked through infostealer malware. Some of those passwords were stolen in 2020 and still worked in 2024. And Snowflake itself had zero vulnerabilities: Snowflake, CrowdStrike and Mandiant all confirmed the platform was not breached. The victims were big names: Ticketmaster, Santander, AT&T, whose call and text records for nearly all wireless customers were taken, and others. The data was put up for sale and the victims were extorted.

## 3. 

The timeline. The credentials were stolen long before the attack, some in November 2020, by infostealers on personal and contractor PCs. Activity against Snowflake customers began in mid-April 2024; AT&T's data was taken between 14 and 25 April. Snowflake became aware on 23 May. On 2 June Snowflake, CrowdStrike and Mandiant published a joint notice with indicators of compromise, and CISA relayed it the next day. On 10 June Mandiant named the actor UNC5537. AT&T disclosed in July. In November 2024 two suspects, Connor Moucka and John Binns, were indicted; guilty pleas followed in 2025 and 2026. Snowflake's lasting response was to make MFA mandatory.

## 4. 

How did they get in? It started outside Snowflake. Infostealer malware, families like Vidar, Lumma, Redline, copied saved passwords from infected Windows PCs. Mandiant noted many were contractor laptops also used for games and pirated software, and one contractor PC can hold logins for many clients. Those logs are sold; the attacker filters for Snowflake logins and simply signs in. Three controls were missing. No MFA, so a password was enough. No rotation, so passwords stolen years ago still worked. And no network policy, so logins from VPN exits and rented servers were accepted.

## 5. 

Here is the whole chain with MITRE ATT&CK techniques. First, credential stuffing: try the stolen pairs, some fail. Then a valid cloud account, T1078.004, logging in with a tool that literally calls itself rapeflake. Mandiant tracks it as FROSTBITE. FROSTBITE does discovery: current user, role, IP, grants and databases. Then collection: SHOW TABLES and small samples. Then the two red steps, the core of the theft: staging the data in a temporary stage, compressed, and exfiltrating it with GET. Finally extortion, T1657. The full mapping table is in our report.

## 6. 

This is the heart of the theft, four kinds of statements documented by Mandiant. One: SHOW TABLES and SELECT star LIMIT 10. The attacker looks at the catalogue and samples a few rows, cheap and quiet. Two: CREATE TEMPORARY STAGE. A stage is Snowflake's file storage area; a temporary one lives only for the session, so it leaves fewer traces. Three: COPY INTO the stage. This unload runs on Snowflake's own compute and writes whole tables as compressed CSV files, millions of rows in seconds. Four: GET. The client downloads the files over HTTPS. That is the moment the data leaves the company. Notice that every statement is legitimate; data engineers use them daily. What gives the attacker away is the combination, the account, where it comes from, and the volume.

## 7. 

Now the investigation side. Snowflake keeps an audit trail in the ACCOUNT_USAGE schema, for a year. Three views tell the story. LOGIN_HISTORY: who signed in, from which IP, with which authentication factors. SESSIONS: which client application and operating system. QUERY_HISTORY: every statement. The key point: the query log has no IP address and the login log has no SQL. You have to join them, login event to session, session to queries. Investigators looked for four signals: the client fingerprint, password-only logins, new IP addresses, and the staging-and-download pattern.

## 8. 

To practise the investigation we built a small simulated Snowflake account: 171 sign-ins, 813 queries, six users over thirty days. The attacker is only present as log entries, using reserved documentation IP addresses. We also added traps: an analyst travelling with MFA, and an analyst doing a small legitimate export through a temporary stage. Five rules analyse the logs. SF-01 catches the rapeflake and DBeaver sessions. SF-02 catches the password-only login from a new IP at three in the morning on a Sunday, right after failed attempts. SF-03 lists accounts without MFA, the root cause. SF-04 scores the staging chain: almost nine million rows is critical, while the analyst's small export is only medium. [If time allows: switch to the terminal and run python run_demo.py; the saved output is in demo_output/demo_run.txt.]

## 9. 

From those findings, our timeline module pivots on the attacker's IP addresses and sessions and rebuilds the story automatically. Sunday at 3:11 in the morning, two failed logins, then a password-only login with rapeflake and a minute of reconnaissance. The next night, a DBeaver session from a rented server: samples, temporary stage, three COPY INTO, and three GET commands, twenty-four files. Thursday the defenders disable the account and enforce MFA and a network policy, and on Friday the attacker's return is rejected with error 390422. Exposure window: four days and six hours; almost nine million rows. This is exactly the reasoning an analyst does by hand, just automated.

## 10. 

Last technical slide: would simple controls have stopped this? Our policy model takes the sign-ins exactly as recorded in the log and replays them against four configurations. As breached, the attacker's two logins are allowed. With MFA only, they are rejected: a stolen password cannot answer the second factor. With a network policy only, they are rejected with error 390422 because the IP is not on the allow-list. With both, defence in depth. And the legitimate users keep working: office analyst with Duo, the DBA through SSO, the ETL job with a key pair. To be honest about the trade-off, the travelling analyst is also blocked by the network policy, which is why companies route travellers through VPN or SSO.

## 11. 

To conclude, five lessons. First, MFA for every human sign-in; on its own it would have stopped this campaign, and Snowflake has since made it mandatory. Second, restrict where sign-ins can come from, as an independent layer. Third, no passwords for machine accounts. Fourth, infostealers are a cloud identity problem: rotate credentials and control the devices, including contractors', that hold access. And fifth, for this course: the whole attack was in the logs. With a few joins and simple rules you can rebuild it, and better, alert on it. If you want to try it yourself, scan the code: it opens our dashboard, and the MFA switch rejects the attacker's logins live. Thank you. We are happy to take questions.
