#!/usr/bin/env python3
"""Verify the 50-tool catalog: structure, freshness, and (optionally) links.

Offline mode (default; what CI tests use) checks catalog structure and
reports verification freshness: every tool must carry ``official_url``,
``cost_tier``, ``cost_license_note_en``, ``free_alternative_en``,
``last_verified`` (ISO date) and ``verification_status``. Tools whose
``last_verified`` is older than ``--max-age-days`` (default 90) are
reported as STALE — stale verification is shown, never silently treated
as fresh.

Live mode (``--live``) additionally requests every official and tutorial
URL (HEAD, falling back to GET) and reports ok / redirect / broken /
unreachable per link. Run it manually or on a schedule (e.g. monthly);
it needs network and is never part of the offline test suite.

Exit code: 0 when structure is valid and (in live mode) no link is
broken; 1 otherwise. Staleness alone does not fail unless
``--fail-on-stale`` is given.

Standard library only.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

DEFAULT_CATALOG = (Path(__file__).resolve().parent.parent
                   / "references" / "tools" / "tools_catalog.json")
COST_TIERS = {"free", "freemium", "commercial"}
REQUIRED_TOOL_FIELDS = [
    "id", "name", "official_url", "cost_tier", "cost_license_note_en",
    "free_alternative_en", "last_verified", "verification_status",
    "tutorials",
]


def load_catalog(path=DEFAULT_CATALOG) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_structure(catalog: dict) -> list:
    errors = []
    tools = catalog.get("tools")
    if not isinstance(tools, list) or not tools:
        return ["catalog.tools must be a non-empty list"]
    if catalog.get("total_tools") != len(tools):
        errors.append(f"total_tools={catalog.get('total_tools')} but "
                      f"{len(tools)} tools present")
    seen = set()
    tutorial_count = 0
    for tool in tools:
        tid = tool.get("id", "<unknown>")
        for field in REQUIRED_TOOL_FIELDS:
            if field not in tool or tool[field] in (None, ""):
                if field == "free_alternative_en" and tool.get(field) == "":
                    continue  # empty means: tool is free / no alternative
                errors.append(f"{tid}: missing or empty field: {field}")
        if tid in seen:
            errors.append(f"{tid}: duplicate tool id")
        seen.add(tid)
        if tool.get("cost_tier") not in COST_TIERS:
            errors.append(f"{tid}: invalid cost_tier "
                          f"{tool.get('cost_tier')!r}")
        url = tool.get("official_url", "")
        if not (isinstance(url, str) and url.startswith(("http://",
                                                          "https://"))):
            errors.append(f"{tid}: official_url is not an http(s) URL")
        try:
            date.fromisoformat(str(tool.get("last_verified")))
        except ValueError:
            errors.append(f"{tid}: last_verified is not an ISO date: "
                          f"{tool.get('last_verified')!r}")
        tutorials = tool.get("tutorials") or []
        tutorial_count += len(tutorials)
        for tut in tutorials:
            if not str(tut.get("url", "")).startswith(("http://",
                                                        "https://")):
                errors.append(f"{tid}: tutorial without http(s) url: "
                              f"{tut.get('title')!r}")
    if catalog.get("total_tutorials") != tutorial_count:
        errors.append(f"total_tutorials={catalog.get('total_tutorials')} "
                      f"but {tutorial_count} tutorials present")
    return errors


def freshness_report(catalog: dict, today=None, max_age_days=90) -> dict:
    today = today or date.today()
    stale, fresh, unverified = [], [], []
    for tool in catalog.get("tools", []):
        if tool.get("verification_status") != "verified":
            unverified.append(tool["id"])
            continue
        age = (today - date.fromisoformat(tool["last_verified"])).days
        (stale if age > max_age_days else fresh).append(
            {"id": tool["id"], "last_verified": tool["last_verified"],
             "age_days": age})
    return {"today": today.isoformat(), "max_age_days": max_age_days,
            "fresh": fresh, "stale": stale, "unverified": unverified}


def check_url(url: str, timeout=15) -> dict:
    """HEAD (fallback GET) one URL; classify the result honestly."""
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(
            url, method=method,
            headers={"User-Agent": "research-skills-suite link check"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                return {"url": url, "status": "ok",
                        "http_status": resp.status,
                        "final_url": resp.geturl()}
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (403, 405, 501):
                continue  # some servers refuse HEAD; retry with GET
            return {"url": url, "status": "broken",
                    "http_status": exc.code}
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if method == "HEAD":
                continue
            return {"url": url, "status": "unreachable",
                    "error": str(exc)}
    return {"url": url, "status": "unreachable", "error": "no response"}


def live_report(catalog: dict, timeout=15) -> dict:
    results = []
    for tool in catalog.get("tools", []):
        for kind, url in [("official", tool["official_url"])] + [
                ("tutorial", t["url"]) for t in tool.get("tutorials", [])]:
            result = check_url(url, timeout=timeout)
            result.update({"tool_id": tool["id"], "kind": kind})
            results.append(result)
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"checked": len(results), "counts": counts, "results": results}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    parser.add_argument("--live", action="store_true",
                        help="also request every URL (needs network)")
    parser.add_argument("--max-age-days", type=int, default=90)
    parser.add_argument("--fail-on-stale", action="store_true")
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args(argv)

    catalog = load_catalog(args.catalog)
    errors = validate_structure(catalog)
    report = {"structure_errors": errors,
              "freshness": freshness_report(
                  catalog, max_age_days=args.max_age_days)}
    ok = not errors
    if args.fail_on_stale and (report["freshness"]["stale"]
                               or report["freshness"]["unverified"]):
        ok = False
    if args.live:
        report["live"] = live_report(catalog, timeout=args.timeout)
        if report["live"]["counts"].get("broken"):
            ok = False
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
