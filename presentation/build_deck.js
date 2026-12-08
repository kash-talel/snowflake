// Builds presentation/snowflake_unc5537.pptx  (node build_deck.js)
// 11 slides, speaker notes on every slide, ~10 minutes.
const path = require("path");
const pptxgen = require("pptxgenjs");

// Writes the theme colours into the .pptx (pptxgenjs only writes Office's stock palette).
const { applyTheme } = require("./apply_theme.js");

const OUT = path.join(__dirname, "snowflake_unc5537.pptx");

const THEME = {
  name: "Glacier Alert",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0B1F2E", lt1: "FFFFFF", dk2: "1B3A4B", lt2: "EAF2F6",
    accent1: "1F6F8B", accent2: "C8102E", accent3: "D98A1E", accent4: "2E7D4F",
    accent5: "5E7180", accent6: "9CC5D6", hlink: "1F6F8B", folHlink: "5E7180",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "Stolen keys, open door: the 2024 Snowflake data theft (UNC5537)";
pres.author = "Mahdi Ghozzi & Amal Karaoud";
pres.subject = "Investigation and trace analysis";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const S = pres.shapes;

const W = 13.333, M = 0.6, CW = W - 2 * M;
const MONO = "Courier New";
const FOOT = "Snowflake 2024 (UNC5537)  |  Ghozzi & Karaoud";

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M + 0.2, y: 1.7, w: 8.6, h: 2.2,
        fontSize: 44, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M + 0.2, y: 4.05, w: 8.6, h: 0.9,
        fontSize: 20, color: C.accent6, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.38, w: CW, h: 0.85,
        fontSize: 34, bold: true, color: C.text1, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: 7.02, w: 6, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.02, w: 0.6, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: HEX.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.38, w: CW, h: 0.85,
        fontSize: 34, bold: true, color: C.background1, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.02, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

// ---------------------------------------------------------------- helpers
const shadow = () => ({ type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 });

function card(slide, name, x, y, w, h, fill = C.background2, opts = {}) {
  slide.addShape(S.ROUNDED_RECTANGLE, { objectName: name, x, y, w, h, rectRadius: 0.1,
    fill: { color: fill }, line: { color: fill, width: 0 }, shadow: opts.shadow ? shadow() : undefined });
}
function circle(slide, name, n, x, y, d, fill, color = C.background1, size = 16) {
  slide.addShape(S.OVAL, { objectName: name, x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 } });
  slide.addText(String(n), { objectName: name + " label", x, y, w: d, h: d, fontSize: size, bold: true, color,
    align: "center", valign: "middle", margin: 0, isTextBox: true });
}
function text(slide, name, t, o) {
  slide.addText(t, Object.assign({ objectName: name, margin: 0, isTextBox: true, valign: "top",
    fontSize: 14, color: C.text1 }, o));
}
function arrow(slide, name, x, y, w, h, color = C.accent5) {
  slide.addShape(S.LINE, { objectName: name, x, y, w, h, line: { color, width: 2, endArrowType: "triangle" } });
}
function source(slide, t, color = C.accent5) {
  text(slide, "source", t, { x: M, y: 6.62, w: CW, h: 0.3, fontSize: 10, italic: true, color });
}
const content = (section) => pres.addSlide({ masterName: "CONTENT", sectionTitle: section });

