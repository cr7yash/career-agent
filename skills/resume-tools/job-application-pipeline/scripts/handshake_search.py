#!/usr/bin/env python3
"""Bulk-read Handshake job search results from the user's logged-in browser tab (JOB_BROWSER, default Brave).

Prereq: <browser> > View > Developer > Allow JavaScript from Apple Events (checked),
and the active browser tab is on app.joinhandshake.com. Read-only: it only changes
the tab URL and reads DOM cards. Do not use that tab while it runs.

Usage:
  python3 handshake_search.py scrape --out jobs.json \
      --params 'employmentTypes=1&workAuthorization=openToUSVisaSponsorship' \
      --pages 4 'software engineer|AI engineer LLM|forward deployed engineer'
  python3 handshake_search.py filter jobs.json [more.json ...]   # relevant full-time SWE/AI rows

Handshake search is semantic and capped (~575 results whatever the query), so
the query only re-ranks: run several targeted queries with ~4 pages each and
union by job id. Pages overlap by a few cards; dedupe by id.
"""
import json, os, re, subprocess, sys, time, urllib.parse
BROWSER = os.environ.get("JOB_BROWSER", "Brave Browser")  # any Chromium browser with AppleScript, e.g. "Google Chrome"

TMP = os.path.join(os.environ.get("TMPDIR", "/tmp"), "_hs_scrape.js")

SCRAPE_JS = r"""
(function(){
 const total = (document.body.innerText.match(/([\d,]+) jobs? found/)||[])[1]||null;
 const cards = [...document.querySelectorAll('[data-hook^="job-result-card |"]')].map(c=>{
   const id = c.getAttribute('data-hook').split('|')[1].trim();
   return {id, lines: c.innerText.split('\n').map(s=>s.trim()).filter(Boolean)};
 });
 return JSON.stringify({href: location.href, total, cards});
})()
"""


def osa(script):
    return subprocess.run(["osascript", "-e", script], capture_output=True, text=True).stdout.strip()


def run_js(js):
    with open(TMP, "w") as f:
        f.write(js)
    return osa(f'tell application "{BROWSER}" to execute active tab of front window '
               f'javascript (read POSIX file "{TMP}" as «class utf8»)')


def nav(url):
    osa(f'tell application "{BROWSER}" to set URL of active tab of front window to "{url}"')


def scrape(queries, params, pages, out):
    extra = dict(p.split("=", 1) for p in params.split("&") if p)
    allj = json.load(open(out)) if os.path.exists(out) else {}
    for q in queries:
        for page in range(1, pages + 1):
            nav("https://app.joinhandshake.com/job-search?" +
                urllib.parse.urlencode(dict(extra, query=q, per_page=50, page=page)))
            time.sleep(3)  # URL changes before cards re-render; avoid reading the old page
            data = None
            for _ in range(15):
                time.sleep(1.5)
                try:
                    d = json.loads(run_js(SCRAPE_JS))
                except Exception:
                    continue
                if f"page={page}" in d["href"] and d["cards"]:
                    data = d
                    break
            if not data:
                print(f"{q!r} p{page}: no cards", flush=True)
                break
            new = 0
            for c in data["cards"]:
                row = allj.setdefault(c["id"], dict(c, queries=[]))
                if q not in row["queries"]:
                    row["queries"].append(q)
                    new += 1
            print(f"{q!r} p{page}: {len(data['cards'])} cards, {new} new, total={data['total']}", flush=True)
            json.dump(allj, open(out, "w"), indent=1)
            if len(data["cards"]) < 50:
                break
    print(f"cumulative {len(allj)} jobs in {out}")


INC = re.compile(r"software|developer|full[- ]?stack|front[- ]?end|back[- ]?end|\bAI\b|machine learning|\bML\b|LLM|"
                 r"forward deployed|field engineer|solutions? engineer|platform engineer|applied|data engineer|cloud|"
                 r"devops|SDE|SWE|agent|generative|genai|product engineer|web|programmer", re.I)
EXC = re.compile(r"intern|PhD|scientist|mechanical|civil|electrical|BIM|structural|hardware|firmware|embedded|"
                 r"ASIC|FPGA|manufactur|process engineer|project engineer|technician|sales|marketing|recruiter", re.I)


def parse(id_, v):
    L = v["lines"]
    comp, title = L[0], (L[1] if len(L) > 1 else "")
    pay = next((x for x in L if "·" in x), "")
    age = next((x for x in L if re.search(r"ago|today|yesterday", x)), "")
    loc = [x for x in L[2:] if x not in (pay, age, "∙", "Promoted") and not x.endswith(" collection")]
    return dict(id=id_, company=comp, title=title, pay=pay, loc="; ".join(loc), age=age,
                url=f"https://app.joinhandshake.com/jobs/{id_}")


def filt(files):
    rows = {}
    for f in files:
        for k, v in json.load(open(f)).items():
            rows.setdefault(k, parse(k, v))
    keep = [r for r in rows.values() if "Full-time" in r["pay"] and INC.search(r["title"]) and not EXC.search(r["title"])]
    print(f"{len(rows)} unique, {len(keep)} relevant full-time")
    for r in sorted(keep, key=lambda r: r["company"]):
        print(f"{r['id']} | {r['company']} | {r['title']} | {r['pay']} | {r['loc']} | {r['age']}")


if __name__ == "__main__":
    if sys.argv[1] == "scrape":
        a = sys.argv[2:]
        get = lambda k, d: a[a.index(k) + 1] if k in a else d
        qs = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
        scrape(qs[-1].split("|"), get("--params", "workAuthorization=openToUSVisaSponsorship"),
               int(get("--pages", "4")), get("--out", "jobs.json"))
    elif sys.argv[1] == "filter":
        filt(sys.argv[2:])
