#!/usr/bin/env python3
"""Build two SEO entrypoints from the single Ukrainian dashboard HTML template.

The dashboard's JavaScript, data, and static assets remain shared. This script
only localizes English document metadata and the pre-JS language/brand state.
"""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import re

SITE_URL = "https://ukraine-air-alerts.netlify.app/"
EN_URL = SITE_URL + "en/"

ENGLISH = {
    "title": "Air alerts in Ukrainian cities — charts and comparisons",
    "description": (
        "Air-alert statistics for Kyiv and Ukrainian regional centres: alert counts, "
        "hours under alert, average duration, city comparisons and deaths from aerial attacks."
    ),
    "og_site_name": "Air alerts — Ukrainian cities",
    "og_title": "Air-alert statistics in Ukrainian cities",
    "image_alt": "Illustrated chart of air-alert statistics",
}


def one_replace(text: str, before: str, after: str) -> str:
    count = text.count(before)
    if count != 1:
        raise ValueError(f"Expected exactly one occurrence of {before!r}, found {count}")
    return text.replace(before, after, 1)


def replace_meta(text: str, kind: str, key: str, value: str) -> str:
    tag_re = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
    selector = re.compile(rf'\b{re.escape(kind)}="{re.escape(key)}"')
    matching = [tag for tag in tag_re.findall(text) if selector.search(tag)]
    if len(matching) != 1:
        raise ValueError(f"Expected one {kind}={key} meta tag; found {len(matching)}")
    tag = matching[0]
    content = re.compile(r'(\bcontent=")[^"]*(")')
    if not content.search(tag):
        raise ValueError(f"Missing content attribute for {kind}={key}")
    updated = content.sub(
        lambda match: match.group(1) + escape(value, quote=True) + match.group(2),
        tag,
        count=1,
    )
    return one_replace(text, tag, updated)


def replace_link(text: str, rel: str, href: str) -> str:
    tags = re.findall(r"<link\b[^>]*>", text, flags=re.IGNORECASE)
    matching = [tag for tag in tags if f'rel="{rel}"' in tag]
    if len(matching) != 1:
        raise ValueError(f"Expected one link with rel={rel}")
    tag = matching[0]
    updated, count = re.subn(
        r'(\bhref=")[^"]*(")',
        lambda match: match.group(1) + escape(href, quote=True) + match.group(2),
        tag,
        count=1,
    )
    if count != 1:
        raise ValueError(f"Missing href in rel={rel}")
    return one_replace(text, tag, updated)


