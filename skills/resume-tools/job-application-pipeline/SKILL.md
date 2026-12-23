---
name: job-application-pipeline
description: Use when screening jobs, next-job loop, tracker, outreach.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [jobs, sponsorship, job-tracker, notion, resume, greenhouse, ashby, lever, handshake]
---

# Job Application Pipeline

## When to Use

- The user pastes job links and asks which fit, which offer visa sponsorship, or which to discard.
- The user asks to rank jobs by apply priority, or to find jobs on a board or career site.
- The user says "next job", "skip this job", "applied", or asks to update the job tracker.
- The user reports rejections or screens, asks how many jobs they've applied to, or how to get more interviews.

This covers the loop around resume writing: screening, ranking, the "next job" loop, and the tracker. Bullet writing follows SOUL.md and the user's profile at `~/job-search/profile.md`.

Format for the platform: plain text on CLI (markdown does not render); on Telegram/Discord, markdown renders but tables don't.

## 0. Know the user's constraints first

Read `~/job-search/profile.md` (create it with the user if missing; see SOUL.md). The screening rules below depend on:
- Work authorization: citizen/green card, or needs sponsorship (F-1 OPT/STEM OPT, H-1B transfer, etc.).
- Location: where they live, and whether they'll relocate or want remote only.
- Graduation date (students) and years of experience.
- Target roles and any companies or industries to avoid.

Record new standing preferences there (e.g., "skip defense companies", "no more than 50% travel").

## 1. Screen a batch of links

1. Run `python3 scripts/screen_postings.py URL [URL ...]` (accepts comma-separated input; dedupes). It prints title, req ID, sponsorship verdict, clearance/citizenship snippets, locations, recruiting end date, and pay range. For Greenhouse/Ashby/Lever links use `scripts/check_ats.py`.
2. If the user needs sponsorship: discard postings that say "without the need for employer sponsorship" / "will not be providing visa sponsorship". Keep "limited immigration sponsorship may be available" and describe it as possible, not guaranteed. If a page contains both a "limited sponsorship" line and a "without sponsorship" line, the "without sponsorship" line wins.
3. Discard roles requiring a security clearance (Secret, Top Secret, public trust, "obtain and maintain") or U.S. citizenship / "U.S. person" status (ITAR/EAR export control) unless the user qualifies.
   - User override: if the user decides to apply to a no-sponsorship company anyway, respect it and tier the roles normally. Add one line that the application's sponsorship question must be answered accurately. Clearance and citizenship requirements stay hard discards for users who don't qualify.
4. Judge clearance from the text, not the practice or team name.
5. Report Eligible (title, req ID, link) then Discarded (one-line reason each). Make the counts add up to the number of unique URLs and call out duplicates instead of listing them twice.

If the user does not need sponsorship, skip the sponsorship checks but still screen citizenship/clearance against their status.

## 2. Rank for apply priority

- Read each role's Required Qualifications before ranking, not just the title; tier by stack and seniority match to the profile.
- Flag hard screens per role: years in a specialty (e.g., "4+ years LLM"), single-city postings needing relocation, travel %, and consulting roles tied to a single client project.
- List every eligible role exactly once.

### 2a. JS-rendered career sites (Workday-style, IBM)

- Some career sites return an empty body to plain requests; the screen script then reports FETCH_FAILED instead of a false ELIGIBLE. Load all job IDs in ONE browser_exec loop (new_tab first, then goto_url; poll document.body.innerText until >1500 chars), dump `{jobId: text}` to a JSON file, then do every later extraction from that file with plain Python.
- IBM US postings usually say "IBM will not be providing visa sponsorship for this position now or in the future"; IBM Consulting roles can list 60-80% travel. Surface both.

### 2b. Rank a spreadsheet of jobs

- Read it with read_file (xlsx auto-extracts). Re-judge any machine-generated scores.
- Drop rows that are not a specific requisition (careers pages, search results, events) unless you can resolve the real posting with `scripts/check_ats.py list-gh:BOARD:REGEX` / `list-ashby:ORG:REGEX` or web_search.
- Check every remaining URL is live with `scripts/check_ats.py`.
- Dedupe against ALL tracker rows (`tracker.py check`).
- Output: Tier 1 Apply / Tier 2 Stretch / Tier 3 low priority, each with a one-line reason and verified link, then a short "removed" summary with counts.

### 2c. Job boards and company career sites ("check this link for jobs")

Per-site recipes (forwarddeployed.fun RSC payload, Greenhouse-fronted career sites, Consider-powered VC boards like a16z, amazon.jobs JSON) are in `references/job-board-recipes.md`.

