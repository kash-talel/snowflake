"""Tests for the published artefacts: dashboard page and report figures."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from detection.logs import AuditLogs

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "index.html"


@pytest.fixture(scope="module")
def page() -> str:
    return PAGE.read_text("utf-8")


@pytest.fixture(scope="module")
def data(page) -> dict:
    m = re.search(r"const D = (\{.*?\});\n", page, re.S)
    assert m, "embedded data not found: run python tools/build_dashboard.py"
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_dashboard_data_matches_the_logs(data):
    logs = AuditLogs.load()
    assert data["counts"] == {"logins": len(logs.logins), "sessions": len(logs.sessions),
                              "queries": len(logs.queries)}
    assert sum(len(q) for q in data["queries"].values()) == len(logs.queries)


def test_dashboard_policy_switches_stop_the_attacker(data):
    attacker = [l for l in data["logins"] if l["ok"] and l["attacker"]]
    assert len(attacker) == 2
    assert all(l["pol"]["as_breached"][0] for l in attacker)
    for key in ("mfa_only", "network_only", "hardened"):
        assert not any(l["pol"][key][0] for l in attacker)


def test_dashboard_is_self_contained(page):
    assert not re.search(r"""<(script|link|img|iframe)[^>]+(src|href)=["']https?:""", page)
    assert "fetch(" not in page and "XMLHttpRequest" not in page


def test_report_figures_exist():
    md = (ROOT / "report" / "report.md").read_text("utf-8")
    figs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", md)
    assert len(figs) == 3
    for f in figs:
        assert (ROOT / "report" / f).exists(), f


def test_no_local_paths_in_published_files():
    """Nothing we publish may contain the author's machine paths. Paths in the
    synthetic logs (fictional victims' GET targets) are allowed by name."""
    import subprocess

    allowed = {"administrator", "rchen"}
    pattern = re.compile(r"(?:[A-Za-z]:[/\\]+Users[/\\]+|/home/|/Users/)([A-Za-z0-9_.~-]+)", re.I)
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    leaks = []
    for f in files:
        p = ROOT / f
        if p.suffix.lower() in {".png", ".gif", ".pptx", ".pdf"} or not p.is_file():
            continue
        for m in pattern.finditer(p.read_text("utf-8", errors="ignore")):
            if m.group(1).lower() not in allowed:
                leaks.append(f"{f}: {m.group(0)}")
    assert not leaks, leaks
