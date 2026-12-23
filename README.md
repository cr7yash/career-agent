# career-agent

A Hermes Agent that works as your job-search partner:

- Screens job links and whole job boards (Greenhouse, Ashby, Lever, company career sites, forwarddeployed.fun, a16z portfolio jobs, Handshake) for fit, and for visa sponsorship, citizenship, and clearance requirements if that matters to you.
- Ranks what to apply to today, deadlines first, and respects company application caps (Google, Amazon, TikTok).
- Tailors a resume for each job in Google's XYZ bullet format, using only your real experience. Anything it adds to match a posting is listed under "Confirm before using".
- Writes application-form answers ("Why us?", "What will you bring?") that sound like a person.
- Keeps a job tracker (Wishlist, Applied, Rejected...) on your computer, optionally synced to your own Notion board.

## Install

1. Install Hermes Agent:
   ```
   curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
   ```
2. Install this agent:
   ```
   hermes profile install github.com/cr7yash/career-agent --alias
   ```
3. Pick a model and add your API key:
   ```
   career-agent model
   ```
4. Start it:
   ```
   career-agent
   ```
   On first run it asks for your resume and a few details (target roles, locations, work authorization) and saves them to `~/job-search/profile.md`. Your profile, tracker, memories, and chats stay on your machine and are never part of this repo.

## Optional: Notion tracker

Ask the agent "set up my Notion tracker". It connects Notion (`career-agent mcp add notion --url https://mcp.notion.com/mcp --auth oauth`), creates the database, and links it. Without Notion, the tracker lives in `~/job-search/tracker_cache.json`.

## Optional: Handshake, Interstride, LinkedIn (macOS)

These sites block automated browsers, so the agent reads them through your own logged-in browser (Brave by default; set `JOB_BROWSER="Google Chrome"` for Chrome). It will ask you to enable View > Developer > Allow JavaScript from Apple Events. It only reads; it never applies or messages anyone for you.

## Updating

```
hermes profile update career-agent
```

Your profile, tracker, memories, and sessions are untouched by updates.

## Things to try

- "Check https://www.forwarddeployed.fun/ for US jobs that fit me"
- "Which job should I apply to today?"
- "Next job"
- "Here's a job description, tailor my resume"
- "Why are you interested in joining <company>? Keep it to 4 sentences"