1. Pull the FULL list in code (never read cards one page at a time), filter to the user's country/locations, the last ~30 days, and their target titles; drop intern/manager/director/staff/principal/contractor and anything outside their profile.
2. Fetch every remaining JD through the ATS API and classify NO / YES / unstated / nojd / closed by regex, then re-read every NO snippet before trusting it.
3. Regex pitfalls: match `\bitar\b`, never bare `itar` (it hits "military" and "humanitarian"), and ignore "citizenship status" inside EEO boilerplate; both produce false NO verdicts. "H-1B transfers only, no OPT/new sponsorship" counts as NO for OPT users. A benefits line listing "visa sponsorship" counts as YES.
4. Dedupe with `tracker.py check`, add the 20-35 best fits via `tracker.py create` (explicit sponsors first if relevant; Notes = source, posted date, sponsorship evidence, pay, years, "pick one" when a company has several rows), then `tracker.py stats`.
5. Report: the funnel with counts, explicit sponsors, High picks, Medium/Low one-liners, skipped groups with reasons, new Wishlist totals, and what's next in the queue.

Internship filters: check eligibility against the graduation date before screening; say so plainly and offer the full-time search when internships don't fit.

## 3. Next-job loop

The queue is the tracker's Status=Wishlist rows. When the user asks for a job ("next job", "give me the <Company> job"), pick it by name if given, otherwise High priority first, then earliest Deadline. Fetch the live JD from Link, confirm it is still open and doesn't conflict with the user's work authorization, and return the apply link plus the tailored resume content.

1. Get today's date with `date '+%Y-%m-%d'`.
2. Mark the preceding job applied first: `tracker.py mark-applied <posting id> <today>`. A next-job request counts as confirmation for the job presented immediately before it only; an older job that was presented but never confirmed stays Wishlist, so remind the user to submit it with its link. "skip this job" means do NOT change or add the row.
3. Take the next role: the ranked list given most recently in chat, otherwise `tracker.py next`. Don't re-present a job whose resume was already delivered; just remind with its link. Re-check that it is live; if the posting's end date has passed, say so in one line and move on.
4. Output in this order:
   - Job title, requisition ID, URL.
   - Location, sponsorship line (if relevant), travel, pay range.
   - Fit: Apply / Apply with Referral / Stretch / Skip, with the single biggest screening barrier.
   - "What a shortlisted candidate typically shows": 5-8 benchmark points, clearly labeled as a benchmark, not claims about the user.
   - "Where you already match": the user's real overlaps.
   - The tailored resume covering EVERY role in the profile (most recent job 5-6 bullets, earlier roles 1-2 each, reframed toward the JD), two most relevant projects, and a 3-4 line Technical Skills section.
   - "Confirm before using": every tool, number, or detail that isn't in the profile.
   - Missing qualifications (required vs preferred), plus one cheap quick win when one exists.
   - For entry-level roles when the user is experienced: Education first, one page, real titles, hands-on engineering over leadership.
5. Bullet voice: each bullet is ONE polished sentence in formal resume register: past-tense action verb + outcome + metric, then "by/through" + the technical how. No "I/we/my", no two-sentence bullets, no conversational asides, no colloquial verbs. Vary the opening verb, 25-40 words each.
6. Keep facts identical (titles, dates, team size, metrics) across applications to the same company; recruiters see them side by side.
7. "Should I skip this job?": one-line recommendation (Apply / Skip / Apply only if X), reasons for and against, then: say "next job" if applied or "skip" if not. When the deciding factor is a REQUIRED skill the user may not have, make the recommendation conditional on it: a claimed skill they lack collapses in the technical round.
8. "Is this metric defensible?": judge it by what an interviewer will probe. A named metric implies a tracked baseline, and a large % (50%+) invites baseline/after/measurement questions. Answer plainly, then offer 2-3 safer rewrites.

### 3a. "Which job should I apply to today?" and the deadline-first gate

Before handing over a job with no deadline, list every Wishlist row with a Deadline in the next ~2 weeks, verify each is still live (Handshake: `python3 scripts/hs_check.py out.json ID ID ...`; ATS: `check_ats.py`), and give the apply order earliest-deadline first.