// ================================================================ 1. Title
pres.addSection({ title: "Introduction" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("Stolen keys, open door: the 2024 Snowflake data theft", { placeholder: "title" });
  s.addText("UNC5537, reconstructed and detected from authentication and query logs", { placeholder: "body" });
  text(s, "authors", "Mahdi Ghozzi & Amal Karaoud\nCybersecurity DS project  |  December 2026",
    { x: M + 0.2, y: 5.6, w: 8, h: 0.8, fontSize: 16, color: C.background1 });
  // motif: the five-step chain as numbered circles
  const steps = ["Log in", "Discover", "Stage", "Unload", "Exfiltrate"];
  steps.forEach((label, i) => {
    const y = 1.55 + i * 0.95;
    const last = i === steps.length - 1;
    circle(s, `chain ${i + 1}`, i + 1, 10.15, y, 0.62, last ? C.accent2 : C.accent1, C.background1, 18);
    text(s, `chain label ${i + 1}`, label, { x: 10.95, y: y + 0.11, w: 1.8, h: 0.4, fontSize: 16,
      color: last ? C.background1 : C.accent6, bold: last });
    if (!last) s.addShape(S.LINE, { objectName: `chain link ${i + 1}`, x: 10.46, y: y + 0.64, w: 0, h: 0.29,
      line: { color: HEX.accent6, width: 1.5 } });
  });
  s.addNotes(
    "Hello. Our case is the 2024 theft of customer data from Snowflake, the cloud data warehouse, by a group Mandiant calls UNC5537. " +
    "It is a good case for this course because nothing was exploited. The attackers simply logged in with stolen passwords. " +
    "Everything they did was recorded in Snowflake's own audit logs. " +
    "In the next ten minutes: what happened, how they got in, the exact SQL they ran, how investigators rebuilt the attack from the logs, " +
    "and our own lab, where we detect the attack and show that two controls would have stopped it. " +
    "The five circles on the right are the attack chain we will follow: log in, discover, stage, unload, exfiltrate."
  );
}

// ================================================================ 2. At a glance
{
  const s = content("Introduction");
  s.addText("No exploit, just passwords", { placeholder: "title" });
  const stats = [
    ["~165", "organisations notified by Mandiant and Snowflake", C.accent1],
    ["79.7%", "of accounts used had credentials already in infostealer logs", C.accent1],
    ["2020", "oldest stolen credential still working in 2024", C.accent3],
    ["0", "vulnerabilities in the Snowflake platform", C.accent2],
  ];
  const cw = (CW - 3 * 0.3) / 4;
  stats.forEach(([big, label, col], i) => {
    const x = M + i * (cw + 0.3);
    card(s, `stat card ${i + 1}`, x, 1.6, cw, 2.6, C.background2);
    text(s, `stat ${i + 1}`, big, { x: x + 0.3, y: 1.85, w: cw - 0.6, h: 1.0, fontSize: 48, bold: true, color: col,
      fontFace: THEME.headFontFace });
    text(s, `stat label ${i + 1}`, label, { x: x + 0.3, y: 2.95, w: cw - 0.6, h: 1.0, fontSize: 15, color: C.text2 });
  });
  text(s, "victims heading", "Who was hit", { x: M, y: 4.6, w: 3, h: 0.4, fontSize: 18, bold: true, color: C.text1 });
  text(s, "victims", [
    { text: "Ticketmaster / Live Nation, Santander, AT&T ", options: { bold: true } },
    { text: "(call and text records of nearly all wireless customers), " },
    { text: "Advance Auto Parts, Neiman Marcus, LendingTree ", options: { bold: true } },
    { text: "and others. Data was offered on crime forums and victims were extorted; AT&T reportedly paid about $370,000." },
  ], { x: M, y: 5.05, w: CW, h: 1.1, fontSize: 16, color: C.text2 });
  source(s, "Sources: Mandiant, UNC5537 report (10 June 2024); AT&T Form 8-K (12 July 2024); TechCrunch (Nov 2024).");
  s.addNotes(
    "Four numbers summarise the case. About 165 organisations were notified. " +
    "Mandiant found that at least 79.7 percent of the accounts used had credentials that had already leaked through infostealer malware. " +
    "Some of those passwords were stolen in 2020 and still worked in 2024. " +
    "And Snowflake itself had zero vulnerabilities: Snowflake, CrowdStrike and Mandiant all confirmed the platform was not breached. " +
    "The victims were big names: Ticketmaster, Santander, AT&T, whose call and text records for nearly all wireless customers were taken, and others. " +
    "The data was put up for sale and the victims were extorted."
  );
}

// ================================================================ 3. Timeline
{
  const s = content("Introduction");
  s.addText("From infostealer logs to indictments", { placeholder: "title" });
  const ev = [
    ["Nov 2020", "Oldest infostealer credential later used", C.accent5],
    ["Apr 2024", "Activity begins mid-April; AT&T data taken 14 to 25 Apr", C.accent2],
    ["23 May", "Snowflake becomes aware", C.accent1],
    ["2 Jun", "Joint notice with IOCs (Snowflake, CrowdStrike, Mandiant)", C.accent1],
    ["3 Jun", "CISA alert", C.accent1],
    ["10 Jun", "Mandiant names UNC5537; ~165 orgs", C.accent1],
    ["12 Jul", "AT&T discloses in 8-K", C.accent2],
    ["Nov 2024", "Moucka and Binns indicted", C.accent3],
    ["2025 to 26", "Guilty pleas; Snowflake makes MFA mandatory", C.accent4],
  ];
  const y0 = 3.95, x0 = M + 0.35, step = (CW - 0.7) / (ev.length - 1);
  s.addShape(S.LINE, { objectName: "timeline axis", x: M, y: y0, w: CW, h: 0, line: { color: HEX.accent6, width: 3 } });
  ev.forEach(([date, label, col], i) => {
    const x = x0 + i * step;
    const up = i % 2 === 0;
    s.addShape(S.OVAL, { objectName: `marker ${i + 1}`, x: x - 0.13, y: y0 - 0.13, w: 0.26, h: 0.26,
      fill: { color: col }, line: { color: HEX.lt1, width: 2 } });
    s.addShape(S.LINE, { objectName: `stem ${i + 1}`, x, y: up ? y0 - 0.7 : y0 + 0.15, w: 0, h: 0.55,
      line: { color: HEX.accent6, width: 1 } });
    const bw = 1.95, bx = Math.min(Math.max(x - bw / 2, M), W - M - bw);
    const by = up ? 1.6 : 4.75;
    text(s, `date ${i + 1}`, date, { x: bx, y: up ? by + 0.75 : by, w: bw, h: 0.4, fontSize: 16, bold: true,
      color: col, align: "center" });
    text(s, `event ${i + 1}`, label, { x: bx, y: up ? by - 0.2 : by + 0.4, w: bw, h: 0.95, fontSize: 13,
      color: C.text2, align: "center", valign: up ? "bottom" : "top" });
  });
  source(s, "Sources: Mandiant (10 Jun 2024), Snowflake notice (May to Jun 2024), CISA (3 Jun 2024), AT&T 8-K, TechCrunch, KrebsOnSecurity (Aug 2026).");
  s.addNotes(
    "The timeline. The credentials were stolen long before the attack, some in November 2020, by infostealers on personal and contractor PCs. " +
    "Activity against Snowflake customers began in mid-April 2024; AT&T's data was taken between 14 and 25 April. " +
    "Snowflake became aware on 23 May. On 2 June Snowflake, CrowdStrike and Mandiant published a joint notice with indicators of compromise, and CISA relayed it the next day. " +
    "On 10 June Mandiant named the actor UNC5537. AT&T disclosed in July. " +
    "In November 2024 two suspects, Connor Moucka and John Binns, were indicted; guilty pleas followed in 2025 and 2026. " +
    "Snowflake's lasting response was to make MFA mandatory."
  );
}

// ================================================================ 4. How they got in
pres.addSection({ title: "The attack" });
{
  const s = content("The attack");
  s.addText("How they got in: three missing controls", { placeholder: "title" });
  const flow = [
    ["Infected PC", "Infostealer (VIDAR, LUMMA, REDLINE, RISEPRO...) copies saved passwords, often from contractors' personal machines"],
    ["Credential dump", "Logs are sold and shared; the attacker filters for snowflakecomputing.com logins"],
    ["Password-only sign-in", "The stolen username and password are accepted from a VPN or VPS address"],
  ];
  const fw = 3.55, gap = (CW - 3 * fw) / 2;
  flow.forEach(([h, d], i) => {
    const x = M + i * (fw + gap);
    card(s, `flow card ${i + 1}`, x, 1.55, fw, 2.0, i === 2 ? HEX.dk1 : C.background2);
    circle(s, `flow num ${i + 1}`, i + 1, x + 0.25, 1.75, 0.5, i === 2 ? C.accent2 : C.accent1);
    text(s, `flow head ${i + 1}`, h, { x: x + 0.9, y: 1.8, w: fw - 1.1, h: 0.45, fontSize: 18, bold: true,
      color: i === 2 ? C.background1 : C.text1 });
    text(s, `flow body ${i + 1}`, d, { x: x + 0.25, y: 2.4, w: fw - 0.5, h: 1.05, fontSize: 14,
      color: i === 2 ? C.accent6 : C.text2 });
    if (i < 2) arrow(s, `flow arrow ${i + 1}`, x + fw + 0.08, 2.55, gap - 0.16, 0);
  });
  text(s, "missing heading", "Why a password was enough", { x: M, y: 3.95, w: 6, h: 0.45, fontSize: 20, bold: true });
  const gaps = [
    ["No MFA", "MFA was optional and off by default. A password alone opened the account."],
    ["No rotation", "Credentials stolen years earlier had never been changed or expired."],
    ["No network policy", "No IP allow-list, so sign-ins from Mullvad, PIA and rented VPS hosts were accepted."],
  ];
  gaps.forEach(([h, d], i) => {
    const x = M + i * (fw + gap);
    card(s, `gap card ${i + 1}`, x, 4.5, fw, 1.85, "FBE9EC");
    text(s, `gap head ${i + 1}`, h, { x: x + 0.25, y: 4.68, w: fw - 0.5, h: 0.45, fontSize: 19, bold: true, color: C.accent2 });
    text(s, `gap body ${i + 1}`, d, { x: x + 0.25, y: 5.18, w: fw - 0.5, h: 1.05, fontSize: 14, color: C.text2 });
  });
  source(s, "Source: Mandiant, UNC5537 report (10 June 2024).");
  s.addNotes(
    "How did they get in? It started outside Snowflake. Infostealer malware, families like Vidar, Lumma, Redline, copied saved passwords from infected Windows PCs. " +
    "Mandiant noted many were contractor laptops also used for games and pirated software, and one contractor PC can hold logins for many clients. " +
    "Those logs are sold; the attacker filters for Snowflake logins and simply signs in. " +
    "Three controls were missing. No MFA, so a password was enough. No rotation, so passwords stolen years ago still worked. " +
    "And no network policy, so logins from VPN exits and rented servers were accepted."
  );
}

// ================================================================ 5. Attack chain + ATT&CK
{
  const s = content("The attack");
  s.addText("The attack chain, mapped to MITRE ATT&CK", { placeholder: "title" });
  const chain = [
    ["Credential stuffing", "Try stolen pairs; some fail", "T1110.004"],
    ["Valid account", "Password-only login, client 'rapeflake'", "T1078.004"],
    ["Discovery", "FROSTBITE: user, role, IP, grants, databases", "T1033  T1087.004  T1069.003"],
    ["Collection", "SHOW TABLES; SELECT * ... LIMIT 10", "T1213"],
    ["Staging", "Temp stage + COPY INTO, gzip CSV", "T1074.002  T1560"],
    ["Exfiltration", "GET @stage over HTTPS", "T1567"],
    ["Extortion", "Sell data, demand ransom", "T1657"],
  ];
  const n = chain.length, g = 0.14, cw = (CW - (n - 1) * g) / n;
  chain.forEach(([h, d, t], i) => {
    const x = M + i * (cw + g);
    const hot = i >= 4 && i <= 5;
    card(s, `step card ${i + 1}`, x, 1.75, cw, 3.55, hot ? "FBE9EC" : C.background2);
    circle(s, `step num ${i + 1}`, i + 1, x + (cw - 0.55) / 2, 1.95, 0.55, hot ? C.accent2 : C.accent1);
    text(s, `step head ${i + 1}`, h, { x: x + 0.12, y: 2.65, w: cw - 0.24, h: 0.7, fontSize: 15, bold: true, align: "center" });
    text(s, `step body ${i + 1}`, d, { x: x + 0.12, y: 3.35, w: cw - 0.24, h: 1.15, fontSize: 13, color: C.text2, align: "center" });
    text(s, `step ttp ${i + 1}`, t, { x: x + 0.1, y: 4.55, w: cw - 0.2, h: 0.6, fontSize: 11, bold: true,
      color: hot ? C.accent2 : C.accent1, align: "center", fontFace: MONO });
  });
  text(s, "tools", [
    { text: "Tooling: ", options: { bold: true } },
    { text: "FROSTBITE (.NET and Java recon utility that names itself \"rapeflake\") and DBeaver Ultimate, run from Windows Server 2022 hosts behind Mullvad / PIA VPN (T1588.002, T1090)." },
  ], { x: M, y: 5.6, w: CW, h: 0.8, fontSize: 15, color: C.text2 });
  source(s, "Mapping by the authors from Mandiant and Snowflake descriptions; full table in report section 4.");
  s.addNotes(
    "Here is the whole chain with MITRE ATT&CK techniques. " +
    "First, credential stuffing: try the stolen pairs, some fail. Then a valid cloud account, T1078.004, logging in with a tool that literally calls itself rapeflake. Mandiant tracks it as FROSTBITE. " +
    "FROSTBITE does discovery: current user, role, IP, grants and databases. " +
    "Then collection: SHOW TABLES and small samples. Then the two red steps, the core of the theft: staging the data in a temporary stage, compressed, and exfiltrating it with GET. " +
    "Finally extortion, T1657. The full mapping table is in our report."
  );
}

// ================================================================ 6. The SQL
{
  const s = content("The attack");
  s.addText("The attacker's SQL, statement by statement", { placeholder: "title" });
  const code = [
    ["-- 1  discovery", "comment"], ["SHOW TABLES;", ""], ["SELECT * FROM CUSTOMERS LIMIT 10;", ""], ["", ""],
    ["-- 2  staging", "comment"], ["CREATE OR REPLACE TEMPORARY STAGE", ""], ["  SALES_DB.PUBLIC.TMP_STG_7F3A;", ""], ["", ""],
    ["-- 3  unload", "comment"], ["COPY INTO @TMP_STG_7F3A/customers/", ""], ["  FROM (SELECT * FROM CUSTOMERS)", ""],
    ["  FILE_FORMAT = (TYPE = CSV", ""], ["                 COMPRESSION = GZIP);", ""], ["", ""],
    ["-- 4  exfiltration", "comment"], ["GET @TMP_STG_7F3A/customers/", ""], ["    file:///C:/out/;", ""],
  ];
  card(s, "code panel", M, 1.5, 5.75, 5.0, HEX.dk1);
  s.addText(code.map(([t, k], i) => ({ text: t || " ", options: {
      color: k === "comment" ? HEX.accent6 : (t.startsWith("GET") || t.startsWith("    file") ? "FF8A8A" : HEX.lt1),
      bold: k !== "comment" && !t.startsWith(" "), breakLine: i < code.length - 1 } })),
    { objectName: "attacker sql", x: M + 0.3, y: 1.68, w: 5.2, h: 4.65, fontFace: MONO, fontSize: 13,
      margin: 0, valign: "top", isTextBox: true, lineSpacingMultiple: 0.98 });
  const ex = [
    ["Find what is worth stealing", "SHOW TABLES lists the catalogue; LIMIT 10 samples rows without a big, noticeable query."],
    ["Make private scratch storage", "A TEMPORARY stage belongs to the session and disappears when it ends: fewer artefacts."],
    ["Unload whole tables, fast", "COPY INTO @stage uses Snowflake's own compute to write millions of rows as gzip CSV in seconds."],
    ["Download: the data leaves", "GET pulls the staged files to the attacker's machine over HTTPS. This is the exfiltration."],
  ];
  ex.forEach(([h, d], i) => {
    const y = 1.5 + i * 1.27, x = M + 6.15;
    circle(s, `sql num ${i + 1}`, i + 1, x, y + 0.05, 0.5, i === 3 ? C.accent2 : C.accent1);
    text(s, `sql head ${i + 1}`, h, { x: x + 0.7, y, w: CW - 6.85, h: 0.4, fontSize: 18, bold: true,
      color: i === 3 ? C.accent2 : C.text1 });
    text(s, `sql body ${i + 1}`, d, { x: x + 0.7, y: y + 0.42, w: CW - 6.85, h: 0.8, fontSize: 14, color: C.text2 });
  });
  source(s, "Statements as documented by Mandiant (10 June 2024); object names from our lab. Each one is a normal feature: the combination is the signal.");
  s.addNotes(
    "This is the heart of the theft, four kinds of statements documented by Mandiant. " +
    "One: SHOW TABLES and SELECT star LIMIT 10. The attacker looks at the catalogue and samples a few rows, cheap and quiet. " +
    "Two: CREATE TEMPORARY STAGE. A stage is Snowflake's file storage area; a temporary one lives only for the session, so it leaves fewer traces. " +
    "Three: COPY INTO the stage. This unload runs on Snowflake's own compute and writes whole tables as compressed CSV files, millions of rows in seconds. " +
    "Four: GET. The client downloads the files over HTTPS. That is the moment the data leaves the company. " +
    "Notice that every statement is legitimate; data engineers use them daily. What gives the attacker away is the combination, the account, where it comes from, and the volume."
  );
}

// ================================================================ 7. Where the traces are
pres.addSection({ title: "Detection" });
{
  const s = content("Detection");
  s.addText("Where the traces are: three views, one join", { placeholder: "title" });
  const views = [
    ["LOGIN_HISTORY", "Who signed in, from which IP, with which factors; success or error code"],
    ["SESSIONS", "Client application and OS: 'rapeflake', 'DBeaver_DBeaverUltimate', Windows Server 2022"],
    ["QUERY_HISTORY", "Every SQL statement: text, type (UNLOAD, GET_FILES), rows unloaded"],
  ];
  const keys = ["EVENT_ID =\nLOGIN_EVENT_ID", "SESSION_ID"];
  const vw = 3.05, vg = (CW - 3 * vw) / 2;
  views.forEach(([h, d], i) => {
    const x = M + i * (vw + vg);
    card(s, `view card ${i + 1}`, x, 1.55, vw, 2.15, i === 1 ? HEX.dk1 : C.background2);
    text(s, `view name ${i + 1}`, h, { x: x + 0.25, y: 1.75, w: vw - 0.5, h: 0.45, fontSize: 18, bold: true,
      fontFace: MONO, color: i === 1 ? C.background1 : C.accent1 });
    text(s, `view body ${i + 1}`, d, { x: x + 0.25, y: 2.3, w: vw - 0.5, h: 1.3, fontSize: 14,
      color: i === 1 ? C.accent6 : C.text2 });
    if (i < 2) {
      arrow(s, `join arrow ${i + 1}`, x + vw + 0.1, 2.62, vg - 0.2, 0, C.accent1);
      text(s, `join key ${i + 1}`, keys[i], { x: x + vw + 0.05, y: 1.95, w: vg - 0.1, h: 0.6, fontSize: 11,
        fontFace: MONO, color: C.accent1, align: "center", valign: "bottom" });
    }
  });
  text(s, "signals heading", "What the investigators searched for", { x: M, y: 4.05, w: 8, h: 0.45, fontSize: 20, bold: true });
  const sig = [
    ["Client fingerprint", "APPLICATION = 'rapeflake' or DBeaver Ultimate on a server OS"],
    ["Factors", "PASSWORD with no second factor, for users who normally use the office"],
    ["Source IP", "VPN and VPS ranges never seen for that user"],
    ["Query pattern", "SHOW, LIMIT samples, then TEMP STAGE, COPY INTO and GET"],
  ];
  const sw = (CW - 3 * 0.25) / 4;
  sig.forEach(([h, d], i) => {
    const x = M + i * (sw + 0.25);
    circle(s, `signal num ${i + 1}`, i + 1, x, 4.62, 0.42, C.accent1, C.background1, 14);
    text(s, `signal head ${i + 1}`, h, { x: x + 0.55, y: 4.64, w: sw - 0.55, h: 0.4, fontSize: 16, bold: true });
    text(s, `signal body ${i + 1}`, d, { x: x, y: 5.15, w: sw - 0.1, h: 1.05, fontSize: 14, color: C.text2 });
  });
  source(s, "SNOWFLAKE.ACCOUNT_USAGE keeps 365 days of history with up to ~2 h latency. Hunting guidance: Snowflake (Jun 2024), Mandiant threat hunting guide.");
  s.addNotes(
    "Now the investigation side. Snowflake keeps an audit trail in the ACCOUNT_USAGE schema, for a year. Three views tell the story. " +
    "LOGIN_HISTORY: who signed in, from which IP, with which authentication factors. SESSIONS: which client application and operating system. QUERY_HISTORY: every statement. " +
    "The key point: the query log has no IP address and the login log has no SQL. You have to join them, login event to session, session to queries. " +
    "Investigators looked for four signals: the client fingerprint, password-only logins, new IP addresses, and the staging-and-download pattern."
  );
}

// ================================================================ 8. Lab detections
{
  const s = content("Detection");
  s.addText("Our lab: five rules over synthetic logs", { placeholder: "title" });
  const facts = [["171", "sign-ins"], ["167", "sessions"], ["813", "queries"], ["30", "days, 6 users"]];
  facts.forEach(([n, l], i) => {
    const y = 1.55 + i * 1.12;
    card(s, `lab fact ${i + 1}`, M, y, 2.55, 0.95, C.background2);
    text(s, `lab fact n ${i + 1}`, n, { x: M + 0.2, y: y + 0.12, w: 1.1, h: 0.7, fontSize: 30, bold: true,
      color: C.accent1, fontFace: THEME.headFontFace, valign: "middle" });
    text(s, `lab fact l ${i + 1}`, l, { x: M + 1.3, y: y + 0.12, w: 1.2, h: 0.7, fontSize: 14, color: C.text2, valign: "middle" });
  });
  text(s, "lab note", "Fictional ExampleCo, April 2024. Documentation-range IPs. The attacker exists only as log entries.",
    { x: M, y: 6.0, w: 2.6, h: 0.6, fontSize: 11, italic: true, color: C.accent5 });

  const sev = (t, c) => ({ text: t, options: { bold: true, color: c } });
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 } } });
  const rows = [
    [hdr("Rule"), hdr("Looks for"), hdr("Result on the lab logs")],
    ["SF-01", "Client 'rapeflake' / DBeaver Ultimate", { text: [sev("CRITICAL ", HEX.accent2), { text: "rapeflake session, " }, sev("HIGH ", "8E2B8E"), { text: "DBeaver session" }] }],
    ["SF-02", "Password-only login from an IP new for that user", { text: [sev("CRITICAL ", HEX.accent2), { text: "Sunday 03:12, after 2 failed logins. Travelling analyst with MFA: not flagged" }] }],
    ["SF-03", "Accounts that sign in without MFA", { text: [sev("LOW ", HEX.accent1), { text: "BI_SVC, CONTRACTOR_JSMITH: the root cause" }] }],
    ["SF-04", "TEMP STAGE, then COPY INTO @stage, then GET", { text: [sev("CRITICAL ", HEX.accent2), { text: "8,990,039 rows, 3 tables. Analyst's small export: " }, sev("MEDIUM", HEX.accent3)] }],
    ["SF-05", "Error 390422 (blocked by network policy)", { text: [sev("INFO ", HEX.accent5), { text: "2 return attempts rejected on 19 April" }] }],
  ].map((r, i) => i === 0 ? r : r.map((c, j) => (typeof c === "string"
    ? { text: c, options: { bold: j === 0, fontFace: j === 0 ? MONO : undefined, color: j === 0 ? HEX.accent1 : HEX.dk2 } }
    : c)));
  s.addTable(rows, { objectName: "rules table", x: M + 2.95, y: 1.55, w: CW - 2.95, colW: [0.95, 3.45, CW - 2.95 - 0.95 - 3.45],
    fontSize: 14, color: HEX.dk2, valign: "middle", rowH: [0.45, 0.82, 0.92, 0.72, 0.92, 0.72],
    border: { type: "solid", pt: 0.75, color: "D5E1E8" }, fill: { color: HEX.lt1 }, margin: [0.06, 0.1, 0.06, 0.1] });
  text(s, "run", [
    { text: "Run it: ", options: { bold: true } },
    { text: "python run_demo.py", options: { fontFace: MONO, color: HEX.accent1, bold: true } },
    { text: "    47 tests  |  live dashboard: kash-talel.github.io/snowflake" },
  ], { x: M + 2.95, y: 6.18, w: CW - 2.95, h: 0.35, fontSize: 14, color: C.text2 });
  s.addNotes(
    "To practise the investigation we built a small simulated Snowflake account: 171 sign-ins, 813 queries, six users over thirty days. " +
    "The attacker is only present as log entries, using reserved documentation IP addresses. " +
    "We also added traps: an analyst travelling with MFA, and an analyst doing a small legitimate export through a temporary stage. " +
    "Five rules analyse the logs. SF-01 catches the rapeflake and DBeaver sessions. SF-02 catches the password-only login from a new IP at three in the morning on a Sunday, right after failed attempts. " +
    "SF-03 lists accounts without MFA, the root cause. SF-04 scores the staging chain: almost nine million rows is critical, while the analyst's small export is only medium. " +
    "[If time allows: switch to the terminal and run python run_demo.py; the saved output is in demo_output/demo_run.txt.]"
  );
}

