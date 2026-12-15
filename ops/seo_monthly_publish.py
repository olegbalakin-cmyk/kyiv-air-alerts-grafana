#!/usr/bin/env python3
"""Owner-approved monthly addition of exactly one completed month; default read-only."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse
import concurrent.futures
import seo_monthly_archive as m

PIN = Path(__file__).with_name("seo_monthly_frontend_pin.json")
PUBLISH_ASSETS = ["app.js", "styles.css", "kpi-range.js", "features.json",
    "chart-share.js", "weekday-distribution.js", "weekday-ui.js", "weekday-dayparts.json",
    "active-23-provisional.js", "active-23-chart-overlay.js", "brand-mark.svg",
    "brand-horizontal-uk-dark.svg", "brand-horizontal-en-dark.svg",
    "favicon.svg", "favicon-32.png", "googlee4178c8bc4038601.html",
    "ask-inline.css", "ask-inline.mjs", "ask-inline-core.mjs",
    "ask-inline-calendar.mjs", "ask-inline-config.json"]
GENERATED_ASSETS = [m.MANIFEST, m.INDEX, "sitemap.xml", "robots.txt",
    "stats/air-alerts-monthly.csv", "stats/air-alerts-daily.csv", "data.json"]
DEPLOY_HOST = "https://{}--ukraine-air-alerts.netlify.app"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_pins(source):
    pin = json.loads(PIN.read_text())
    m.require(pin["schema"] == "seo-monthly-approved-frontend-v1", "BAD_FRONTEND_PIN")
    expected = {m.PREFIX + "/pages-preview/" + a for a in PUBLISH_ASSETS + ["index.html"]}
    expected |= {m.PREFIX + "/scripts/" + a for a in (
        "build_bilingual_html.py", "build_historical_static_archive.py",
        "export_verified_neon_historical_kpi.py", "one_shot_locked_netlify_deploy.py",
        "verify_ask_data_release.py")}
    expected.add("netlify.toml")
    m.require(set(pin["blobs"]) == expected, "FRONTEND_PIN_SCOPE")
    for path, expected in pin["blobs"].items():
        file = source / path
        m.require(file.is_file() and not file.is_symlink() and m.blob(file.read_bytes()) == expected,
                  "UNAPPROVED_FRONTEND_DRIFT:" + path)
    return pin


def promotion_gate(report, now):
    """No historical revisions, backlog catch-up or partial releases auto-promoted."""
    if report["decision"] == "NO_CHANGE":
        return "NO_CHANGE"
    if report["decision"] != "READY":
        return "BLOCKED:" + report["reason"]
    today = now.astimezone(m.KYIV).date()
    if not 3 <= today.day <= 10 or report["target_month"] != m.month_before(today):
        return "BLOCKED:OUTSIDE_MONTH_WINDOW"
    stamp = datetime.fromisoformat(report["generation"])
    if stamp.utcoffset() is None or not timedelta(0) <= now - stamp <= timedelta(hours=48):
        return "BLOCKED:STALE_OR_FUTURE_SOURCE"
    if report.get("revised_prior_months"):
        return "BLOCKED:HISTORICAL_REVISION_REVIEW"
    if report["verified_full_months"] != report.get("published_full_months", -100) + 23:
        return "BLOCKED:NOT_EXACTLY_ONE_NEW_MONTH"
    if (report.get("missing_target_cities") or len(report.get("target_city_totals", {})) != 23
        or report.get("build_pass") is not True or report.get("new_month_pages_verified") != 46
        or not re.fullmatch(r"[a-f0-9]{64}", report.get("published_manifest_sha256", ""))
        or not re.fullmatch(r"[a-f0-9]{40}", report.get("published_source_git_blob", ""))
        or not re.fullmatch(r"[a-f0-9]{40}", report.get("candidate_git_blob", ""))):
        return "BLOCKED:INCOMPLETE_PROOF"
    return "AUTO_READY"


def authorized(event, ref, attempt, flag, decision):
    return (event == "schedule" and ref == "refs/heads/main" and attempt == "1"
            and flag == "true" and decision == "AUTO_READY")


def write_report(proof, report, decision):
    report["auto_promotion_decision"] = decision
    (proof / "promotion.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("SEO_MONTHLY_AUTO", decision, report["target_month"])


class SemanticHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens = []
        self.rum = 0
        self.skip = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script" and attributes.get("id") == "netlify-rum-container":
            u = urlparse(attributes.get("src", ""))
            m.require(u.path == "/.netlify/scripts/rum" and not u.scheme and not u.netloc,
                      "UNKNOWN_RUM_SCRIPT")
            self.rum += 1
            m.require(self.rum == 1, "MULTIPLE_RUM_SCRIPTS")
            self.skip = True
            return
        m.require(not self.skip, "INVALID_RUM_TAG")
        self.tokens.append(("start", tag, sorted(attrs)))

    def handle_endtag(self, tag):
        if self.skip:
            m.require(tag == "script", "INVALID_RUM_END")
            self.skip = False
        else:
            self.tokens.append(("end", tag))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        if self.skip:
            m.require(not data.strip(), "UNEXPECTED_RUM_CONTENT")
        elif data.strip():
            self.tokens.append(("text", data.strip().replace("\r\n", "\n")))

    def handle_decl(self, decl):
        self.tokens.append(("decl", decl))


def semantic(raw):
    parser = SemanticHTML()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    m.require(not parser.skip, "UNCLOSED_RUM")
    return parser.tokens


def public_get(host, asset):
    return m.fetch(host + "/" + asset, 64 * 1024 * 1024)


def verify_frontend(output, host):
    for asset in PUBLISH_ASSETS:
        m.require(public_get(host, asset) == (output / asset).read_bytes(),
                  "PUBLISHED_FRONTEND_DRIFT:" + asset)
    for route in ("", "en/"):
        m.require(semantic(public_get(host, route)) == semantic((output / route / "index.html").read_bytes()),
                  "PUBLISHED_FRONTEND_HTML_DRIFT:" + route)


def verify_bundle(source, proof, report):
    output = source / "_site"
    raw = (output / m.INDEX).read_bytes()
    manifest = json.loads((output / m.MANIFEST).read_bytes())
    m.require(raw == (proof / m.INDEX).read_bytes()
              and m.blob(raw) == report["candidate_git_blob"]
              and manifest["source_git_blob"] == m.blob(raw)
              and manifest["source_sha256"] == digest(raw)
              and manifest["verified_full_months"] == report["verified_full_months"]
              and manifest["cities"] == 23
              and manifest["month_pages_both_languages"] == report["verified_full_months"] * 2
              and manifest["open_data_pages_both_languages"] == 2,
              "CANDIDATE_GENERATION_DRIFT")
    dashboard = (source / m.PREFIX / "data/dashboard_data.json").read_bytes()
    m.require(m.blob(dashboard) == report["dashboard_git_blob"] and
              (output / "data.json").read_bytes() == dashboard, "CANDIDATE_DASHBOARD_DRIFT")
    for asset in PUBLISH_ASSETS:
        m.require((output / asset).read_bytes() == (source / m.PREFIX / "pages-preview" / asset).read_bytes(),
                  "BUILT_FRONTEND_ASSET_DRIFT:" + asset)
    return output


def verify_live(output, report):
    assets = PUBLISH_ASSETS + GENERATED_ASSETS
    for asset in assets:
        m.require(public_get(m.SITE, asset) == (output / asset).read_bytes(),
                  "POST_PUBLISH_ASSET_DRIFT:" + asset)
    routes = ["", "en/", "stats/open-data/", "en/stats/open-data/"]
    for city in report["target_city_totals"]:
        for locale in ("", "en/"):
            routes.append(f'{locale}stats/{city}/{report["target_month"]}/')
    def check(route):
        raw = public_get(m.SITE, route)
        m.require(semantic(raw) == semantic((output / route / "index.html").read_bytes()),
                  "POST_PUBLISH_HTML_DRIFT:" + route)
        return route
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        checked = list(pool.map(check, routes))
    m.require(len(checked) == 50, "POST_PUBLISH_PAGE_SCOPE")
    return {"assets": len(assets), "pages": len(checked), "month_pages": 46, "status": "PASS"}


def publish(source, proof, now):
    report = json.loads((proof / "promotion.json").read_text())
    decision = promotion_gate(report, now)
    m.require(authorized(os.environ.get("GITHUB_EVENT_NAME"), os.environ.get("GITHUB_REF"),
                         os.environ.get("GITHUB_RUN_ATTEMPT"), os.environ.get("SEO_MONTHLY_AUTO_PUBLISH"),
                         decision), "AUTO_PUBLISH_NOT_AUTHORIZED")
    verify_pins(source)
    token = os.environ.get("NETLIFY_AUTH_TOKEN", "")
    m.require(bool(token), "NETLIFY_AUTH_TOKEN_MISSING")
    output = verify_bundle(source, proof, report)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    m.require(head == report["site_prod_commit"], "CHECKOUT_DRIFT")
    remote = subprocess.check_output(["git", "ls-remote", "origin", "refs/heads/site-prod"], cwd=source, text=True).split()
    m.require(len(remote) == 2 and remote[0] == head, "SITE_PROD_ADVANCED_RETRY_NEXT_CHECK")
    publisher = m.load_module(source / m.PREFIX / "scripts/one_shot_locked_netlify_deploy.py", "monthly_publisher")
    previous = publisher.current_id(token)
    m.require(publisher.verify_published_locked(token, previous), "BASELINE_NOT_LOCKED")
    immutable = DEPLOY_HOST.format(previous)
    # Verify both the public URL and actual current immutable deployment before
    # taking any action. A stale public response can never authorize a repeat.
    for host in (m.SITE, immutable):
        manifest_raw = public_get(host, m.MANIFEST)
        index_raw = public_get(host, m.INDEX)
        m.require(digest(manifest_raw) == report["published_manifest_sha256"] and
                  m.blob(index_raw) == report["published_source_git_blob"] and
                  json.loads(manifest_raw)["source_git_blob"] == m.blob(index_raw),
                  "PUBLISHED_BASELINE_ADVANCED_OR_UNBOUND")
    verify_frontend(output, m.SITE)
    m.require(publisher.verify_published_locked(token, previous), "BASELINE_CHANGED_BEFORE_RELEASE")
    # Ensure the existing guarded publisher cannot unlock a different baseline
    # if an external manual release races with this final check.
    original_request = publisher.request
    def bound_request(tok, path, method="GET"):
        if method == "POST" and path.endswith("/unlock"):
            m.require(path == "/deploys/" + previous + "/unlock" and
                      publisher.verify_published_locked(tok, previous), "UNLOCK_BASELINE_CHANGED")
        return original_request(tok, path, method)
    publisher.request = bound_request
    receipt = proof / "netlify-production-deploy.json"
    old_cwd = Path.cwd()
    try:
        os.chdir(source)
        deployed = publisher.release(subprocess.run, token, receipt)
    finally:
        os.chdir(old_cwd)
    # Publication receipt exists even if a later read-only check fails.
    m.require(publisher.verify_published_locked(token, deployed), "POST_PUBLISH_LOCK")
    live = verify_live(output, report)
    live["deploy_id"] = deployed
    (proof / "live-verification.json").write_text(json.dumps(live, indent=2) + "\n")
    print("SEO_MONTHLY_LIVE_PASS", json.dumps(live, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "publish"])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--proof", type=Path, required=True)
    args = parser.parse_args()
    source, proof = args.source.resolve(), args.proof.resolve()
    now = datetime.now(timezone.utc)
    if args.mode == "publish":
        publish(source, proof, now)
        return
    verify_pins(source)
    report = m.prepare(source, proof, now.astimezone(m.KYIV).date())
    decision = promotion_gate(report, now)
    if decision == "AUTO_READY":
        verify_bundle(source, proof, report)
    write_report(proof, report, decision)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write("decision=" + decision.split(":")[0] + "\n")
    m.require(not decision.startswith("BLOCKED"), decision)


if __name__ == "__main__":
    main()