Apply per-company caps while ordering (verify current caps on the company's careers FAQ):
- Google: up to 3 applications per rolling 30 days.
- TikTok/ByteDance: up to 2 applications globally, considered in the order submitted (submit the preferred role first).
- Amazon: up to 10 active applications; hiring managers see all of them, so recommend about 5-6 and drop Senior variants on a team already chosen.

"Skip X for now" mid-queue: leave its row untouched and present the next role without re-arguing.

"How many jobs can I apply to at <company>?": web_search the company's careers FAQ for the cap (quote it), count that company's rows with `tracker.py check <company>`, then recommend a keep/skip subset and offer to lower priority on the skipped rows.

Today's list (from `tracker.py next 20` plus deadlines within 30 days): give 5-6 jobs in order: anything closing within 1-2 days; a job whose resume is already done; explicit-sponsor postings (if relevant), freshest first; then the strongest JD match (local roles count extra). One line of why each, the deadlines in the coming week, then offer to start the first.

### 3b. Application-form questions

The user pastes a form prompt and needs text to paste.

- Give ONE answer at exactly the requested size. "3-4 lines" means 3-4 sentences, each on its own line; for a character limit, count in code, stay under it, and state the count.
- Write natural first-person sentences: no abbreviations, fragments, or resume shorthand.
- Use only established facts from the profile, never items from a "confirm before using" list.
- If the user lacks the asked skill, say so plainly first, then name adjacent real skills and willingness to learn; never invent coursework or experience.
- Motivation prompts ("What will you bring?", "Why us?"): write the way a person talks. Lead with qualities (ownership, customer comfort, calm under pressure, mentoring, curiosity), use zero or one number, tie it to what the company does, and end on how the user works. Resume bullets stay formal; form prose stays conversational.
- Amazon SDE forms ask for "specialized areas" then a 3-4 line summary: pick a generic area matching real work (Databases, Distributed Systems), or "None of the above" for low-level internals the user hasn't done. Keep the summary identical across Amazon applications.

## 4. Tracker

All reads and writes go through `scripts/tracker.py` (details and optional Notion setup in `references/notion-job-tracker.md`):

1. Session start: `python3 scripts/tracker.py pull` (no-op in local-only mode), then `stats`.
2. Dedupe: `tracker.py check <url|posting id|company> ...`. Lists: `next N`, `list --status X --company Y --priority Z`. All local.
3. Writes: `create pages.json` (skips posting ids already tracked), `update PAGE_ID props.json`, `mark-applied <url|id> [date]`.
4. Verify with `stats`/`check`, not by re-querying Notion.

### 4a. Status updates ("I got rejected from X")

1. `tracker.py list --company X`, match each named role exactly (near-identical titles are common), take the page id from the row's `url`.
2. `tracker.py update PAGE_ID props.json` with `{"Status": "Rejected"}` (or OA-Screen/Interview/...). If the user shares how far it got (resume screen, an online-test score), put it in Notes.
3. Report the changed rows plus what is still Applied at that company.
4. Diagnose rejection patterns only after asking how the user answered the work-authorization questions; never assert a sponsorship knockout from timing alone. If the user will need sponsorship later, warn once that answering "no" risks the offer being withdrawn at verification, and give accurate wording.

### 4b. Pipeline stats

`tracker.py pull`, then count from `~/job-search/tracker_cache.json` in code; never estimate. Report totals, by Status, by month, top companies, and response rate (with a caveat for very recent applications).

## 5. Interview-rate advice and recruiter outreach

Diagnose from tracker data first (response rate, seniority spread, same-day rejections, applying to old postings), then give levers in impact order. Apply first, then contact the recruiter within 24-48h citing the req ID; recruiters can only act on candidates already in the ATS. Recipes and templates are in `references/recruiter-outreach.md`. Ask the user whether they want referral suggestions before pushing them.

## 6. Sourcing from Handshake, Interstride, LinkedIn (macOS, logged-in browser)

These sites block headless browsers, so the scripts drive the user's own logged-in browser through AppleScript (Brave by default; set `JOB_BROWSER="Google Chrome"` for Chrome). The user must enable View > Developer > Allow JavaScript from Apple Events in that browser; ask first, give the exact menu path, and suggest turning it off afterward. Stay read-only: never send messages, RSVPs, or applications. Recipes are in `references/handshake-scraping.md`.

1. Pull broadly with each site's own filters, store raw results in workspace JSON.
2. Filter in code (full-time, target titles, drop staffing firms and roles that conflict with the user's status), then open shortlisted postings and grep for refusal text.
3. Dedupe against the tracker and across sources.
4. Report the funnel with exact counts, then a curated list. Label how strong each sponsorship signal is: stated in the posting, E-Verify, a role-level tag, or only the company's H-1B history.

## Pitfalls

- Fetch Deloitte JDs with requests + BeautifulSoup (the screen script does this); web_extract can cut long pages off before the Qualifications.
- Before bulk-marking roles as Applied outside the next-job loop, ask which were actually submitted. Never invent a Date Applied.
- Re-check posting end dates before giving a "remaining jobs" count.
- "How many jobs are left" means the whole Wishlist plus any in-chat ranked list; other sessions (e.g., Telegram) may have added rows, so pull first.
- Same role posted more than once: apply to one posting and keep one row. When an employer reposts, update the existing row's Link/Deadline.
- Benchmark points and illustrative metrics must never flow into the user's bullets or skills as fact.
