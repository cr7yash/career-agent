#!/usr/bin/env python3
"""Screen job posting URLs for sponsorship, clearance, citizenship, and recruiting end date.

Usage:
  python3 screen_postings.py URL [URL ...]
  python3 screen_postings.py "url1,url2,url3"
  python3 screen_postings.py --quals URL      # also print the Qualifications section

Dedupes input (reports duplicates). Built for apply.deloitte.com pages but works on
any page whose text contains the standard sponsorship sentences.
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0"}
NO_SPONSOR_RE = re.compile(
    r"without the need for employer sponsorship|will not be providing visa sponsorship"
    r"|without a need for current or future visa sponsorship|not (able|eligible) to sponsor"
    r"|does not (offer|provide) (visa )?sponsorship", re.I)
LIMITED = "limited immigration sponsorship may be available"
FLAG_RE = re.compile(r".{0,90}(security clearance|clearance|top secret|public trust|u\.?s\.? citizen|citizenship).{0,90}", re.I)
END_RE = re.compile(r"recruiting for this role ends[^\n]*", re.I)
PAY_RE = re.compile(r"reasonable estimate of the current range is[^\n.]*", re.I)


def clean_lines(text):
    return [l.strip() for l in text.splitlines() if l.strip()]


def screen(url, want_quals=False):
    req_id = url.rstrip("/").split("/")[-1]
    try:
        r = requests.get(url, headers=UA, timeout=30)
    except Exception as e:  # network errors are reported, not raised
        return {"req": req_id, "url": url, "error": str(e)}
    soup = BeautifulSoup(r.text, "html.parser")
    lines = clean_lines(soup.get_text("\n"))
    text = "\n".join(lines)
    low = text.lower()
    title = req_id
    if soup.title and soup.title.string:
        title = re.sub(r"\s+", " ", soup.title.string).strip()
    if NO_SPONSOR_RE.search(low):
        sponsor = "NO - must be authorized without sponsorship"
    elif LIMITED in low:
        sponsor = "LIMITED - may be available"
    else:
        sponsor = "UNSTATED"
    flags = []
    for m in FLAG_RE.finditer(text):
        snip = " ".join(m.group(0).split())
        if snip.lower().startswith("share") or snip in flags:
            continue
        flags.append(snip)
    locations = [l for l in lines if l.endswith(", United States")][:40]
    end = END_RE.search(text)
    pay = PAY_RE.search(text)
    if len(text) < 800:
        # JS-rendered pages (e.g. careers.ibm.com returns HTTP 202 + empty body) must not pass as ELIGIBLE
        verdict = "FETCH_FAILED - use browser_exec"
    elif "no longer available" in low or "job not found" in low:
        verdict = "CLOSED"
    elif sponsor.startswith("NO"):
        verdict = "DISCARD"
    elif flags:
        verdict = "CHECK clearance/citizenship lines"
    else:
        verdict = "ELIGIBLE"
    out = {
        "req": req_id, "title": title, "url": url, "http": r.status_code,
        "verdict": verdict, "sponsorship": sponsor, "flags": flags[:6],
        "locations": locations, "recruiting_end": end.group(0) if end else None,
        "pay": pay.group(0) if pay else None,
    }
    if want_quals:
        a = text.find("Qualifications")
        b = text.find("The wage range", a)
        out["qualifications"] = text[a:b if b != -1 else a + 6000] if a != -1 else None
    return out


def main(argv):
    want_quals = "--quals" in argv
    raw = [a for a in argv if a != "--quals"]
    urls = [u.strip() for a in raw for u in a.split(",") if u.strip()]
    seen, unique, dupes = set(), [], []
    for u in urls:
        (dupes if u in seen else unique).append(u)
        seen.add(u)
    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(lambda u: screen(u, want_quals), unique))
    for r in results:
        print("-" * 60)
        for k, v in r.items():
            if isinstance(v, list):
                print(f"{k}:")
                for item in v:
                    print(f"  - {item}")
            else:
                print(f"{k}: {v}")
    print("=" * 60)
    print(f"input={len(urls)} unique={len(unique)} duplicates={len(dupes)}")
    for d in dupes:
        print(f"  duplicate: {d}")
    counts = {}
    for r in results:
        counts[r.get("verdict", "ERROR")] = counts.get(r.get("verdict", "ERROR"), 0) + 1
    print("verdicts:", counts)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1:])