def build_pages(template: str) -> tuple[str, str]:
    # Fail closed if the source or generator starts managing duplicate locale tags.
    if "hreflang=" in template or '<base href=' in template:
        raise ValueError("Template must not contain generated hreflang/base tags")
    if '<html lang="uk">' not in template or '<head>' not in template:
        raise ValueError("Expected the Ukrainian source document")
    if template.count("</head>") != 1:
        raise ValueError("Expected one head closing tag")
    if 'href="' + SITE_URL + '"' not in template:
        raise ValueError("Unexpected Ukrainian canonical URL")

    alternates = (
        '  <link rel="alternate" hreflang="uk" href="' + SITE_URL + '">\n'
        '  <link rel="alternate" hreflang="en" href="' + EN_URL + '">\n'
        '  <link rel="alternate" hreflang="x-default" href="' + SITE_URL + '">'
    )
    uk = one_replace(template, "</head>", alternates + "\n</head>")
    en = one_replace(uk, '<html lang="uk">', '<html lang="en">')
    # All existing script, CSS, image and fetch URLs are relative to the
    # document base. EN serves from /en/, but assets remain ONLY at the root.
    en = one_replace(en, "<head>", '<head>\n  <base href="/">')
    en = replace_link(en, "canonical", EN_URL)
    en = replace_meta(en, "name", "description", ENGLISH["description"])
    en = replace_meta(en, "property", "og:locale", "en_US")
    en = replace_meta(en, "property", "og:site_name", ENGLISH["og_site_name"])
    en = replace_meta(en, "property", "og:title", ENGLISH["og_title"])
    en = replace_meta(en, "property", "og:description", ENGLISH["description"])
    en = replace_meta(en, "property", "og:url", EN_URL)
    en = replace_meta(en, "property", "og:image:alt", ENGLISH["image_alt"])
    en = replace_meta(en, "name", "twitter:title", ENGLISH["og_title"])
    en = replace_meta(en, "name", "twitter:description", ENGLISH["description"])
    en = replace_meta(en, "name", "twitter:image:alt", ENGLISH["image_alt"])
    en, title_count = re.subn(
        r"<title>[^<]*</title>",
        "<title>" + escape(ENGLISH["title"]) + "</title>",
        en,
        count=1,
    )
    if title_count != 1:
        raise ValueError("Expected exactly one HTML title")
    en = one_replace(
        en,
        'src="brand-horizontal-uk-dark.svg?v=20261019-logo12-1"',
        'src="brand-horizontal-en-dark.svg?v=20261019-logo12-1"',
    )
    en = one_replace(
        en,
        '<button id="langUk" class="language-button" type="button" aria-pressed="true">',
        '<button id="langUk" class="language-button" type="button" aria-pressed="false">',
    )
    en = one_replace(
        en,
        '<button id="langEn" class="language-button" type="button" aria-pressed="false">',
        '<button id="langEn" class="language-button" type="button" aria-pressed="true">',
    )

    # Keep footer archive link outside the two spans rewritten by app.js.
    en = one_replace(en,
        '<a id="staticStatsFooterLink" href="/stats/" class="footer-stats-link">Статистика у таблицях</a>',
        '<a id="staticStatsFooterLink" href="/en/stats/" class="footer-stats-link">Data tables</a>')

    # Ask Data panel is localized before JS runs, using the accepted bilingual markup.
    if 'id="askInline"' in template:
        en = one_replace(en, '<section id="askInline" class="panel" aria-labelledby="askInlineTitle">\n<div class="ask-inline-head"><h2 id="askInlineTitle">Запитати дані</h2><p class="ask-inline-intro">Запитуйте про історію тривог у 23 містах України.</p></div>\n<form id="askInlineForm"><label for="askInlineQuestion" class="visually-hidden">Ваше запитання про тривоги…</label><input id="askInlineQuestion" aria-describedby="askInlinePrivacy" type="text" required minlength="3" maxlength="500" autocomplete="off" placeholder="Ваше запитання про тривоги…"><button type="submit" class="tour-primary" id="askInlineSubmit">Запитати</button></form>\n<div id="askInlineChallenge" hidden></div>\n<div class="ask-inline-examples"><span>Наприклад:</span><button class="ask-example" type="button">Скільки повітряних тривог почалося в Києві у жовтні 2026 року?</button><button class="ask-example" type="button">Коли у Києві востаннє був день без тривог?</button></div><p class="ask-inline-privacy" id="askInlinePrivacy">Запитання можна ставити різними мовами; відповідь — мовою сайту. ШІ розпізнає запит, показники розраховуються за даними сайту. Запитання та відповіді зберігаємо 90 днів для покращення сервісу (щоденне очищення). Не вводьте персональні дані.</p><p id="askInlineStatus" class="ask-inline-status" role="status" aria-live="polite"></p>\n<div id="askInlineResult" class="ask-inline-result" hidden><div class="ask-inline-result-head"><h3>Відповідь</h3><button type="button" class="ghost-button" id="askInlineCopy" disabled>Скопіювати</button></div><p id="askInlineAnswer" class="ask-inline-text" role="status" aria-live="polite" aria-atomic="true"></p><p id="askInlineSource" class="source-note"></p><details><summary>Як сформовано відповідь</summary><p>ШІ визначає місто, період та показник. Розрахунок виконується за історичними даними: лише завершені доби. Це не сервіс оперативних сповіщень. Не вводьте персональні дані.</p></details></div>\n</section>', '<section id="askInline" class="panel" aria-labelledby="askInlineTitle">\n<div class="ask-inline-head"><h2 id="askInlineTitle">Ask the data</h2><p class="ask-inline-intro">Ask about historical air raid alerts in 23 Ukrainian cities.</p></div>\n<form id="askInlineForm"><label for="askInlineQuestion" class="visually-hidden">Your question about alerts…</label><input id="askInlineQuestion" aria-describedby="askInlinePrivacy" type="text" required minlength="3" maxlength="500" autocomplete="off" placeholder="Your question about alerts…"><button type="submit" class="tour-primary" id="askInlineSubmit">Ask</button></form>\n<div id="askInlineChallenge" hidden></div>\n<div class="ask-inline-examples"><span>For example:</span><button class="ask-example" type="button">How many alerts began in Odesa in September 2026?</button><button class="ask-example" type="button">When was the last completely alert-free weekend in Kyiv?</button></div><p class="ask-inline-privacy" id="askInlinePrivacy">You can ask questions in different languages; answers use the site language. AI interprets questions; figures are calculated from site data. We retain questions and answers for 90 days to improve the service (daily cleanup). Do not enter personal information.</p><p id="askInlineStatus" class="ask-inline-status" role="status" aria-live="polite"></p>\n<div id="askInlineResult" class="ask-inline-result" hidden><div class="ask-inline-result-head"><h3>Answer</h3><button type="button" class="ghost-button" id="askInlineCopy" disabled>Copy</button></div><p id="askInlineAnswer" class="ask-inline-text" role="status" aria-live="polite" aria-atomic="true"></p><p id="askInlineSource" class="source-note"></p><details><summary>How the answer was calculated</summary><p>AI identifies the city, dates and metric. Calculations use historical data for completed calendar days only. This is not a real-time alert service. Do not enter personal information.</p></details></div>\n</section>')

    # Both pages still refer to one shared application, not copied frontends.
    if en.count('src="app.js?') != 1 or en.count('href="styles.css?') != 1:
        raise ValueError("Unexpected shared asset references")
    return seo(uk,0), seo(en,1)


