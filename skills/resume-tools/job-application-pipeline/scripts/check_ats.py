"""Check whether Greenhouse / Ashby / Lever postings are live and grep sponsorship language.

Usage: python3 check_ats.py gh:BOARD:JOBID ashby:ORG:JOBUUID lever:ORG:POSTINGID ...
List a board's roles matching a regex: python3 check_ats.py list-gh:BOARD:REGEX list-ashby:ORG:REGEX
"""
import html, re, sys
import requests

H = {'User-Agent': 'Mozilla/5.0'}


def strip(s):
    return html.unescape(re.sub('<[^>]+>', ' ', html.unescape(s or '')))


def gh(board, jid):
    r = requests.get(f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}', headers=H, timeout=20)
    if r.status_code != 200:
        return f'CLOSED ({r.status_code})', ''
    j = r.json()
    return f"LIVE: {j['title']} | {j.get('location', {}).get('name', '')}", strip(j.get('content'))


def ashby(org, jid):
    r = requests.get(f'https://api.ashbyhq.com/posting-api/job-board/{org}', headers=H, timeout=20)
    if r.status_code != 200:
        return f'board error {r.status_code}', ''
    for j in r.json().get('jobs', []):
        if j['id'] == jid:
            return f"LIVE: {j['title']} | {j.get('location', '')}", j.get('descriptionPlain', '')
    return 'CLOSED (not on board)', ''


def lever(org, jid):
    r = requests.get(f'https://api.lever.co/v0/postings/{org}/{jid}', headers=H, timeout=20)
    if r.status_code != 200:
        return f'CLOSED ({r.status_code})', ''
    j = r.json()
    return f"LIVE: {j['text']}", j.get('descriptionPlain', '') + ' ' + ' '.join(l.get('content', '') for l in j.get('lists', []))


def sponsorship(txt):
    hits = [m.group(0).strip() for m in re.finditer(
        r'[^.\n]{0,120}(sponsor|visa|work authoriz|authorized to work|citizen|clearance)[^.\n]{0,120}', txt, re.I)]
    return ' || '.join(dict.fromkeys(hits))[:600] or 'no sponsorship language'


def list_board(kind, org, pat):
    if kind == 'gh':
        jobs = requests.get(f'https://boards-api.greenhouse.io/v1/boards/{org}/jobs', headers=H, timeout=30).json().get('jobs', [])
        rows = [(j['title'], j['location']['name'], j['absolute_url']) for j in jobs]
    else:
        jobs = requests.get(f'https://api.ashbyhq.com/posting-api/job-board/{org}', headers=H, timeout=30).json().get('jobs', [])
        rows = [(j['title'], j.get('location', ''), j.get('jobUrl', '')) for j in jobs]
    for t, loc, url in rows:
        if re.search(pat, t, re.I):
            print(f'  {org}: {t} | {loc} | {url}')


for arg in sys.argv[1:]:
    kind, org, rest = arg.split(':', 2)
    if kind.startswith('list-'):
        list_board(kind[5:], org, rest)
        continue
    status, txt = {'gh': gh, 'ashby': ashby, 'lever': lever}[kind](org, rest)
    print(f'## {arg}: {status}')
    if txt:
        print('   SPONSOR:', sponsorship(txt))
