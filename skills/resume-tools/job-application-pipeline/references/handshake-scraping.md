# Reading the user's Handshake

- Headless browser_exec gets Cloudflare-blocked on joinhandshake.com. Use the user's own logged-in browser instead (Brave or Chrome; scripts read `JOB_BROWSER`, default "Brave Browser").
- A VPN app on the Mac can make Cloudflare block even the real browser; ask the user to disconnect it.
- Drive the browser without click approvals: `osascript -e 'tell application "<browser>" to set URL of active tab of front window to "URL"'`, and read the page with `execute active tab of front window javascript (read POSIX file "/path.js" as «class utf8»)`. This requires the user to enable <browser> > View > Developer > Allow JavaScript from Apple Events; remind them to turn it off afterwards.
- Wrap JS in try/catch while debugging: a JS error returns `missing value`.
- Handshake data comes from /hs/graphql, but page fetch/XHR patches capture nothing; scrape the DOM instead.

## Job search

- URL: `https://app.joinhandshake.com/job-search?query=Q&per_page=50&page=N` plus filters `employmentTypes=1` (Full-Time), `workAuthorization=openToUSVisaSponsorship` or `openToOptionalPracticalTraining`, `employerContacts=openToMessaging`.
- Cards: `[data-hook^="job-result-card |"]` (the id follows the pipe); innerText lines = company, title, pay · type, [collection/Promoted], location, age.
- Search is semantic: the query only reorders results, and the count stays near the filter total (~575 for sponsorship, ~600 for OPT). Scrape all pages once per filter rather than many queries. Pages overlap by ~6 cards; dedupe by id.
- "Fresh jobs" requests: add `sort=posted_date_desc` (other values: relevance, application_deadline_asc/desc, posted_date_asc). 4 pages x 50 per filter covers about 3 weeks of postings; cards show 'New' for ~1-2 day old jobs. Relevance sort buries new postings.
- Employers repost: an old /jobs/ID that redirects to /job-search is closed. When a Wishlist row's posting has been reposted under a new ID, update that row's Link/Deadline instead of adding a duplicate.
- Detail pages for closed jobs redirect to the search page, so check `jid in location.href` before trusting the text.
- Industry filter: `industries=1034` = Internet & Software (found by applying it in the Filters dialog). With full-time + sponsorship it leaves ~66 jobs, with OPT ~97; the keyword (python/javascript) does NOT filter, so check languages in the JD.
- JD text on /jobs/ID is truncated with a "... More" element: click the first element whose text is exactly More/Show more inside main, wait 2s, then read from "Job description" up to "What they". `scripts/hs_check.py` does this.
- The page DOM always contains hidden dialogs (incl. "Confirm application withdrawal"). Only act on dialogs that are visible (offsetWidth) and never click inside that one.
- Employers tab: `/employer-search?followedOnly=true` lists followed employers (`/e/ID`); `/e/ID/jobs` lists that employer's Handshake jobs. Big companies (Meta, Marvell, PayPal) post mostly internships there; their full-time roles live on their own career sites.
- "Check through the employers page" means crawl employers, not job search: `/employer-search?per_page=50&industryIds%5B%5D=1034&page=N` (Internet & Software, ~40.5K employers, ordered by popularity; no has-jobs filter). Crawl the top ~200 (4 pages, ~12 min; only ~60 have jobs) with a short osascript loop like scripts/hs_check.py. `/e/ID/jobs` shows at most 25 jobs, so TikTok/Amazon/Google/Handshake AI are truncated. Then verify each candidate with hs_check.py (expand More, grep work-auth lines + languages).
- Employer-page noise: Handshake AI / Uber AI Solutions are part-time AI-training gigs; SimVentions, Cipher Tech, DCS, Amazon Leo/Dedicated Cloud need citizenship or clearance; Veeva and Roblox state no sponsorship (Veeva excludes OPT too).
- Application caps to tell the user: TikTok max 2 applications globally (stated in its JDs); Google max 3 per 30 days.
- Detail: `/jobs/ID` main innerText has 'Apply by <date>' and the work-auth lines ('Eligible for visa sponsorship and open to candidates with OPT/CPT'). The hiring contact shows only when the employer is open to messaging ('Message the hiring team ... <name>'). 'Alumni in similar roles' are not company recruiters.
- The sponsorship/OPT pools are mostly non-tech roles and low-pay OPT staffing firms (BeaconFire, Antra, Wipro L1, Infozeal, KGS); only ~45 are relevant tech roles.

## Inbox

- `/inbox` lists threads as `a[data-hook="conversations-list-card-link"]` (`/inbox/ID`); a thread's text is in `[data-hook="conversation-messages-list"]`.
- Recruiters who messaged the user first are the warmest contacts. Some give a direct email and ask not to reply on Handshake.

# Interstride (H-1B job search, if the user's school provides it)

- Scripts: scripts/ist.py (finds the Interstride tab and runs JS in that tab without switching tabs), scripts/isapi.py (`search(body)`), scripts/pull.py (multi-query pull to is_jobs.json).
- API: POST https://web.production.interstride.com/api/v1/jobs/search with header `Authorization: <localStorage.authToken>` (raw or Bearer both work), sent from the page context with sync XHR. Never print the token.
- Working body keys: search+keyword (query), country 'us', sort 'date', page, job_type ['full_time'], experience ['entry_level','intermediate_level','senior_level'], publish_date '1'/'3'/'7' (days). Pages are fixed at 20 results; per_page is ignored.
- Job fields: company, job_title, url (direct ATS or de.jobsyn.org), no_of_petitions (company H-1B count), sponsored_last_year, ai_sponsorship_tags (e.g. 'visa_sponsorship,h1b,opt,cpt,tn,stem_opt'; rare but role-level), py_ai_salary_min/max, formatted_relative_time.
- Sponsorship signals are mostly company-level (petition history); a posting can still say no sponsorship. Filter out defense/clearance employers (General Dynamics alone floods SWE results), staffing firms, and titles like Staff/Principal/Manager/QA/embedded.
- Last-7-day full-time volume: about 1,170 unique across 14 target queries, leaving about 300 after filters.

# LinkedIn (same browser + AppleScript method)

- Keep it read-only and capped at about 30 to 80 page views per session, with pauses; the user sends every connect or message themselves (account-restriction risk).
- `/jobs/search/?keywords=Q&geoId=103644278&f_TPR=r86400` redirects to the AI search `/jobs/search-results/` and drops f_JT/f_E filters. Results: first `[data-testid="lazy-column"]` children (skip HR); card lines = title (may start 'Selected,' or end '(Verified job)'), company, location, perks, 'Posted X ago'. About 25 cards per page; scroll the column's scrollable ancestor to render all.
- Clicking a card loads the detail into `[data-sdui-screen*="SemanticJobDetails"]`; `currentJobId` in location.href is the job id. 'Meet the hiring team' (job poster name and title) appears in that text when present (it's rare).
- Result order changes between loads, so never click by a saved index. Match the card by its title text on the current load before clicking, and check that the detail pane's first lines show the expected company before recording it.
- To reopen specific jobs found earlier, search `keywords="<Company> <title words>"` without f_TPR (one search per job puts it at the top) instead of re-running the broad query, where it may have shifted off the page.
- Screen out text such as ITAR/EAR, clearance, 'not eligible for H-1B', 'Authorized to work in Canada'. An E-Verify/I-9 mention is good for STEM OPT.
