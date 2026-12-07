"""Build the report figures in report/figures/.

    python tools/build_figures.py

fig1_attack_flow.png   attack chain with ATT&CK IDs and the three missing controls
fig2_incident_timeline.png   the real incident, Nov 2020 to 2026 (sequence, not to scale)
fig3_signins.png       every lab sign-in by day and hour: the attacker's logins stand out
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from detection.logs import AuditLogs  # noqa: E402
from detection.rules import run_all  # noqa: E402
from detection.timeline import build_timeline  # noqa: E402

OUT = ROOT / "report" / "figures"
DPI = 220

# Palette shared with the slides and the report (glacier + alert)
INK, INK2, MUTED = "#0B1F2E", "#1B3A4B", "#5E7180"
TEAL, ICE, ICE_TEXT = "#1F6F8B", "#EAF2F6", "#9CC5D6"
ALERT, ALERT_TINT = "#C8102E", "#FBE9EC"
GOOD, AMBER = "#2E7D4F", "#D98A1E"
GRID, AXIS = "#E7E7E7", "#C2C2C2"
SERIES_NORMAL = "#257de0"   # categorical slot 1 (dataviz reference palette)
CRITICAL = "#dc3c3d"        # status: critical

plt.rcParams.update({
    "font.family": ["Calibri", "DejaVu Sans"],
    "font.size": 9.5,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": INK,
    "svg.fonttype": "none",
})


def box(ax, x, y, w, h, title, sub, tech, hot=False, dark=False):
    face = INK if dark else (ALERT_TINT if hot else ICE)
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=face, ec="none"))
    tc = "white" if dark else INK
    ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=10.5, weight="bold", color=tc)
    ax.text(x + w / 2, y + h / 2 - 0.02, sub, ha="center", va="center", fontsize=8.6,
            color=ICE_TEXT if dark else INK2, linespacing=1.25)
    ax.text(x + w / 2, y + 0.13, tech, ha="center", va="bottom", fontsize=8.2, weight="bold",
            family="monospace", color=ALERT if (hot or dark) else TEAL)


def arrow(ax, x1, y1, x2, y2, color=MUTED, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=11,
                                 color=color, lw=1.4, connectionstyle=f"arc3,rad={rad}"))


def fig_attack_flow() -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 3.55))
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.95); ax.axis("off")
    w, h, gap = 2.2, 1.55, (10 - 4 * 2.2) / 3
    top = [
        ("Infostealer", "malware copies saved\npasswords (contractor PCs)", "T1555.003", False, False),
        ("Credential dump", "logs sold and shared;\nfiltered for Snowflake", "", False, False),
        ("Valid account", "password-only login\nfrom VPN / VPS", "T1078.004", False, True),
        ("Discovery", "FROSTBITE 'rapeflake':\nuser, role, IP, grants", "T1033 T1087.004", False, False),
    ]
    bottom = [
        ("Collection", "SHOW TABLES;\nSELECT * ... LIMIT 10", "T1213", False, False),
        ("Staging", "CREATE TEMP STAGE;\nCOPY INTO @stage (gzip)", "T1074.002 T1560", True, False),
        ("Exfiltration", "GET @stage to the\nattacker's machine", "T1567", True, False),
        ("Extortion", "data sold; ransom\ndemanded from victims", "T1657", False, False),
    ]
    yt, yb = 3.25, 0.75
    for i, (t, s, k, hot, dark) in enumerate(top):
        x = i * (w + gap)
        box(ax, x, yt, w, h, t, s, k, hot, dark)
        if i < 3:
            arrow(ax, x + w + 0.04, yt + h / 2, x + w + gap - 0.04, yt + h / 2)
    # bottom row runs left to right as well; connect top-right to bottom-left
    for i, (t, s, k, hot, dark) in enumerate(bottom):
        x = i * (w + gap)
        box(ax, x, yb, w, h, t, s, k, hot, dark)
        if i < 3:
            arrow(ax, x + w + 0.04, yb + h / 2, x + w + gap - 0.04, yb + h / 2,
                  color=ALERT if i in (1,) else MUTED)
    arrow(ax, 3 * (w + gap) + w / 2, yt - 0.04, w / 2, yb + h + 0.04, rad=-0.08)
    # missing controls callout under the 'Valid account' box
    vx = 2 * (w + gap)
    ax.text(vx + w / 2, yt - 0.12, "missing: MFA  |  rotation  |  network policy", ha="center", va="top",
            fontsize=8.6, weight="bold", color=ALERT,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=ALERT, lw=0.8))
    ax.text(0, 0.18, "Outside Snowflake", fontsize=8, color=MUTED, style="italic")
    ax.text(2 * (w + gap), 0.18, "Inside the victim's Snowflake account: everything from here is in the audit logs",
            fontsize=8, color=MUTED, style="italic")
    return save(fig, "fig1_attack_flow.png")


def fig_incident_timeline() -> Path:
    events = [
        ("Nov 2020", "Oldest infostealer\ncredential later used", MUTED),
        ("mid-Apr 2024", "Activity begins;\nAT&T data taken 14-25 Apr", ALERT),
        ("23 May 2024", "Snowflake\nbecomes aware", TEAL),
        ("2 Jun 2024", "Joint notice\nwith IOCs", TEAL),
        ("3 Jun 2024", "CISA\nalert", TEAL),
        ("10 Jun 2024", "Mandiant names\nUNC5537 (~165 orgs)", TEAL),
        ("12 Jul 2024", "AT&T\ndiscloses (8-K)", ALERT),
        ("Nov 2024", "Moucka and Binns\nindicted", AMBER),
        ("2025-2026", "Guilty pleas; MFA\nmandatory on Snowflake", GOOD),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 2.35))
    n = len(events)
    ax.set_xlim(-0.6, n - 0.4); ax.set_ylim(-1.6, 1.6); ax.axis("off")
    ax.plot([-0.5, n - 0.5], [0, 0], color=ICE_TEXT, lw=2.5, solid_capstyle="round", zorder=1)
    for i, (d, label, c) in enumerate(events):
        up = i % 2 == 0
        ax.plot([i, i], [0, 0.42 if up else -0.42], color=ICE_TEXT, lw=1, zorder=1)
        ax.scatter([i], [0], s=46, color=c, edgecolor="white", linewidth=1.5, zorder=3)
        y = 0.5 if up else -0.5
        ax.text(i, y, d, ha="center", va="bottom" if up else "top", fontsize=9, weight="bold", color=c)
        ax.text(i, y + (0.27 if up else -0.27), label, ha="center", va="bottom" if up else "top",
                fontsize=7.8, color=INK2, linespacing=1.15)
    ax.text(n - 0.45, -1.55, "sequence of events, not to scale", ha="right", fontsize=7.5, color=MUTED, style="italic")
    return save(fig, "fig2_incident_timeline.png")


def fig_signins() -> Path:
    logs = AuditLogs.load()
    findings = run_all(logs)
    tl = build_timeline(logs, findings)
    flagged = {(f.user, f.ip, f.time) for f in findings if f.rule == "SF-02"}

    def hour(ts):
        return ts.hour + ts.minute / 60

    normal, attack, rejected, failed = [], [], [], []
    for r in logs.logins:
        ts = r["_ts"]
        if r["IS_SUCCESS"] == "YES":
            (attack if (r["USER_NAME"], r["CLIENT_IP"], ts) in flagged else normal).append((ts, hour(ts)))
        elif r.get("ERROR_CODE") == 390422:
            rejected.append((ts, hour(ts)))
        else:
            failed.append((ts, hour(ts)))

    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    start = datetime(2024, 4, 1, tzinfo=timezone.utc)
    for d in range(30):  # weekends
        day = start + timedelta(days=d)
        if day.weekday() >= 5:
            ax.axvspan(day, day + timedelta(days=1), color="#F3F6F8", lw=0, zorder=0)
    ax.axhspan(6, 20, color="#F7FAFB", lw=0, zorder=0)
    ax.text(start + timedelta(hours=6), 19.4, "business hours 06-20 UTC", fontsize=7.5, color=MUTED, va="top")

    def xs(p):
        return [t for t, _ in p], [h for _, h in p]

    ax.scatter(*xs(normal), s=11, color=SERIES_NORMAL, alpha=0.55, lw=0, label="Normal sign-in", zorder=2)
    ax.scatter(*xs(failed), s=30, marker="x", color=AMBER, lw=1.8, label="Failed (wrong password)", zorder=5)
    ax.scatter(*xs(rejected), s=40, marker="s", facecolor="white", edgecolor=GOOD, lw=1.6,
               label="Rejected by network policy", zorder=3)
    ax.scatter(*xs(attack), s=70, color=CRITICAL, edgecolor="white", lw=1.5,
               label="Flagged: password-only, new IP", zorder=4)
    labels = {
        0: "Sun 14 Apr 03:12: 2 failed logins,\nthen 'rapeflake' gets in",
        1: "Mon 15 Apr 22:47\nDBeaver: 8.99 M rows out",
    }
    for i, (t, h) in enumerate(sorted(attack)):
        ax.annotate(labels.get(i, ""), (t, h), xytext=(-12, 16 if i == 0 else -2), textcoords="offset points",
                    fontsize=8, color=INK, weight="bold", va="center", ha="right")
    if tl.contained:
        ax.axvline(tl.contained, color=GOOD, lw=1.2, ls=(0, (3, 2)), zorder=1)
        ax.text(tl.contained + timedelta(hours=6), 23.3, "containment\n18 Apr 10:04", fontsize=7.8, color=GOOD,
                va="top")
    ax.set_ylim(0, 24); ax.set_yticks([0, 6, 12, 18, 24])
    ax.set_yticklabels(["00:00", "06:00", "12:00", "18:00", "24:00"])
    ax.set_xlim(start, start + timedelta(days=30) - timedelta(minutes=1))
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 8, 15, 22, 29]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_ylabel("time of day (UTC)")
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4, frameon=False, fontsize=8,
              handletextpad=0.3, columnspacing=1.2)
    ax.set_title("Every sign-in to EXAMPLECO, April 2024 (lab data): shaded columns are weekends",
                 fontsize=9, color=MUTED, loc="left")
    return save(fig, "fig3_signins.png")


def save(fig, name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def main() -> int:
    for fn in (fig_attack_flow, fig_incident_timeline, fig_signins):
        p = fn()
        print(f"  wrote {p.relative_to(ROOT).as_posix()} ({p.stat().st_size / 1e3:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
