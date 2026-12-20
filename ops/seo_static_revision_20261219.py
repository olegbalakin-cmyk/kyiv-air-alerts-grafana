#!/usr/bin/env python3
"""Single owner-approved revision of the already published historical archive.

No changes to the normal monthly auto-promotion policy, sources, Neon, Git
publication or Worker. Fail closed on any out-of-scope revision/deploy drift.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import tomllib
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET

import seo_monthly_archive as m
import seo_monthly_publish as p

BASE_DEPLOY = "6b253cb9efd978af1b4d3d60"
BASE_BLOB = "fc2951c35000f70858361a25236fd5904f6d42c5"
SOURCE_COMMIT = "0d94a2535d3713da974144ea630127499795cf8f"
TARGET = "2026-11"
EXPECTED_MONTHS = 415
EXPECTED_URLS = 984
BRANCH = "refs/heads/release/seo-static-revision-20261219"
# Independent 23-city corrected totals from immutable PR #312 proof.json,
# 306e3bc950f0236be791625c797c6be5a7b9f738. Hours rounded to 6 decimal places.
WITNESSES_HOURS = {
    "cherkasy": (230, 232.055923),
    "chernihiv": (197, 567.553835),
    "chernivtsi": (21, 23.943313),
    "dnipro": (425, 345.863099),
    "ivano_frankivsk": (23, 25.330610),
    "kharkiv": (305, 389.261541),
    "kherson": (110, 58.248894),
    "khmelnytskyi": (106, 90.146358),
    "kropyvnytskyi": (255, 257.601001),
    "kyiv": (192, 138.190278),
    "lutsk": (54, 38.762134),
    "lviv": (18, 17.838308),
    "mykolaiv": (389, 268.760000),
    "odesa": (216, 90.337429),
    "poltava": (273, 380.158453),
    "rivne": (97, 92.314044),
    "sevastopol": (35, 18.215556),
    "sumy": (245, 472.835256),
    "ternopil": (27, 31.885885),
    "uzhhorod": (5, 6.065644),
    "vinnytsia": (182, 138.859874),
    "zaporizhzhia": (192, 589.779422),
    "zhytomyr": (174, 172.991110),
}
EXPECTED_REVISED_CITIES = {"cherkasy", "chernihiv", "chernivtsi", "dnipro", "kharkiv", "kherson", "kropyvnytskyi", "lutsk", "lviv", "mykolaiv", "odesa", "ternopil", "uzhhorod", "vinnytsia", "zhytomyr"}


def head(source):
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()


def require_fresh(index):
    stamp = datetime.fromisoformat(index["meta"]["generated_at"])
    m.require(stamp.utcoffset() is not None, "SOURCE_TIMEZONE")
    m.require(timedelta(0) <= datetime.now(timezone.utc) - stamp <= timedelta(hours=48),
              "SOURCE_STALE_OR_FUTURE")


def check_baseline(report, host):
    manifest = p.public_get(host, m.MANIFEST)
    raw = p.public_get(host, m.INDEX)
    m.require(p.digest(manifest) == report["published_manifest_sha256"] and
              m.blob(raw) == BASE_BLOB and json.loads(manifest)["source_git_blob"] == BASE_BLOB,
              "BASELINE_ADVANCED_OR_UNBOUND")


def prepare(source, proof):
    proof.mkdir(parents=True, exist_ok=True)
    m.require(head(source) == SOURCE_COMMIT, "SOURCE_COMMIT_DRIFT")
    pin = p.verify_pins(source)
    m.require(pin["approved_deploy"] == BASE_DEPLOY, "APPROVED_DEPLOY_DRIFT")
    scripts = source / m.PREFIX / "scripts"
    exporter = m.load_module(scripts / "export_verified_neon_historical_kpi.py", "revision_export")
    builder = m.load_module(scripts / "build_historical_static_archive.py", "revision_builder")
    dashboard_path = source / m.PREFIX / "data/dashboard_data.json"
    dashboard_raw = dashboard_path.read_bytes()
    dashboard = json.loads(dashboard_raw)
    index = exporter.verified_index(dashboard)
    authority = dashboard["meta"]["publication_authority"]
    m.require(authority.get("publication_allowed") is True
              and authority.get("scope") == "PRODUCTION_NEON_GIT_RELEASE"
              and authority.get("delivery") == "site-prod-git"
              and authority.get("source_fallback") is False
              and authority.get("release_manifest_sha256") == index["meta"]["release_manifest_sha256"],
              "UNBOUND_PRODUCTION_GENERATION")
    require_fresh(index)
    data = builder.verified_series(index)
    manifest_raw, previous_raw, prior = m.published_baseline(builder)
    m.require(m.blob(previous_raw) == BASE_BLOB, "BASELINE_INDEX_DRIFT")
    previous_manifest = json.loads(manifest_raw)
    m.require(previous_manifest["verified_full_months"] == EXPECTED_MONTHS
              and previous_manifest["sitemap_url_count"] == EXPECTED_URLS, "BASELINE_COVERAGE_DRIFT")
    old, new = m.by_month(prior), m.by_month(data)
    m.require(set(old) == set(new) and len(new) == 23, "CITY_MEMBERSHIP_DRIFT")
    revisions = []
    for city, months in new.items():
        m.require(data[city]["type"] == prior[city]["type"] and set(months) == set(old[city])
                  and TARGET in months, "CITY_SCOPE_OR_MONTH_COVERAGE_DRIFT:" + city)
        dashboard_months = {row["month"]: row for row in dashboard["cities"][city]["monthly"]}
        for ym, record in months.items():
            ref = dashboard_months.get(ym, {})
            m.require(not ref.get("is_partial_period") and record["count"] == ref.get("alerts_started")
                      and math.isclose(record["seconds"], ref.get("total_alert_duration_seconds", -1),
                                       rel_tol=0, abs_tol=.01), "DASHBOARD_PARITY:" + city + ":" + ym)
            before = old[city][ym]
            if record != before:
                revisions.append({"city": city, "month": ym, "previous_count": before["count"],
                                  "count": record["count"], "previous_seconds": before["seconds"],
                                  "seconds": record["seconds"]})
    (proof / "revision-diff.json").write_text(json.dumps(revisions, indent=2, sort_keys=True) + "\n")
    m.require(len(revisions) == len(EXPECTED_REVISED_CITIES) and
              {r["city"] for r in revisions} == EXPECTED_REVISED_CITIES and
              all(r["month"] == TARGET for r in revisions),
              "UNAPPROVED_REVISION_SCOPE")
    witnesses = []
    for city, (count, hours) in WITNESSES_HOURS.items():
        record = new[city][TARGET]
        witnesses.append({"city": city, "expected_count": count, "actual_count": record["count"],
                          "expected_seconds": hours * 3600, "actual_seconds": record["seconds"],
                          "match": record["count"] == count and abs(record["seconds"] - hours * 3600) <= .01})
    (proof / "correction-witnesses.json").write_text(json.dumps(witnesses, indent=2, sort_keys=True) + "\n")
    m.require(len(witnesses) == 23 and all(r["match"] for r in witnesses),
              "EXACT_CORRECTION_WITNESS_MISMATCH:" + ",".join(r["city"] for r in witnesses if not r["match"]))
    raw = (json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    report = {"schema": "owner-approved-static-archive-revision-v1",
              "target_month": TARGET, "site_prod_commit": SOURCE_COMMIT,
              "generation": index["meta"]["generated_at"],
              "release_manifest_sha256": index["meta"]["release_manifest_sha256"],
              "dashboard_git_blob": m.blob(dashboard_raw),
              "candidate_git_blob": m.blob(raw),
              "published_manifest_sha256": p.digest(manifest_raw),
              "published_source_git_blob": BASE_BLOB,
              "verified_full_months": index["meta"]["verified_full_metric_months"],
              "target_city_totals": {s: {"alerts_started": rows[TARGET]["count"],
                                          "seconds": rows[TARGET]["seconds"]} for s, rows in new.items()},
              "revision_count": len(revisions), "old_deploy": BASE_DEPLOY, "build_pass": False}
    (proof / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (proof / "published-manifest.json").write_bytes(manifest_raw)
    (proof / m.INDEX).write_bytes(raw)
    (source / m.INDEX).write_bytes(raw)
    recipe = tomllib.loads((source / "netlify.toml").read_text())["build"]
    m.require(recipe["publish"] == "_site", "UNEXPECTED_PUBLISH_DIR")
    subprocess.run(["python3", "-m", "unittest", "discover", "-s", "tests",
                    "-p", "test_seo_*archive*.py", "-v"], cwd=source, check=True)
    subprocess.run(["bash", "-e", "-o", "pipefail", "-c", recipe["command"]], cwd=source, check=True)
    output = p.verify_bundle(source, proof, report)
    manifest = json.loads((output / m.MANIFEST).read_bytes())
    m.require(manifest["verified_full_months"] == EXPECTED_MONTHS
              and manifest["sitemap_url_count"] == EXPECTED_URLS
              and manifest["city_pages_both_languages"] == 46, "ARCHIVE_INVENTORY_DRIFT")
    routes = {n.text for n in ET.parse(output / "sitemap.xml").findall(
        ".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    prior_routes = {n.text for n in ET.fromstring(m.fetch(m.SITE + "/sitemap.xml", 2 * 1024 * 1024)).findall(
        ".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    m.require(routes == prior_routes and len(routes) == EXPECTED_URLS, "SITEMAP_ROUTE_INVENTORY_DRIFT")
    for city, months in new.items():
        for locale in ("", "en/"):
            city_route = f"{locale}stats/{city}/"
            city_page = (output / city_route / "index.html").read_text()
            m.require(city_page.count('data-city-month="') == len(months)
                      and f'rel="canonical" href="{m.SITE}/{city_route}"' in city_page,
                      "CITY_PAGE_COVERAGE:" + city_route)
            for ym, rec in months.items():
                route = city_route + ym + "/"
                page = (output / route / "index.html").read_text()
                m.require(m.SITE + "/" + route in routes
                          and f'data-month-count="{rec["count"]}"' in page
                          and f'data-month-seconds="{rec["seconds"]:.6f}"' in page
                          and f'rel="canonical" href="{m.SITE}/{route}"' in page
                          and page.count('<tr><th scope="row"><time datetime=') == len(builder.month_dates(ym)),
                          "MONTH_PAGE_PARITY:" + route)
    # Verify both the real published alias and the immutable prior deploy before
    # accepting the build. Frontend assets and bilingual dashboard HTML must
    # be semantically unchanged.
    for host in (m.SITE, p.DEPLOY_HOST.format(BASE_DEPLOY)):
        check_baseline(report, host)
    p.verify_frontend(output, m.SITE)
    report.update(build_pass=True, city_pages_verified=46, month_pages_verified=830,
                  sitemap_urls=EXPECTED_URLS, frontends_unchanged=True)
    (proof / "candidate-manifest.json").write_bytes((output / m.MANIFEST).read_bytes())
    (proof / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("STATIC_REVISION_PREFLIGHT_PASS", json.dumps(report, sort_keys=True))


def publish(source, proof):
    m.require(os.environ.get("GITHUB_REF") == BRANCH
              and os.environ.get("GITHUB_EVENT_NAME") == "push"
              and os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "ONE_SHOT_RELEASE_NOT_AUTHORIZED")
    report = json.loads((proof / "report.json").read_text())
    m.require(report["build_pass"] and report["city_pages_verified"] == 46
              and report["month_pages_verified"] == 830 and report["sitemap_urls"] == EXPECTED_URLS,
              "PREFLIGHT_INCOMPLETE")
    p.verify_pins(source)
    output = p.verify_bundle(source, proof, report)
    require_fresh(json.loads((proof / m.INDEX).read_bytes()))
    m.require(head(source) == SOURCE_COMMIT, "CHECKOUT_DRIFT")
    remote = subprocess.check_output(["git", "ls-remote", "origin", "refs/heads/site-prod"],
                                     cwd=source, text=True).split()
    m.require(len(remote) == 2 and remote[0] == SOURCE_COMMIT, "SITE_PROD_ADVANCED_RETRY_WITH_NEW_PROOF")
    token = os.environ.get("NETLIFY_AUTH_TOKEN", "")
    m.require(bool(token), "NETLIFY_AUTH_TOKEN_MISSING")
    publisher = m.load_module(source / m.PREFIX / "scripts/one_shot_locked_netlify_deploy.py",
                              "revision_publisher")
    m.require(publisher.verify_published_locked(token, BASE_DEPLOY), "BASELINE_NOT_PUBLISHED_LOCKED")
    for host in (m.SITE, p.DEPLOY_HOST.format(BASE_DEPLOY)):
        check_baseline(report, host)
    p.verify_frontend(output, m.SITE)
    original_request = publisher.request
    def bound_request(tok, path, method="GET"):
        if method == "POST" and path.endswith("/unlock"):
            m.require(path == "/deploys/" + BASE_DEPLOY + "/unlock" and
                      publisher.verify_published_locked(tok, BASE_DEPLOY), "UNLOCK_BASELINE_CHANGED")
        return original_request(tok, path, method)
    publisher.request = bound_request
    old_cwd = Path.cwd()
    try:
        os.chdir(source)
        deployed = publisher.release(subprocess.run, token, proof / "netlify-production-deploy.json")
    finally:
        os.chdir(old_cwd)
    m.require(publisher.verify_published_locked(token, deployed), "POST_PUBLISH_LOCK")
    live = p.verify_live(output, report)
    def city_check(route):
        m.require(p.semantic(p.public_get(m.SITE, route)) == p.semantic((output / route / "index.html").read_bytes()),
                  "POST_PUBLISH_CITY_HTML_DRIFT:" + route)
        return route
    with ThreadPoolExecutor(max_workers=4) as pool:
        checked = list(pool.map(city_check, [f"{loc}stats/{city}/" for city in report["target_city_totals"]
                                            for loc in ("", "en/")]))
    m.require(len(checked) == 46, "POST_PUBLISH_CITY_SCOPE")
    live.update(deploy_id=deployed, city_pages=len(checked), locked=True, source_git_blob=report["candidate_git_blob"])
    (proof / "live-verification.json").write_text(json.dumps(live, indent=2, sort_keys=True) + "\n")
    print("STATIC_REVISION_LIVE_PASS", json.dumps(live, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "publish"])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--proof", type=Path, required=True)
    args = parser.parse_args()
    globals()[args.mode](args.source.resolve(), args.proof.resolve())