// ================================================================ 9. Rebuilt timeline
{
  const s = content("Detection");
  s.addText("The attack timeline, rebuilt from the logs", { placeholder: "title" });
  const ev = [
    ["Sun 14 Apr 03:11", "2 failed logins with stolen passwords", "Credential testing", C.accent3],
    ["03:12", "Password-only login, client 'rapeflake' (VPN)", "Initial access", C.accent2],
    ["03:13", "CURRENT_USER(), SHOW GRANTS, SHOW DATABASES", "Discovery", C.accent1],
    ["Mon 15 Apr 22:47", "DBeaver Ultimate login from a VPS", "Initial access", C.accent2],
    ["22:48", "SHOW TABLES; SELECT * ... LIMIT 10 on 3 tables", "Collection", C.accent1],
    ["22:50 to 22:57", "TEMP STAGE + 3 x COPY INTO (gzip)", "Staging", C.accent2],
    ["23:04 to 23:12", "3 x GET: 24 files downloaded", "Exfiltration", C.accent2],
    ["Thu 18 Apr 10:04", "Account disabled; MFA + network policy", "Response", C.accent4],
    ["Fri 19 Apr 01:33", "Attacker returns: error 390422", "Blocked", C.accent4],
  ];
  const y0 = 1.5, rh = 0.565, xl = M + 0.05;
  s.addShape(S.LINE, { objectName: "rail", x: xl + 2.27, y: y0 + 0.2, w: 0, h: rh * (ev.length - 1),
    line: { color: HEX.accent6, width: 2 } });
  ev.forEach(([t, d, ph, col], i) => {
    const y = y0 + i * rh;
    text(s, `tl time ${i + 1}`, t, { x: xl, y, w: 2.05, h: 0.4, fontSize: 13, bold: true, align: "right",
      color: C.text1, valign: "middle" });
    s.addShape(S.OVAL, { objectName: `tl dot ${i + 1}`, x: xl + 2.15, y: y + 0.08, w: 0.24, h: 0.24,
      fill: { color: col }, line: { color: HEX.lt1, width: 1.5 } });
    text(s, `tl text ${i + 1}`, d, { x: xl + 2.55, y, w: 4.75, h: 0.4, fontSize: 14, color: C.text2, valign: "middle" });
    text(s, `tl phase ${i + 1}`, ph, { x: xl + 7.35, y, w: 1.6, h: 0.4, fontSize: 12, bold: true, color: col, valign: "middle" });
  });
  const big = [["4 d 6 h", "from first login attempt to containment"], ["8.99 M", "rows unloaded from 3 tables"], ["24", "compressed files pulled with GET"]];
  big.forEach(([n, l], i) => {
    const y = 1.5 + i * 1.68;
    card(s, `outcome ${i + 1}`, M + 9.25, y, CW - 9.25, 1.5, i === 0 ? HEX.dk1 : C.background2);
    text(s, `outcome n ${i + 1}`, n, { x: M + 9.5, y: y + 0.15, w: CW - 9.75, h: 0.7, fontSize: 34, bold: true,
      color: i === 0 ? C.background1 : C.accent2, fontFace: THEME.headFontFace });
    text(s, `outcome l ${i + 1}`, l, { x: M + 9.5, y: y + 0.85, w: CW - 9.75, h: 0.55, fontSize: 14,
      color: i === 0 ? C.accent6 : C.text2 });
  });
  source(s, "Output of detection/timeline.py on the lab logs: pivots from high-severity findings (IPs, sessions, user), then every related login and query.");
  s.addNotes(
    "From those findings, our timeline module pivots on the attacker's IP addresses and sessions and rebuilds the story automatically. " +
    "Sunday at 3:11 in the morning, two failed logins, then a password-only login with rapeflake and a minute of reconnaissance. " +
    "The next night, a DBeaver session from a rented server: samples, temporary stage, three COPY INTO, and three GET commands, twenty-four files. " +
    "Thursday the defenders disable the account and enforce MFA and a network policy, and on Friday the attacker's return is rejected with error 390422. " +
    "Exposure window: four days and six hours; almost nine million rows. This is exactly the reasoning an analyst does by hand, just automated."
  );
}

