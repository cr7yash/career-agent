#!/usr/bin/env python3
"""Job tracker with a local copy, optionally synced to the user's own Notion database.

Runs in two modes:
  * Local-only (default): rows live in ~/job-search/tracker_cache.json. No Notion needed.
  * Notion-synced: after `tracker.py setup <notion database url or id>`, writes go to
    Notion and to the local copy; reads come from the local copy (zero Notion quota).

Notion mode needs the Notion MCP server connected in Hermes and must run with the
Python interpreter that runs Hermes (the script re-executes itself under it if needed).

  tracker.py setup DB_URL_OR_ID              # one-time: link your Notion tracker database
  tracker.py pull                            # refresh the local copy from Notion (view mode, no SQL quota)
  tracker.py stats                           # counts by Status and Wishlist Priority
  tracker.py check URL|ID|Company ...        # duplicate check against the local copy
  tracker.py next [N]                        # next Wishlist jobs: High > Medium > Low, earliest Deadline first
  tracker.py list --status Applied [--company X] [--priority High]
  tracker.py create pages.json               # add rows (skips posting ids already tracked)
  tracker.py update PAGE_ID props.json       # update one row
  tracker.py mark-applied URL|ID [YYYY-MM-DD]  # Wishlist -> Applied with Date Applied (default today)

pages.json = [{"Company": ..., "Role": ..., "Link": ..., "Status": "Wishlist", ...}, ...]
Date properties use "date:Deadline:start": "2026-12-01" + "date:Deadline:is_datetime": 0.

Why a local copy: Notion's SQL query mode has a shared workspace allowance that can run
out after a few dozen queries in one session. View-mode reads are not quota-limited and
writes are unaffected, so the session pulls once and does every dedupe/count locally.
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import uuid

HOME = os.path.expanduser('~/job-search')
CACHE = os.path.join(HOME, 'tracker_cache.json')
CONFIG = os.path.join(HOME, 'tracker_config.json')
PRIO = {'High': 0, 'Medium': 1, 'Low': 2}
ID_RE = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[0-9A-F]{32}|\d{6,}', re.I)


def cfg():
    return json.load(open(CONFIG)) if os.path.exists(CONFIG) else {}


# ---------- Notion MCP plumbing (only used in Notion mode) ----------
def _hermes_imports():
    try:
        import hermes_cli  # noqa: F401
        return
    except ImportError:
        pass
    src = os.path.expanduser('~/.hermes/hermes-agent')
    if os.path.isdir(src):
        sys.path.insert(0, src)
        try:
            import hermes_cli  # noqa: F401
            from mcp import ClientSession  # noqa: F401
            return
        except ImportError:
            pass
    # Re-exec under the interpreter that runs Hermes (it has the MCP client installed).
    if not os.environ.get('_TRACKER_REEXEC'):
        for py in sorted(glob.glob(os.path.expanduser('~/.hermes/installs/*/environments/*/venv/bin/python3'))):
            os.environ['_TRACKER_REEXEC'] = '1'
            os.execv(py, [py] + sys.argv)
    sys.exit("Notion mode needs Hermes's Python. Run this script with the interpreter that runs Hermes.")


def _with_server(coro_fn):
    _hermes_imports()
    from hermes_cli.config import load_config
    from hermes_cli.mcp_config import _resolve_mcp_server_config
    from tools.mcp_tool_discovery import _connect_server
    from tools.mcp_tool_loop import _ensure_mcp_loop, _run_on_mcp_loop

    servers = load_config().get('mcp_servers', {})
    if 'notion' not in servers:
        sys.exit('No "notion" MCP server in this Hermes profile. Connect Notion first (see references/notion-job-tracker.md).')

    async def run():
        server = await _connect_server('notion', _resolve_mcp_server_config(servers['notion']))
        try:
            return await coro_fn(server)
        finally:
            await server.shutdown()

    _ensure_mcp_loop()
    return _run_on_mcp_loop(run(), timeout=300)


async def _call(server, tool, args):
    r = await server.session.call_tool(tool, arguments=args)
    txt = ''.join(getattr(c, 'text', '') for c in r.content)
    if getattr(r, 'isError', False):
        raise RuntimeError(f'{tool} failed: {txt[:500]}')
    return txt


def _loads(txt):
    d = json.loads(txt)
    if isinstance(d, dict) and isinstance(d.get('result'), str):
        d = json.loads(d['result'])
    return d


# ---------- local copy ----------
def load():
    if not os.path.exists(CACHE):
        return {'pulled_at': None, 'rows': []}
    return json.load(open(CACHE))


def save(c):
    os.makedirs(HOME, exist_ok=True)
    json.dump(c, open(CACHE, 'w'), indent=1, ensure_ascii=False)


def page_id(row):
    m = re.search(r'([0-9a-f]{32})', (row.get('url') or '').replace('-', ''))
    return m.group(1) if m else None


def ids_in(s):
    return {x.lower().replace('-', '') for x in ID_RE.findall(s or '')}


def fmt(r):
    dl = r.get('date:Deadline:start') or ''
    ap = r.get('date:Date Applied:start') or ''
    return (f"{r.get('Status',''):9} | {r.get('Priority') or '-':6} | {r.get('Company','')} | {r.get('Role','')}"
            f"{' | deadline ' + dl if dl else ''}{' | applied ' + ap if ap else ''} | {r.get('Link') or ''}")


# ---------- commands ----------
def setup(db):
    m = re.search(r'[0-9a-f]{32}', db.replace('-', ''))
    if not m:
        sys.exit('Pass the Notion database URL or id.')
    db_id = m.group(0)

    async def go(server):
        return await _call(server, 'notion-fetch', {'id': db_id})
    txt = _with_server(go)
    ds = re.findall(r'collection://([0-9a-f-]{36})', txt)
    views = re.findall(r'view://([0-9a-f-]{36})', txt)
    if not ds or not views:
        sys.exit('Could not find a data source and view on that database. Is it a database page you can access?')
    c = {'database_id': db_id, 'data_source_id': ds[0], 'view': 'view://' + views[0]}
    os.makedirs(HOME, exist_ok=True)
    json.dump(c, open(CONFIG, 'w'), indent=1)
    print(f'linked Notion tracker -> {CONFIG}: {c}')
    print('If the database has several views, set "view" in that file to an unfiltered one.')


def pull():
    c = cfg()
    if not c:
        print('Local-only mode (no Notion linked): nothing to pull.')
        return stats()

    async def go(server):
        rows, cursor = [], None
        while True:
            data = {'mode': 'view', 'view_url': c['view'], 'page_size': 100}
            if cursor:
                data['start_cursor'] = cursor
            d = _loads(await _call(server, 'notion-query-data-sources', {'data': data}))
            rows += d.get('results', [])
            cursor = d.get('next_cursor')
            if not d.get('has_more') or not cursor:
                return rows
    rows = _with_server(go)
    save({'pulled_at': dt.datetime.now().isoformat(timespec='seconds'), 'rows': rows})
    print(f'pulled {len(rows)} rows -> {CACHE}')
    stats()


def stats():
    c = load()
    from collections import Counter
    rows = c['rows']
    mode = f"Notion, pulled {c['pulled_at']}" if cfg() else 'local-only'
    print(f'local copy ({mode}): {len(rows)} rows')
    print('by Status:', dict(Counter(r.get('Status') or '(none)' for r in rows).most_common()))
    wl = [r for r in rows if r.get('Status') == 'Wishlist']
    print('Wishlist by Priority:', dict(Counter(r.get('Priority') or '(none)' for r in wl).most_common()))


def check(terms):
    rows = load()['rows']
    for t in terms:
        tid = ids_in(t)
        hits = []
        for r in rows:
            if tid and ids_in(r.get('Link')) & tid:
                hits.append(('LINK', r))
            elif not tid and t.lower() in (r.get('Company') or '').lower():
                hits.append(('COMPANY', r))
        print(f'== {t}: ' + ('NEW (no match)' if not hits else f'{len(hits)} match(es)'))
        for kind, r in hits:
            print(f'   [{kind}] {fmt(r)}')


def nxt(n=5):
    rows = [r for r in load()['rows'] if r.get('Status') == 'Wishlist']
    rows.sort(key=lambda r: (PRIO.get(r.get('Priority'), 3), r.get('date:Deadline:start') or '9999'))
    for r in rows[:n]:
        print(fmt(r))


def lst(args):
    get = lambda k: args[args.index(k) + 1] if k in args else None
    st, co, pr = get('--status'), get('--company'), get('--priority')
    for r in load()['rows']:
        if st and r.get('Status') != st:
            continue
        if pr and r.get('Priority') != pr:
            continue
        if co and co.lower() not in (r.get('Company') or '').lower():
            continue
        print(fmt(r))


def create(path):
    props = [p.get('properties', p) for p in json.load(open(path))]
    c = load()
    known = set().union(*(ids_in(r.get('Link')) for r in c['rows'])) if c['rows'] else set()
    fresh = [p for p in props if not (ids_in(p.get('Link')) & known)]
    if len(props) - len(fresh):
        print(f'skipping {len(props) - len(fresh)} already tracked (by posting id)')
    conf = cfg()
    if not conf:
        created = [dict(p, url='local://' + uuid.uuid4().hex) for p in fresh]
    else:
        async def go(server):
            out = []
            for i in range(0, len(fresh), 20):
                batch = [{'properties': p} for p in fresh[i:i + 20]]
                d = _loads(await _call(server, 'notion-create-pages', {
                    'parent': {'data_source_id': conf['data_source_id']}, 'pages': batch, 'allow_async': False}))
                for pg in d.get('pages', []):
                    row = dict(pg.get('properties', {}))
                    row['url'] = (pg.get('url') or '').split('?')[0]
                    out.append(row)
            return out
        created = _with_server(go) if fresh else []
    c['rows'] += created
    save(c)
    print(f'created {len(created)} rows')
    for r in created:
        print('  ' + fmt(r))


def update(pid, path):
    props = json.load(open(path))
    pid = pid.replace('-', '')
    if cfg():
        async def go(server):
            return await _call(server, 'notion-update-page', {
                'page_id': pid, 'command': 'update_properties', 'properties': props, 'allow_async': False})
        _with_server(go)
    c = load()
    for r in c['rows']:
        if page_id(r) == pid:
            r.update(props)
            print('updated  ' + fmt(r))
            break
    else:
        print('updated in Notion (row not in local copy; run pull)' if cfg() else f'no row with id {pid}')
    save(c)


def mark_applied(term, date=None):
    date = date or dt.date.today().isoformat()
    tid = ids_in(term)
    rows = [r for r in load()['rows'] if tid & ids_in(r.get('Link'))]
    if len(rows) != 1:
        sys.exit(f'{len(rows)} rows match {term}; refine (use the posting id).')
    tmp = os.path.join(HOME, '_props.json')
    json.dump({'Status': 'Applied', 'date:Date Applied:start': date, 'date:Date Applied:is_datetime': 0}, open(tmp, 'w'))
    update(page_id(rows[0]), tmp)
    os.remove(tmp)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    {'setup': lambda: setup(rest[0]),
     'pull': pull,
     'stats': stats,
     'check': lambda: check(rest),
     'next': lambda: nxt(int(rest[0]) if rest else 5),
     'list': lambda: lst(rest),
     'create': lambda: create(rest[0]),
     'update': lambda: update(rest[0], rest[1]),
     'mark-applied': lambda: mark_applied(rest[0], rest[1] if len(rest) > 1 else None),
     }.get(cmd, lambda: sys.exit(__doc__))()