import json
version="20261218-episode-records1"
descs=['Статистика повітряних тривог у 23 містах України. Порівнюйте кількість і тривалість тривог за днями, тижнями, місяцями та роками.', 'Explore air alert statistics for 23 Ukrainian cities. Compare alert counts and time under alert by day, week, month and year.']
base='https://ukraine-air-alerts.netlify.app/'
def seo(s,i):
 lang=['uk','en'][i];url=base+('en/' if i else '')
 s=s.replace('20261215-clarification1',version).replace('app.js?v=20261215-ask-live1','app.js?v='+version)
 assert 'noindex,nofollow' not in s and len(descs[i])<=155
 for tag in ['name="description"','property="og:description"','name="twitter:description"']:
  s,n=re.subn('(<meta '+tag+' content=")[^"]*"',lambda m:m[1]+descs[i]+'"',s);assert n==1
 name=['Повітряні тривоги','Air alerts'][i]
 s,n=re.subn(r'(<img id="headerBrandLogo" [^>]+) alt=""([^>]+) aria-hidden="true">\s*<h1 [^>]+>[^<]+</h1>',lambda m:'<h1 style="margin:0">'+m[1]+' alt="'+name+'"'+m[2]+'></h1>',s);assert n==1
 web={'@type':'WebSite','@id':base+'#website','url':base,'name':'Повітряні тривоги','alternateName':'Air alerts','inLanguage':['uk','en']}
 data={'@type':'Dataset','@id':base+'#alerts','url':url,'isPartOf':{'@id':web['@id']},'name':re.search('property="og:title" content="([^"]+)',s)[1],'description':descs[i],'inLanguage':lang,'spatialCoverage':{'@type':'Country','name':['Україна','Ukraine'][i]},'variableMeasured':[['Кількість початків тривог','Час під тривогою'],['Alert starts','Time under alert']][i]}
 schema=json.dumps({'@context':'https://schema.org','@graph':[web,data]},ensure_ascii=False)
 s=s.replace('</head>','<script type="application/ld+json">'+schema+'</script>\n</head>')
 assert 'charset="utf-8"' in s and version in s and '�' not in s
 return s

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    uk, en = build_pages(args.source.read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "en").mkdir(parents=True, exist_ok=True)
    (args.output_dir / "index.html").write_text(uk, encoding="utf-8")
    (args.output_dir / "en" / "index.html").write_text(en, encoding="utf-8")
    print("BILINGUAL_STATIC_HTML_PASS: / + /en/; shared assets and data unchanged")


if __name__ == "__main__":
    main()
