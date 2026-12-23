# Recruiter Outreach

Use after the user has applied. Goal: one targeted message per strong-fit role, not mass networking.

## Order of operations

1. Apply the same day the role posts (tailored resume).
2. Within 24-48h, contact the recruiter/hiring team with the req ID.
3. One follow-up after 5-7 days, then stop.
4. Log contact in Notion: Next Action = "Follow up <name>", Next Action Date = +6 days.

Prioritize: pending applications from the last 3-4 weeks, strong fit, companies with H-1B filing history (h1bgrader.com / myvisajobs.com).

## Finding who owns the role (best signal first)

1. Named on the posting: LinkedIn "Meet the hiring team" / "Job poster"; Handshake job page's employer contact; occasional Greenhouse/Lever/Workday footer.
2. Recruiter's LinkedIn Activity: recruiters repost their own reqs.
3. Title match: University/Early Talent recruiter -> new-grad roles (most Handshake contacts); Technical/Engineering/AI-ML recruiter -> experienced roles; match region/team too.
4. Still unsure: pick the closest contact and add "If you're not the right contact for this req, could you point me to who is?" Recruiters forward internally, so certainty is not required.

Handshake contacts are mostly campus recruiters: pitch new-grad/early-career roles that match the user's graduation date, and lead with work experience (if the user has any) rather than student status.

## Reading Handshake (user's logged-in browser)

Go straight to the user's own browser (Brave or Chrome; scripts read `JOB_BROWSER`, default "Brave Browser"): it holds their logged-in school session (no SSO/Duo), while a fresh headless session sits on Cloudflare's "Just a moment" challenge indefinitely.

1. Navigate without clicks (no approval prompt needed): `osascript -e 'tell application "<browser>" to set URL of active tab of front window to "<url>"'`, sleep ~7s, then confirm with `osascript -e 'tell application "<browser>" to get {URL, title} of active tab of front window'`. Use `open -a "<browser>" <url>` only when no browser window exists (it adds a tab each time).
   - Pages: Inbox, People, Employers via left nav; job search `https://app.joinhandshake.com/job-search?query=<terms>&per_page=50`. The search page has an "Open to US visa sponsorship" quick-filter checkbox, plus Job type / Location / Filters dropdowns.
2. Read with `computer_use capture mode=ax app="<browser>"` (free, no approval). The AX tree only exposes on-screen elements (about one job card in a search list), so it suits single pages, not bulk search.
3. Bulk reading (thousands of search results) needs JS from AppleScript: the user must enable <browser> > View > Developer > Allow JavaScript from Apple Events (checkmark appears). Ask before relying on it, give that exact menu path, and suggest turning it off afterward. Probe with one short call, `osascript -e 'tell application "<browser>" to execute active tab of front window javascript "document.title"'`; error 12 "turned off" means not enabled yet. Re-probe on the user's "done" instead of a long sleep loop, which gets backgrounded when the user messages.
4. Clicks need per-action approval; re-capture right before every click since element indices go stale between calls (`stale_element_token`).
5. If "Sorry, you have been blocked" (Cloudflare) shows in BOTH the automation browser and the user's browser, the Mac's IP is blocked, usually by a VPN desktop app. Ask the user to disconnect or switch servers, then reload; do not toggle the VPN yourself, since a network change can cut the chat gateway.
6. Extract name, company, title, region per recruiter into a workspace JSON, then match against Notion rows with Status=Applied.

## Bulk job search on Handshake (JS from Apple Events enabled)

Run `scripts/handshake_search.py` (scrape, then filter); it navigates the user's tab and reads the DOM result cards.

- Result cards: `[data-hook^="job-result-card |"]` (keep the ` |`; the bare prefix also matches wrapper nodes without an id and the script throws). Card innerText lines: company, title, "pay · type", optional "<School> collection"/"Promoted", location, age. Job id is after the `|`.
- URL filter params (discovered from the Filters panel): `workAuthorization=openToUSVisaSponsorship` or `openToOptionalPracticalTraining`, `employmentTypes=1` (Full-Time), `employerContacts=openToMessaging` (poster accepts student messages: the best recruiter source). Other Filters-panel options exist (CPT, graduation date, industries); click one via DOM and read back `location.href` to learn its param.
- Search is semantic and capped near 575 results for any query, so the query only re-ranks. Run 8-12 targeted queries x 4 pages and union by id; filter Full-time and titles in code, since `employmentTypes=1` still lets about a third non-full-time rows through.
- Read the DOM, not the network: Handshake's `/hs/graphql` calls do not pass through a patched `window.fetch`/XHR in the page, so interception yields nothing.
- Expect the sponsorship-flagged pool to be thin for SWE/AI (a few dozen relevant rows) and heavy on low-pay staffing firms (BeaconFire, Antra, Wipro L1, KGS-type): list those separately from product companies. The OPT filter widens the pool; mark which rows are sponsorship-flagged vs OPT-only.
- Keep the user off that browser tab while scraping and give a one-line status; each page takes ~6-8s.

## Channels

- Email beats in-app messages. Guess the company format (first.last@company.com is most common); subject: "<Degree, school> (<grad date>), <N> yrs exp: <Role>, req <ID>". 3 sentences, resume PDF attached.
- LinkedIn: free accounts get few note-bearing invites, so save notes for top targets; otherwise connect without a note and message after acceptance.
- For FDE/Applied AI roles, engineering managers/senior engineers on the team often reply more than recruiters.

## Templates (fill brackets; no em dashes)

Connection note (<200 chars):
> Hi [Name], [degree] student at [school] ([grad date]) with [N] yrs [area] experience, ex-[title] at [company]. I applied to [Role] at [Company] and would love to connect.

Message / email body:
> Hi [Name], I applied to [Role] ([req ID]) and wanted to share why I'm a strong fit: as a [title] at [company] I [best JD-matching metric], and I recently built [most relevant project]. I graduate [grad date] and [work authorization line]. Would you be open to a quick look at my application or pointing me to the right team?

Follow-up:
> Hi [Name], quick follow-up on [Role] ([req ID]). Happy to share anything that helps. Thanks for your time.

Open with the req ID and one hard metric; "Hi, I'm a student looking for opportunities" openers get skipped. Work-authorization line: confirm the user's exact status before writing it (e.g., OPT / STEM OPT eligible, sponsorship needed later); never misstate it.

Drafting rules for each contact:
- Pick the metric and project that match the posting's focus (e.g., commerce roles -> user scale and conversion metrics; AI roles -> the most relevant agent or evaluation project). Don't reuse one generic note across contacts.
- Count the connection note's characters in code and keep it under 200 (free-account limit). Note wording assumes the user applied, so tell them to apply first.
- Give a connection note plus a longer message to send after they accept. In the message, raise the role's biggest gap yourself as a question (e.g., systems-language depth) rather than hoping it goes unnoticed.
