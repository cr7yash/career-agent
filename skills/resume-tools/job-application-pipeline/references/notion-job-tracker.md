# Job tracker (local copy, optional Notion sync)

`scripts/tracker.py` is the only way to read or write the tracker. It keeps a local copy at
`~/job-search/tracker_cache.json` and, once linked, mirrors writes to the user's own Notion database.

## Modes

- Local-only (default, nothing to set up): rows live in the local JSON. Fine for most users.
- Notion-synced: the user gets a Notion board they can view and edit on their phone. Set up once (below).

Run the script with plain `python3`. In Notion mode it re-executes itself under the Python that runs Hermes
(it needs Hermes's MCP client); if that fails, run it with the interpreter shown by `hermes doctor`.

## One-time Notion setup (only if the user wants Notion)

1. Connect the Notion MCP server to this agent:
   `career-agent mcp add notion --url https://mcp.notion.com/mcp --auth oauth` (use the agent's own alias, not plain `hermes`, so it lands in this agent),
   then finish the browser sign-in. Restart the chat so the Notion tools load.
2. Create a database named "Job Applications Tracker" in the user's Notion with the schema below. Use the
   Notion tools (find them with tool_search "notion create database"), or ask the user to create it by hand.
3. Link it: `python3 tracker.py setup <database URL>`. This saves `~/job-search/tracker_config.json`
   (database id, data source id, and an unfiltered view used for reads).
4. `python3 tracker.py pull` to confirm.

## Schema (property: type / options)

- Company: title
- Role, Job Requirements, Notes, Resume Version, Next Action: text
- Link: url
- Status: select Wishlist, Applied, OA-Screen, Interview, Final Round, Offer, Rejected, Ghosted
- Track: select Software engineer, AI Engineer, TPM, Solutions Engineer, AI PM, Fellowship, Other
- Priority: select High, Medium, Low
- Source: select LinkedIn, Handshake, Referral, Company Site, Career Fair
- Location: select Remote, Local, Relocate-OK
- Date Applied, Deadline, Next Action Date: date (writes use `date:<Name>:start` and `date:<Name>:is_datetime`)
- Referral, Cover Letter?: checkbox (`__YES__` / `__NO__`)

The user may rename options; if a write fails on a property name or option, fetch the database and match its schema.

## Row shapes

Wishlist (queue) row:

```json
{"Company": "<co>", "Role": "<exact posting title>", "Link": "<posting URL>",
 "Status": "Wishlist", "Priority": "High", "Track": "Software engineer",
 "Source": "Company Site", "Location": "Relocate-OK",
 "Notes": "<source, posted date, sponsorship evidence, pay, years, main gap>",
 "date:Deadline:start": "YYYY-MM-DD", "date:Deadline:is_datetime": 0}
```

Applied: `tracker.py mark-applied <posting id or URL> [YYYY-MM-DD]` flips the existing row; never add a second row.
Status change: `tracker.py update <page id> props.json` with `{"Status": "Rejected"}`. The page id is the hex tail of the row's `url`.

## Quota notes (Notion mode)

- Notion's SQL query mode (`notion-query-data-sources` with `mode: sql`) has a shared workspace allowance that can run out
  mid-session (`usage_limit_reached`, resets within about an hour). The script reads through view mode, which is not
  charged, so pull once per session and do every dedupe and count locally.
- Creating and updating pages is not quota-limited.
- Re-pull only when another session (e.g., a Telegram chat with the same agent) may have written since.
- An unexpected count usually means another session added rows, not duplicates: compare Link before calling anything a duplicate.
