"""Check Handshake job postings through the user's logged-in browser (JOB_BROWSER, default Brave; AppleScript + JS from Apple Events).

Usage: python3 hs_check.py OUT.json JOBID [JOBID ...]
For each id: opens app.joinhandshake.com/jobs/<id>, clicks "More" to expand the description,
records live/closed (closed jobs redirect, so the id must be in location.href), header,
Apply-by / sponsorship / OPT / citizenship lines, stack keywords, and the description.
Resumable: ids already in OUT.json are skipped. If a header is clearly another page
(tab did not navigate), delete that id from OUT.json and rerun it.
Requires <browser> > View > Developer > Allow JavaScript from Apple Events.
"""
import subprocess, time, json, re, sys, os
BROWSER = os.environ.get("JOB_BROWSER", "Brave Browser")  # any Chromium browser with AppleScript, e.g. "Google Chrome"

CLICK = r"""(function(){const m=document.querySelector('main')||document.body;const c=[...m.querySelectorAll('button,a,span,div[role=button]')].filter(x=>/^(More|Show more|Read more)$/.test((x.innerText||'').trim()));if(c[0])c[0].click();return c.length;})()"""
READ = r"""(function(){const m=document.querySelector('main')||document.body;return JSON.stringify({href:location.href,t:m.innerText.slice(0,20000)});})()"""
open('/tmp/c.js', 'w').write(CLICK)
open('/tmp/r.js', 'w').write(READ)


def osa(s):
    return subprocess.run(['osascript', '-e', s], capture_output=True, text=True).stdout.strip()


out = sys.argv[1]
res = json.load(open(out)) if os.path.exists(out) else {}
for jid in sys.argv[2:]:
    if jid in res:
        continue
    osa(f'tell application "{BROWSER}" to set URL of active tab of front window to "https://app.joinhandshake.com/jobs/{jid}"')
    time.sleep(6)
    osa(f'tell application "{BROWSER}" to execute active tab of front window javascript (read POSIX file "/tmp/c.js" as «class utf8»)')
    time.sleep(2)
    try:
        d = json.loads(osa(f'tell application "{BROWSER}" to execute active tab of front window javascript (read POSIX file "/tmp/r.js" as «class utf8»)'))
    except Exception:
        d = {'href': '', 't': ''}
    t = d['t']
    ok = jid in d['href']
    L = [l.strip() for l in t.splitlines() if l.strip()]
    hdr = ' | '.join(L[:4])
    auth = [l for l in L if re.search(r'sponsor|OPT|authoriz|citizen|clearance|Apply by|Posted', l, re.I)][:6]
    i = t.find('Job description')
    e = t.find('What they', i)
    desc = t[i:e if e > 0 else i + 12000]
    kw = sorted(set(m.lower() for m in re.findall(r'\b(Python|JavaScript|TypeScript|React|Node(?:\.js)?|Java|C\+\+|Golang|Go|SQL|LLM|clearance|citizen(?:ship)?)\b', desc)))
    res[jid] = {'ok': ok, 'hdr': hdr, 'auth': auth, 'kw': kw, 'desc': desc[:6000]}
    print(jid, 'ok' if ok else 'CLOSED?', '|', hdr[:120], '|', auth, '|', kw, flush=True)
    json.dump(res, open(out, 'w'))
