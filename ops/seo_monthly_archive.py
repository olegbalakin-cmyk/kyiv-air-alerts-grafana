#!/usr/bin/env python3
"""Read-only monthly archive preparation from the verified site-prod generation."""
import argparse
from datetime import datetime, timedelta
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

SITE = "https://ukraine-air-alerts.netlify.app"
PREFIX = "kyiv-air-alerts-grafana"
MANIFEST = "static-archive-manifest.json"
INDEX = "historical-daily-kpi.json"
KYIV = ZoneInfo("Europe/Kyiv")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fetch(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": "AirAlertsMonthlyArchive/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        require(resp.status == 200 and resp.geturl() == url, "UNEXPECTED_PUBLIC_RESPONSE")
        raw = resp.read(limit + 1)
    require(len(raw) <= limit, "PUBLIC_RESPONSE_TOO_LARGE")
    return raw


def month_before(day):
    return (day.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")


def by_month(series):
    return {slug: {m["ym"]: m for m in city["months"]} for slug, city in series.items()}


def decide(candidate, previous, target):
    """Compare verified month identities, not changing generation timestamps."""
    new, old = by_month(candidate), by_month(previous)
    require(len(new) == 23 and set(new) == set(old), "CITY_MEMBERSHIP_DRIFT")
    if any(candidate[s]["type"] != previous[s]["type"] for s in new):
        return "BLOCKED", "CITY_SCOPE_DRIFT"
    if any(not set(old[s]).issubset(new[s]) for s in new):
        return "BLOCKED", "PUBLISHED_COVERAGE_REGRESSION"
    if any(target not in months for months in new.values()):
        return "BLOCKED", "PREVIOUS_MONTH_NOT_VERIFIED_FOR_23"
    already = sum(target in months for months in old.values())
    if already == 23:
        return "NO_CHANGE", "TARGET_MONTH_ALREADY_PUBLISHED"
    if already:
        return "BLOCKED", "PARTIAL_PRIOR_PUBLICATION"
    return "READY", "ALL_23_NEW_MONTHS_VERIFIED"


def published_baseline(builder):
    manifest_raw = fetch(SITE + "/" + MANIFEST, 1024 * 1024)
    index_raw = fetch(SITE + "/" + INDEX, 32 * 1024 * 1024)
    manifest = json.loads(manifest_raw)
    require(manifest.get("schema") == "verified-air-alert-html-archive-v1"
            and manifest.get("cities") == 23
            and manifest.get("source_git_blob") == blob(index_raw), "PUBLISHED_SOURCE_BINDING")
    prior = builder.verified_series(json.loads(index_raw))
    counts = {s: len(v["months"]) for s, v in prior.items()}
    require(manifest.get("per_city_months") == counts
            and manifest.get("verified_full_months") == sum(counts.values()), "PUBLISHED_MANIFEST_PARITY")
    return manifest_raw, index_raw, prior


def prepare(source, proof, as_of):
    proof.mkdir(parents=True, exist_ok=True)
    scripts = source / PREFIX / "scripts"
    exporter = load_module(scripts / "export_verified_neon_historical_kpi.py", "monthly_export")
    builder = load_module(scripts / "build_historical_static_archive.py", "monthly_builder")
    dashboard_path = source / PREFIX / "data/dashboard_data.json"
    dashboard = json.loads(dashboard_path.read_bytes())
    index = exporter.verified_index(dashboard)
    authority = dashboard["meta"]["publication_authority"]
    require(authority.get("publication_allowed") is True
            and authority.get("scope") == "PRODUCTION_NEON_GIT_RELEASE"
            and authority.get("delivery") == "site-prod-git"
            and authority.get("source_fallback") is False
            and authority.get("release_manifest_sha256") == index["meta"].get("release_manifest_sha256"),
            "UNBOUND_PRODUCTION_GENERATION")
    generated = datetime.fromisoformat(index["meta"]["generated_at"])
    require(generated.utcoffset() is not None, "SOURCE_TIMEZONE")
    captured = generated.astimezone(KYIV).date()
    require(captured <= as_of, "SOURCE_FROM_FUTURE")
    target = month_before(as_of)
    data = builder.verified_series(index)
    months = by_month(data)
    absent = sorted(s for s, rows in months.items() if target not in rows)
    report = {
        "schema": "seo-monthly-archive-preparation-v2",
        "target_month": target,
        "as_of": as_of.isoformat(),
        "site_prod_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip(),
        "dashboard_git_blob": blob(dashboard_path.read_bytes()),
        "generation": index["meta"]["generated_at"],
        "release_manifest_sha256": index["meta"]["release_manifest_sha256"],
        "verified_full_months": index["meta"]["verified_full_metric_months"],
        "missing_target_cities": absent,
        "decision": "BLOCKED", "reason": "NOT_EVALUATED",
        "production_deploy_allowed": False,
        "neon_write_allowed": False,
        "git_write_allowed": False,
    }
    # The archive has stricter daily coverage than the dashboard's aggregates.
    # Require both to agree for each city before creating a publishable candidate.
    for slug, rows in months.items():
        if target not in rows:
            continue
        row = rows[target]
        matches = [m for m in dashboard["cities"][slug]["monthly"] if m["month"] == target]
        require(len(matches) == 1, "DASHBOARD_MONTH_MISSING:" + slug)
        expected = matches[0]
        require(not expected.get("is_partial_period")
                and row["count"] == expected["alerts_started"]
                and math.isclose(row["seconds"], expected["total_alert_duration_seconds"], rel_tol=0, abs_tol=.01),
                "DASHBOARD_MONTH_PARITY:" + slug)
    report["target_city_totals"] = {s: {"alerts_started": rows[target]["count"], "seconds": rows[target]["seconds"]}
                                    for s, rows in months.items() if target in rows}
    if captured < as_of.replace(day=1):
        report["reason"] = "SOURCE_BEFORE_MONTH_END"
    elif absent:
        report["reason"] = "PREVIOUS_MONTH_NOT_VERIFIED_FOR_23"
    else:
        try:
            manifest_raw, previous_raw, prior = published_baseline(builder)
            report["published_manifest_sha256"] = hashlib.sha256(manifest_raw).hexdigest()
            report["published_source_git_blob"] = blob(previous_raw)
            report["published_full_months"] = sum(len(v["months"]) for v in prior.values())
            report["decision"], report["reason"] = decide(data, prior, target)
            old = by_month(prior)
            report["revised_prior_months"] = [
                [s, ym] for s in months for ym, value in old[s].items()
                if ym in months[s] and value != months[s][ym]
            ]
            (proof / "published-manifest.json").write_bytes(manifest_raw)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            report["reason"] = "PUBLISHED_BASELINE_UNVERIFIED"
            report["detail"] = str(exc)[:240]

    # Always retain verified source and evidence; build complete archive even if
    # access to the actual live baseline fails. BLOCKED never authorizes release.
    raw = (json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    report["candidate_git_blob"] = blob(raw)
    (proof / INDEX).write_bytes(raw)
    (proof / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    if captured >= as_of.replace(day=1) and not absent and report["decision"] != "NO_CHANGE":
        shutil.copyfile(proof / INDEX, source / INDEX)
        subprocess.run(["python3", "-m", "unittest", "discover", "-s", "tests",
                        "-p", "test_seo_*archive*.py", "-v"], cwd=source, check=True)
        recipe = tomllib.loads((source / "netlify.toml").read_text())["build"]
        require(recipe["publish"] == "_site", "UNEXPECTED_PUBLISH_DIR")
        subprocess.run(["bash", "-e", "-o", "pipefail", "-c", recipe["command"]],
                       cwd=source, check=True)
        output = source / "_site"
        result = json.loads((output / MANIFEST).read_bytes())
        require(result["source_git_blob"] == blob(raw)
                and result["verified_full_months"] == report["verified_full_months"]
                and result["cities"] == 23, "BUILT_ARCHIVE_PARITY")
        require((output / INDEX).read_bytes() == raw, "BUILT_INDEX_DRIFT")
        locations = {n.text for n in ET.parse(output / "sitemap.xml").findall(
            ".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        require(len(locations) == result["sitemap_url_count"], "SITEMAP_COUNT_DRIFT")
        for slug in months:
            for locale in ("", "en/"):
                path = f"{locale}stats/{slug}/{target}/"
                page = (output / path / "index.html").read_text()
                require(SITE + "/" + path in locations and 'data-month-count="' in page
                        and 'data-month-seconds="' in page, "MISSING_MONTH_PAGE:" + path)
                require(f'data-month-count="{months[slug][target]["count"]}"' in page,
                        "MONTH_PAGE_COUNT:" + path)
                require(f'data-month-seconds="{months[slug][target]["seconds"]:.6f}"' in page,
                        "MONTH_PAGE_SECONDS:" + path)
                require(f'rel="canonical" href="{SITE}/{path}"' in page,
                        "MONTH_PAGE_CANONICAL:" + path)
                require(page.count('<tr><th scope="row"><time datetime=') ==
                        len(builder.month_dates(target)), "MONTH_PAGE_DAYS:" + path)
        report["built_sitemap_urls"] = len(locations)
        report["new_month_pages_verified"] = 46
        report["build_pass"] = True
        (proof / "candidate-manifest.json").write_bytes((output / MANIFEST).read_bytes())
        (proof / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("SEO_MONTHLY", report["decision"], report["reason"], target,
          "months", report["verified_full_months"], "pages", report.get("new_month_pages_verified", 0))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--proof", type=Path, required=True)
    parser.add_argument("--as-of", type=datetime.fromisoformat)
    args = parser.parse_args()
    prepare(args.source.resolve(), args.proof.resolve(),
            args.as_of.date() if args.as_of else datetime.now(KYIV).date())


if __name__ == "__main__":
    main()
