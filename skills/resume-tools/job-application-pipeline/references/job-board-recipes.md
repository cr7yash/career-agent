# Job board and career-site recipes

How to pull full job lists and full JDs from boards that hide data behind JS. In every case the goal is the real ATS URL, because Greenhouse/Ashby/Lever APIs give the full JD for sponsorship screening (see `scripts/check_ats.py`).

## forwarddeployed.fun (Next.js aggregator)

- The home page embeds the whole role list (~1,100 roles: title, company, places, remote, postedAt, href) in `self.__next_f.push([1,"..."])` RSC chunks. Concatenate, JSON-decode, `raw_decode` the `{"roles":[...]}` object. No browser needed (curl works).
- Each `/jobs/<slug>/<id>` page embeds the ATS URL; fetch JDs via the ATS APIs.
- US filter: `'United States' in places`; keep postedAt within ~30 days; drop intern/manager/director/staff/principal/cleared/sales titles before screening.
- Expect most FDE postings to be silent on sponsorship. Explicit sponsors seen: Anthropic, David AI, Reflection, Exa, Bounteous, Retell. Defense FDE shops (Twenty, NODA, PVM, Saronic, Reveal, HavocAI, Palantir DC, Spear AI) need citizenship/clearance.

## Company career sites fronting Greenhouse (e.g., careers.playstation.com)

- curl the career page and grep `greenhouse.io/<board>/jobs/` to find every board; big companies split across studios (PlayStation: sonyinteractiveentertainmentglobal, siei, insomniac, naughtydog, pdi, housemarque, haven, havenenglish, usinternshipspubliccareerssite).
- Pull `https://boards-api.greenhouse.io/v1/boards/<board>/jobs?content=true` for each, filter US + engineering titles in code, then screen.
- Skip "(Contractor)" roles when a full-time twin exists: agency-staffed, sponsorship unlikely.

## Consider-powered VC portfolio boards (portfoliojobs.a16z.com and similar)

- Server HTML has no job data. Jobs load via `POST /api-boards/search-jobs`, which rejects calls without the page's `X-CSRF-Token` (`INVALID_CSRF`).
- Capture the token: open the board in the browser, hook `XMLHttpRequest.prototype.setRequestHeader` to record headers, scroll so the page fires a search, read the token.
- Body: `{meta:{size:100, sequence:<meta.sequence from previous response>}, board:{id:'andreessen-horowitz', isParent:true}, query:{locations:['United States'], postedSince:'P30D'}}` (add `jobTypes:['software-engineer']` etc. to narrow). The URL's query params map to these fields.
- Run the pagination loop inside the page as a background async function writing to `window.__all`, then poll and read it out in 500-row slices: a single browser `js()` evaluation times out after ~5s.
- Each job has companyName, title, applyUrl (real ATS), locations, salary, minYearsExp, contractor, manager, timeStamp. Filter titles in code, then screen via ATS APIs. Company-hosted URLs with `gh_jid=` map to Greenhouse boards (databricks, stripe, waymo, tripactions for Navan, fivetran, instacart, wizinc, cedar).
- Scale seen: a16z US full-time in 30 days ~3,450 jobs, ~280 relevant engineering titles, ~30 worth adding.

## amazon.jobs (full JD without a browser)

- `https://www.amazon.jobs/en/search.json?base_query=<title words>&country=USA&result_limit=20` returns jobs with `id_icims`, title, locations, posted_date, and full `description`, `basic_qualifications`, `preferred_qualifications` (pay by city is at the end of preferred_qualifications).
- Handshake copies of Amazon postings carry their own deadline while amazon.jobs may say "ongoing basis": give the user the amazon.jobs link too and still treat the Handshake deadline as the safe cutoff.

## Internship filters

Check internship eligibility against the user's graduation date (from their profile): internships that require "currently enrolled" or "returning to school" after the internship are ineligible for someone graduating before the internship starts, so steer those users to full-time/new-grad filters. Anduril and Astranis internships also require U.S. person status.