// ================================================================ 10. Defense
pres.addSection({ title: "Defense" });
{
  const s = content("Defense");
  s.addText("Same sign-ins, different policy", { placeholder: "title" });
  const OK = (good) => ({ text: "ALLOWED", options: { bold: true, color: good ? HEX.accent4 : HEX.lt1,
    fill: { color: good ? "E6F2EA" : HEX.accent2 } } });
  const NO = (good) => ({ text: "REJECTED", options: { bold: true, color: good ? HEX.lt1 : "8A5A12",
    fill: { color: good ? HEX.accent4 : "FBEBD3" } } });
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 }, align: "center" } });
  const who = (t, sub, bad) => ({ text: [{ text: t, options: { bold: true, color: bad ? HEX.accent2 : HEX.dk2, breakLine: true } },
    { text: sub, options: { fontSize: 11, color: HEX.accent5 } }] });
  const rows = [
    [hdr("Recorded sign-in"), hdr("As breached"), hdr("MFA only"), hdr("Network policy only"), hdr("MFA + network policy")],
    [who("Attacker, 14 Apr", "203.0.113.61  password only", true), OK(false), NO(true), NO(true), NO(true)],
    [who("Attacker, 15 Apr", "198.51.100.23  password only", true), OK(false), NO(true), NO(true), NO(true)],
    [who("Analyst, office", "192.0.2.21  password + Duo"), OK(true), OK(true), OK(true), OK(true)],
    [who("DBA, SSO", "192.0.2.10  SAML"), OK(true), OK(true), OK(true), OK(true)],
    [who("ETL service", "192.0.2.200  key-pair"), OK(true), OK(true), OK(true), OK(true)],
    [who("Analyst, hotel Wi-Fi", "2001:db8:4::17  password + Duo"), OK(true), OK(true), NO(false), NO(false)],
  ].map((r) => r.map((c, j) => (j > 0 && c.options ? { text: c.text, options: Object.assign({ align: "center" }, c.options) } : c)));
  s.addTable(rows, { objectName: "policy matrix", x: M, y: 1.5, w: 8.2, colW: [2.6, 1.3, 1.3, 1.5, 1.5], fontSize: 13,
    valign: "middle", rowH: [0.55, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62], color: HEX.dk2,
    border: { type: "solid", pt: 1, color: "FFFFFF" }, fill: { color: HEX.lt2 }, margin: [0.04, 0.08, 0.04, 0.08] });
  card(s, "policy sql panel", M + 8.55, 1.5, CW - 8.55, 2.75, HEX.dk1);
  s.addText([
    { text: "CREATE NETWORK POLICY corp_only", options: { breakLine: true } },
    { text: "  ALLOWED_IP_LIST =", options: { breakLine: true } },
    { text: "    ('192.0.2.0/24');", options: { breakLine: true } },
    { text: "ALTER ACCOUNT SET", options: { breakLine: true } },
    { text: "  NETWORK_POLICY = corp_only;", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "CREATE AUTHENTICATION POLICY", options: { breakLine: true } },
    { text: "  require_mfa", options: { breakLine: true } },
    { text: "  MFA_ENROLLMENT = REQUIRED;", options: { breakLine: true } },
    { text: "ALTER ACCOUNT SET AUTHENTICATION", options: { breakLine: true } },
    { text: "  POLICY require_mfa;" },
  ], { objectName: "policy sql", x: M + 8.75, y: 1.65, w: CW - 8.95, h: 2.45, fontFace: MONO, fontSize: 11,
    color: HEX.lt1, margin: 0, valign: "top", isTextBox: true });
  text(s, "takeaway", [
    { text: "Either control alone rejects a stolen password. ", options: { bold: true, color: HEX.dk1, breakLine: true } },
    { text: "Together they give defence in depth: the network policy refuses the connection (390422) before the password is even checked. Trade-off: travellers need VPN or SSO egress." },
  ], { x: M + 8.55, y: 4.45, w: CW - 8.55, h: 2.0, fontSize: 14, color: C.text2 });
  source(s, "Output of lab/policy_sim.py: the recorded LOGIN_HISTORY rows replayed against four policy configurations (models Snowflake's evaluation order).");
  s.addNotes(
    "Last technical slide: would simple controls have stopped this? Our policy model takes the sign-ins exactly as recorded in the log and replays them against four configurations. " +
    "As breached, the attacker's two logins are allowed. With MFA only, they are rejected: a stolen password cannot answer the second factor. " +
    "With a network policy only, they are rejected with error 390422 because the IP is not on the allow-list. With both, defence in depth. " +
    "And the legitimate users keep working: office analyst with Duo, the DBA through SSO, the ETL job with a key pair. " +
    "To be honest about the trade-off, the travelling analyst is also blocked by the network policy, which is why companies route travellers through VPN or SSO."
  );
}

// ================================================================ 11. Lessons
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Defense" });
  s.addText("Lessons learned", { placeholder: "title" });
  const lessons = [
    ["Enforce MFA for every human sign-in", "It alone would have stopped the campaign. Snowflake now makes it mandatory."],
    ["Restrict where sign-ins can come from", "Network policies or private connectivity: an independent second layer."],
    ["No passwords for machines", "Service users with key-pair or OAuth, TYPE = SERVICE."],
    ["Treat infostealers as a cloud-identity risk", "Rotate credentials, manage contractor devices, watch leak feeds."],
    ["Hunt in the audit logs", "Client, factors, IP, and TEMP STAGE, then COPY INTO, then GET: the attack is all there."],
  ];
  lessons.forEach(([h, d], i) => {
    const y = 1.55 + i * 0.98;
    circle(s, `lesson num ${i + 1}`, i + 1, M, y + 0.04, 0.55, i === 0 ? C.accent2 : C.accent1, C.background1, 18);
    text(s, `lesson head ${i + 1}`, h, { x: M + 0.8, y, w: 7.6, h: 0.42, fontSize: 20, bold: true, color: C.background1 });
    text(s, `lesson body ${i + 1}`, d, { x: M + 0.8, y: y + 0.44, w: 7.6, h: 0.42, fontSize: 15, color: C.accent6 });
  });
  card(s, "questions card", M + 8.9, 1.55, CW - 8.9, 4.75, HEX.dk2);
  text(s, "questions", "Questions?", { x: M + 9.15, y: 1.7, w: CW - 9.4, h: 0.7, fontSize: 34, bold: true,
    color: C.background1, fontFace: THEME.headFontFace });
  const qr = 1.7, qx = M + 8.9 + (CW - 8.9 - qr) / 2;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: "qr frame", x: qx - 0.08, y: 2.47, w: qr + 0.16, h: qr + 0.16,
    fill: { color: "FFFFFF" }, line: { color: "FFFFFF", width: 0 }, rectRadius: 0.08 });
  s.addImage({ path: path.join(__dirname, "assets", "qr_dashboard.png"), x: qx, y: 2.55, w: qr, h: qr,
    altText: "QR code linking to the live dashboard at kash-talel.github.io/snowflake",
    hyperlink: { url: "https://kash-talel.github.io/snowflake/" } });
  text(s, "repo pointer", [
    { text: "Scan: flip the MFA switch yourself", options: { breakLine: true } },
    { text: "kash-talel.github.io/snowflake", options: { bold: true, color: HEX.lt1,
      hyperlink: { url: "https://kash-talel.github.io/snowflake/" } } },
  ], { x: M + 9.15, y: 4.37, w: CW - 9.4, h: 0.62, fontSize: 13, color: C.accent6, align: "center" });
  text(s, "sources", "Code and report: github.com/kash-talel/snowflake. Sources: Mandiant UNC5537 (10 Jun 2024); Snowflake notice and IOCs; CISA alert (3 Jun 2024).",
    { x: M + 9.15, y: 5.12, w: CW - 9.4, h: 1.0, fontSize: 10.5, italic: true, color: C.accent6 });
  s.addNotes(
    "To conclude, five lessons. First, MFA for every human sign-in; on its own it would have stopped this campaign, and Snowflake has since made it mandatory. " +
    "Second, restrict where sign-ins can come from, as an independent layer. Third, no passwords for machine accounts. " +
    "Fourth, infostealers are a cloud identity problem: rotate credentials and control the devices, including contractors', that hold access. " +
    "And fifth, for this course: the whole attack was in the logs. With a few joins and simple rules you can rebuild it, and better, alert on it. " +
    "If you want to try it yourself, scan the code: it opens our dashboard, and the MFA switch rejects the attacker's logins live. Thank you. We are happy to take questions."
  );
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log(`wrote ${OUT}`);
})();
