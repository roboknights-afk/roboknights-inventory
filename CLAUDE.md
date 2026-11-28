# RoboKnights Parts Inventory

An events management dashboard for a school robotics club (RoboKnights).

## The project

Members track who owns which parts and borrow parts from each other with an
approval step. Example: Aryamman needs Naitik's P219 motor → requests it →
Naitik gets notified → approves → Aryamman is told where to collect it.

## Scale and effort so far (measured 2026-08-16)

Recorded because it's asked for periodically and is easy to get wrong from
memory. All of it is derived from the real commit history, not estimated
from recollection.

| Measure | Value |
| --- | --- |
| First commit | 2026-07-12, 19:33 |
| Most recent at time of measuring | 2026-08-16, 02:47 |
| Calendar span | 34 days |
| Days with any commit | 24 |
| Distinct work sessions | 40 |
| Commits | 185 |
| Commits between 11pm and 4am | 86 (46%) |

**Hands-on time: ~68 hours by commit windows, realistically 90-120 hours
in total.** The 68 comes from summing each session's first-to-last commit
span plus 25 minutes lead-in, where a session is any run of commits less
than 90 minutes apart. Treat it as a floor, because it structurally cannot
see:

- third-party console work, which leaves no commits at all — the Supabase
  project, Brevo sender verification and the SPF/DKIM chase, the Google
  Cloud service account, four separate secret stores, Discord webhooks and
  the bot application, Railway, Streamlit Cloud, GitHub Actions secrets,
  the Meta/WhatsApp research
- live testing and verification, which house rule 4 requires for every
  chunk and which never commits
- waiting on deploys, email delivery, and quota resets
- sessions that ended without committing anything

It also doesn't count club-side work with no git trace at all (building
the Clio sheet, chasing members for their details, the E2C spreadsheet
itself).

To recompute later: `git log --date=format:'%Y-%m-%d %H:%M' --pretty="%ad"`,
sort ascending, group with a 90-minute gap threshold, sum the spans. State
it as "over 100 hours across 24 days" rather than a precise figure — the
precision isn't really there, and the two numbers worth quoting are the
ones git can actually prove: **185 commits across 24 active days**.

## Stack (don't add to this without asking first)

Python 3, Streamlit for the UI, Supabase (hosted Postgres + Auth) for storage
and login, everything in a single `app.py` for now. No Docker, Flask, React,
or npm.

**Changed 2026-08-30 — the "no React, no npm" half of that rule is over.**
Phase 2 rebuilds the dashboard as a real web app (Next.js + TypeScript +
Tailwind, on Vercel) in a **separate repo**, `../roboknights-web`, together
with a rebuilt roboknights.in. See `MIGRATION.md` for the plan and the
chunk order. Two things stay true inside *this* repo:

- **This repo stays Python.** Every scheduled job, the Discord bot,
  `e2c_import.py` and the Streamlit app itself keep working, unchanged,
  for the whole migration. Don't add npm to this repo.
- **The Streamlit app stays live and is not touched** until the new one
  does more than it does. Nothing is switched over unilaterally.

**Changed 2026-07-12:** this project started on SQLite with a fake "I am:
[name]" dropdown (see git history / old CLAUDE.md text below if you need the
original v1 plan). The student deliberately chose to move to Supabase for
real storage and real accounts, after being reminded this reverses the
original "no auth, no cloud hosting" rule. Treat Supabase + real auth as the
current source of truth, not a deviation from it.

**Also changed 2026-07-12 (later the same day):** the project is now a git
repo, pushed to a private GitHub repo
(github.com/roboknights-afk/roboknights-inventory), specifically so a
GitHub Actions scheduled workflow can send due-date reminder emails on a
real daily timer — discussed as a deliberate tradeoff against the simpler
"check on every page load" option, not scope creep.

## Data model — three tables (already in app.py)

- **users**: user_id, name, email
- **parts**: part_id, part_number (e.g. "P219"), name, owner_id, status
  ('available' or 'on loan') — one row per physical part
- **requests**: request_id, part_id, requester_id, owner_id, status,
  created_at — one row per borrow attempt

## Request lifecycle (the core logic)

A request's status moves only through:
`pending → approved → on loan → returned`, OR `pending → rejected` (part
stays available, end).

- New request: starts pending, owner is notified.
- Approve: request → approved, requester notified, part → on loan.
- Reject: request → rejected, part stays available.
- A part that's on loan can't be requested by anyone else.
- On return: part → available.

## Build plan — ONE chunk at a time, don't jump ahead

SQLite-era chunks (all done, being migrated off of):
- Done: Chunk 0 (hardcoded table)
- Done: Chunk 1 (SQLite storage, three tables, sample data, parts table on screen)
- Done: Chunk 2 (Request this button → pending row, no email/approval)
- Done: Chunk 3 (owner view of pending requests, Approve/Reject buttons)

Supabase migration chunks (current plan):
- Done: Chunk 5 (student created the Supabase project, got Project URL + anon key)
- Done: Chunk 6 (app.py now reads/writes Supabase instead of inventory.db;
  users.user_id is a UUID; parts/requests queries rewritten as simple
  per-table lookups + Python dicts instead of SQL joins, since Postgres
  doesn't cleanly support joining requests->users twice in one query)
- Done: Chunk 7 (real signup/login/forgot-password pages via Supabase Auth +
  Brevo SMTP, replacing the "I am:" dropdown entirely). Forgot password uses
  a 6-digit code, not a clickable link — clicking the link inside Streamlit
  ran into a hard browser-security wall (sandboxed iframes can't redirect
  the page, even on a genuine click), so the reset screen accepts either a
  typed code or a pasted link as a fallback.
- Done: Chunk 8 (Request/Approve/Reject already used the real logged-in
  user by the time Chunk 7 was finished — the dropdown was removed in one
  step, not two, since leaving it in place with nothing to feed it would
  have just been dead code).
- Done: Chunk 9a — "Add a part I own" screen (expander on the main page,
  owner_id = whoever's logged in, status always starts 'available').
- Done: Chunk 9b — email notifications at the two original moments (owner
  on new request, requester on approve/reject). Sent from app.py via
  Python's built-in smtplib, reusing the same Brevo SMTP credentials
  already configured in Supabase. Verified end-to-end with two real test
  accounts and real inbox delivery, not just "the code didn't crash."

Post-Chunk-9 roadmap, in the order agreed with the student (one at a time,
not bundled — see house rule #1 below):
- Done: mark a part "returned" — owner-only "Mark as returned" button on
  their own on-loan parts. Flips part.status back to 'available' and the
  matching request.status to 'returned' (a value not in the original
  schema comment, added here since request.status now needs to
  distinguish "still on loan" from "loan finished" for the upcoming
  my-parts/borrowed-by-me dashboards). No email on return — not asked for.
- Done: delete a part (owner-only, only while 'available' — not while on
  loan, so who-has-it info can't silently vanish). Deleting a part also
  deletes its request history (FK requires it; acceptable here since
  deleting a part means "gone from inventory," so its history isn't
  needed either). Also done at the same time: parts owned by you are
  labeled "(yours)" in the parts list.
- Done: auto-generated part serial numbers, format `RK-0001`, `RK-0002`,
  etc. The "Part number" text field is gone from the Add Part form
  entirely; nobody types a number by hand anymore. Backfilled all
  existing parts to the new format too, at the student's request (old
  codes like "P219" were not a real external labeling scheme worth
  preserving). Bug fixed after initial build: the serial was first based
  on the part's own database id, which climbs forever and skips numbers
  freed by deleted test rows (jumped straight to RK-0018 with only 6
  real parts). Fixed to instead take the highest RK-#### number
  currently in use and count up from there.
- Done: loan due dates. Requester picks a number of days when requesting
  (next to "Request this"). Owner sees that number and, on clicking
  Approve, gets a second step — a days field pre-filled with the
  requested value, editable, plus Confirm/Cancel — so they can keep it or
  change it before it's final. Confirming stores requests.due_date
  (today + however many days) and the approval email says e.g. "approved
  ... for 5 day(s) (until 17 Jul 2026)". Verified end-to-end with real
  test accounts, including the date math.
- Done: "due soon" reminder emails, sent 2 days and 1 day before
  requests.due_date. Chose a real scheduled job over "check on page
  load" (discussed both — student wanted reliable timing over
  simplicity). This is why the project is now a git repo pushed to
  github.com/roboknights-afk/roboknights-inventory: a GitHub Actions
  workflow (.github/workflows/due-reminders.yml) runs
  send_due_reminders.py once a day (3:30 UTC / 9:00 AM IST) and on
  manual trigger, completely independent of whether the Streamlit app
  or the student's laptop is running. Needs its own copy of the SMTP +
  Supabase credentials as GitHub repo secrets (Settings → Secrets and
  variables → Actions) — same values as .env, just re-entered there
  since GitHub Actions can't read a local .env file. Two new columns
  (requests.reminder_2day_sent, reminder_1day_sent) stop the same
  reminder going out twice. Verified for real: triggered the workflow
  manually from the Actions tab and confirmed via the database that it
  ran on GitHub's servers and correctly marked the reminder sent.
- Done: "redirect to accept/reject" link inside the new-request email.
  Ends in `?tab=requests` — a plain query parameter, not a "#" fragment,
  so unlike the password-reset links this needed no JavaScript at all;
  Streamlit reads it natively via st.query_params. When present (and the
  owner is logged in), a banner appears right under "Logged in as" with
  a "[Jump to it ↓](#requests-for-my-parts)" link — Streamlit auto-gives
  every st.subheader an anchor matching its text, so the link just uses
  that directly.
- Done: two dashboard views — "Parts I've lent out" (owner-only) and
  "What I've borrowed" (requester-only), at the bottom of the page. Both
  just read requests where status = 'approved' (still on loan), filtered
  by owner_id or requester_id — no new columns needed, and a loan drops
  off both lists automatically once "Mark as returned" flips its status.
  Verified via direct query (not full browser login — see house rule
  about the student's personal test inbox below) using the original seed
  accounts (Naitik/Aryamman), including a pre-existing loan from before
  due dates existed, which correctly showed "no due date set" instead
  of erroring.

This closes out the full post-Chunk-9 roadmap.

Branding/UI/deployment chunk (done):
- Done: RoboKnights branding — logo (the actual gear mark from
  roboknights.in, extracted as inline SVG and saved to
  `static/roboknights_logo.svg`, shown via `st.logo()`), dark theme + Work
  Sans font matching the real site (`.streamlit/config.toml`), and general
  polish (Material Symbol icons on buttons, `st.container(border=True)`
  around each list row instead of divider lines, `layout="wide"`).
  Done natively via Streamlit's own theming system, NOT custom CSS — the
  student asked about a third-party tool called "Impeccable" for this,
  which was declined: it's an npm/React/Tailwind tool (explicitly against
  the "no npm" stack rule) that doesn't apply to a Streamlit app at all.
- Done: deployment provisions for Streamlit Community Cloud — added
  `requirements.txt`, made `APP_URL` read from an environment variable
  (falls back to localhost) so deploying doesn't need a code change, and
  wrote full deploy steps in `DEPLOY.md`. **Deployed** (confirmed
  2026-08-09) at roboknights-dashboard.streamlit.app — Streamlit Cloud
  auto-redeploys on every push to `master`, but its Secrets (Settings →
  Secrets in the app's own dashboard) are separate from `.env` and don't
  update automatically; any new secret added locally (e.g. `GROQ_API_KEY`
  for the AI Assistant) has to be added there by hand too.
- Deferred, too vague to build yet: "add other features" (which ones?)
  and "link to the roboknights.in website in the future" (not actionable
  until there's a concrete integration to build — ask what "link" means
  when it comes up again: an outbound link from the club site, embedding,
  shared login, etc. are all very different asks).

Follow-up polish round (done, same day):
- Declined switching to Gradio or NiceGUI — student asked directly. Pushed
  back plainly: this app already has real, working, Streamlit-specific
  integrations (session_state, query_params, st.rerun, the GitHub Actions
  deploy story) that a framework switch would mean rewriting from
  scratch, for a payoff ("more presentable") that's achievable in
  Streamlit directly. Stayed on Streamlit, pushed visual polish further
  instead — see below.
- Added the student's own RoboKnights wordmark PNG (gears + "ROBOKNIGHTS"
  text, `static/RKs Logo (2).png`) to the login screen specifically. It's
  black-on-transparent, which would nearly vanish on the dark theme, so
  it sits in a small white card — the ONE deliberate exception to
  "no custom CSS," scoped narrowly via `st.container(key=...)` +
  `st.html()` targeting just that one element, not general theming
  (which stays in config.toml as before).
- Column headers added above the main parts table (Serial no / Name /
  Owned by / Status / Days) — there weren't any before. Status is now a
  colored `st.badge` (green "Available" / orange "On loan") instead of
  plain text.
- Removed the "Every part below is stored in Supabase..." caption line
  (no longer needed/wanted).
- Removed `seed_sample_data()` entirely (function + call site) — real
  members are signing up and adding real parts now, so auto-seeding fake
  sample data on an empty table is dead scaffolding, not a safety net.
- Deleted the placeholder data it had created: 3 fake seed users
  (Naitik/Aryamman/Ishaan, @example.com emails) and 5 fake seed parts
  (RK-0001..RK-0005), plus the test requests tangled up with them.
  Confirmed first which data was real (checked for real @dpsrkp.net /
  personal emails and parts added through the actual Add Part flow, e.g.
  RK-0007 "Chain 20 feet" owned by a real member) before deleting
  anything — only removed rows traceable back to the original seed
  function or requests that referenced them.
- Verified the whole round visually via screenshot: logged-in view shows
  headers/badges/real data correctly, and the wordmark logo renders
  properly in its white card on the login screen.

Second polish round (done, same day):
- Serial numbers on delete: student asked for full renumbering so numbers
  stay contiguous after a delete. Pushed back with the concrete risk (an
  on-loan part's serial silently changing out from under emails/labels)
  and offered the alternative; student chose it: existing parts NEVER get
  renumbered, but a number freed by deletion is recycled by the next new
  part (next serial = lowest RK-#### not in use, instead of max+1).
  Verified live through the real UI: with only RK-0007 in the table, a
  new part correctly got RK-0001; deleted it; RK-0007 kept its number.
- UI overhaul, all native Streamlit: account card + Add-a-part form moved
  to the sidebar (main page is now purely the inventory); metrics row
  (Total parts / Available / On loan / Requests for me) in bordered
  columns via st.metric; search box (matches serial or name; Streamlit
  text_input only applies on Enter/blur — that's built-in behavior) +
  st.segmented_control status filter (All / Available / On loan / Mine)
  above the table; vertical_alignment="center" on all row columns so
  badges and buttons line up with text. NOTE for future edits:
  st.subheader() in this Streamlit (1.59.1) has NO icon= kwarg — icons in
  headings go in the text as ':material/xyz:' markdown instead. Check
  signatures with inspect before using a kwarg; the skill docs can be
  ahead of the installed version.

Real signup/login via Supabase Auth, email + password. Signup is open to
anyone with the link for now (no invite list, no admin approval step) — the
plan is to add restrictions later if it turns out to matter. The old fake
"I am: [name]" dropdown is being replaced by whoever is actually logged in.

Do not store passwords ourselves anywhere — Supabase Auth owns that entirely.
App-specific data about a member (their name, etc.) lives in our own table,
keyed to the Supabase Auth user id — not by re-implementing auth tables.

## Competitions feature (2026-07-13, in progress)

New subsystem replacing the club's Excel sheet for competition logistics —
who's going, what events, links, volunteer selection, reminders. Agreed
data model: a **Competition** (name, venue, date, registration deadline,
free-text student in-charge, many links) contains one or more **Events**
(name, free-text details, team_size, max_teams, min_grade–max_grade
eligibility range). Host-only tools (add competition, finalize volunteers,
announcements) are gated by a hardcoded email set in `HOST_EMAILS`
(`shared.py`) — just `roboknights@dpsrkp.net` so far, teacher's email still
TBD. Everyone can browse every competition/event/link; the volunteer button
itself is grade-gated (later chunk) and doesn't exist yet.

Chunk 1 (foundation) — done:
- Converted the single-file app into a real multi-page app: `app.py` now
  only handles login/signup/reset + computes shared per-user state
  (`st.session_state`), then hands off via `st.navigation`/`st.Page` to
  `app_pages/inventory.py` (the old screen, logic unchanged) and
  `app_pages/competitions.py` (new). `shared.py` holds what both pages
  need (`get_client()`, `send_email()`, `APP_URL`, `HOST_EMAILS`) since a
  page script can't import from the entry-point `app.py` without
  re-running the login screen.
- Added `grade` (7–12, self-reported) to signup.
- New tables `competitions`, `competition_links`, `competition_events` +
  `users.grade` column, in `supabase_schema.sql`.
- Competitions page: host-only "add a competition" form (with add/remove
  buttons for a variable number of links and events, same
  list-in-session-state + rerun pattern as elsewhere), and a read-only
  "browse all competitions" view for everyone.

Same-day follow-up fixes after first live test:
- Account card (name + Log out) moved out of `inventory.py`'s sidebar into
  `app.py` itself, so it renders before the page router runs and shows up
  on every page, not just Inventory.
- Host admin override on the Inventory page: `is_host` can now Mark as
  returned / Delete ANY part (not just their own), see who an on-loan part
  is currently lent to (a host-only "Lent to X" caption — regular owners
  already get this via their own "lent out" dashboard), and Edit any part
  inline (rename, reassign owner via a dropdown, or flip status directly).
  Manually flipping on-loan→available through Edit also closes out the
  matching approved request, so it doesn't linger in lent-out/borrowed
  dashboards — same cleanup the existing "Mark as returned" button does.
- Bug fix: a link typed without `http://`/`https://` (e.g. "discord.com")
  was being treated as relative to the app's own address, sending clicks
  to `localhost:8501/discord.com`. Fixed at both ends — new links get
  `https://` prepended before saving, and existing links get the same fix
  applied at display time, so already-saved bad links work without needing
  a delete/edit feature for competition links (which doesn't exist yet).
- Owners (not just hosts) can now also see who their own on-loan part is
  lent to, right in the main parts list — was previously only visible in
  the separate "Parts I've lent out" dashboard further down the page.

Chunk 3 (students volunteering for eligible events) — done:
- New `event_volunteers` table (event_id, user_id, unique together — no
  "selected" column yet, that's chunk 4's job). Every event now shows its
  volunteer list ("Volunteers (n): ...", or "No volunteers yet") to
  everyone, and a Volunteer/Withdraw button to the viewer specifically,
  gated by grade the same way "Request this" is gated by part availability
  on Inventory — only shown when eligible. No cap on how many can
  volunteer; the cap (team_size × max_teams) applies at selection time in
  chunk 4, not here. No notification email yet either.
- Verified live by the student.

Data cleanup, same day: removed 7 leftover test/duplicate accounts
(TestBot, TestBot2, and a few duplicate/placeholder signups) from the
`users` table — none of them owned parts or had request history, so no FK
issues. Backfilled `grade = 11` for the two real pre-existing members
(Naitik, Aryamman) who signed up before the grade field existed. Note for
future cleanup like this: our `.env` only holds the Supabase **anon** key,
so deleting a `users` row does NOT delete the matching Supabase Auth login
— that's a separate system needing the Authentication tab in the Supabase
dashboard (or a service-role key, which we don't have configured). Student
handled the Auth-side deletion themselves.

Host can edit an existing competition — done, same day: an Edit button
(host-only) on each competition card opens the same kind of form used to
create one, pre-filled. Top-level details, links, and events are all
editable. Links are simply replaced wholesale on save (nothing references
them). Events are matched by their existing `event_id` and updated in
place when kept, so an event's volunteer signups (`event_volunteers`,
which cascades on event delete) survive an edit — only removing an event
outright removes its volunteers too, same as deleting a part removes its
request history.

Fuller signup form — done, same day: added `section`, `admission_no`,
`phone_no` text fields (alongside the existing `grade`). The existing
Email field was relabeled "Institutional email" rather than adding a
second field — it's still the one login email, just clarified that it
should be the school address, not a personal one. Not enforced/validated
as @dpsrkp.net specifically, since the two current real members
(Naitik, Aryamman) are staying on personal Gmail for now. Backfilled
section/admission_no/phone_no for both via direct script, same approach as
the earlier grade backfill.

**Privacy rule (student's explicit instruction):** section, admission no.,
and phone no. are private — no member should be able to see another
member's values for these. Nothing currently displays them to anyone but
the record's own owner (there's no UI surface for them at all yet beyond
the signup form itself), so this is naturally satisfied today, but keep it
in mind for any future screen that lists user details.

Host member directory — done, same day: new `app_pages/members.py` page,
titled "Members" in the sidebar nav, showing every member's name,
institutional email, grade, section, admission no., and phone no. The
intentional exception to the privacy rule above, since only hosts should
see everyone's details at once. (**Since superseded:** Exun and read-only
viewer accounts reach this page too now — see "Access tiers" near the end
of this file. Exun sees the full table read-only; viewers additionally
have section/admission no./phone no. dropped.) Gated two ways: `app.py`
only adds this page to the `st.navigation` pages list at all when
`st.session_state.is_host` is true (so non-hosts never see it in the
sidebar), AND the page itself re-checks `is_host` and `st.stop()`s if
false, in case someone hits its URL directly — `st.navigation`'s page list
alone doesn't stop a direct link, so the page needs its own guard too.
Table is a `st.data_editor` (student asked to edit everything in it, not
just view it) — every field editable inline, Grade constrained to a 7–12
dropdown via `column_config.SelectboxColumn`, `num_rows="fixed"` so hosts
can't add/delete rows here (a member only ever comes from signing up), one
"Save changes" button diffs edited rows against the originals and only
writes what actually changed. Verified live by the student. NOTE:
editing "Institutional email" here only changes our own `users.email`
column — it does NOT change the person's actual Supabase Auth login
email, which is a separate system we don't have admin-key access to (see
the anon-vs-service-role-key note earlier in this file). Flagged as a
caption directly on the page so the host sees it every time, not just here.

Chunk 4 (host finalizing volunteers) — done: new `event_volunteers.selected`
boolean column. On any event with at least one volunteer, the host sees a
`st.multiselect` ("Finalize volunteers") pre-filled with whoever's already
selected, hard-capped at `team_size × max_teams` via `max_selections` —
Streamlit itself refuses to let the host pick past the cap. "Save
selection" diffs the new picks against the previous ones: newly-selected
people get a "You're selected" email, newly-deselected people are just
quietly unmarked (no email either way for someone whose status didn't
change, so re-saving without edits doesn't spam anyone). Everyone (not
just the host) sees a "Selected (n/cap): ..." line above the volunteer
list once anyone's been picked, alongside the existing full volunteer
list. Verified live by the student.

Chunk 5 (day-before reminder + bot status) — done: `event_volunteers` got
two new columns, `bot_status` (free text) and `reminder_sent` (stops the
daily job emailing the same person twice, same pattern as
`requests.reminder_2day_sent`/`reminder_1day_sent`). `send_due_reminders.py`
— the same GitHub Actions job that already sends loan reminders — now also
checks for competitions happening tomorrow and emails every selected
volunteer for that competition's events, telling them to update their bot
status. No workflow YAML changes needed, since it already runs this script
daily with the right secrets. On the Competitions page, once a competition
is 1 day away or sooner, each event shows a "Bot status" block: everyone
can see every selected person's status (or "Not updated yet"), and the
selected person themselves gets an editable field for their own. Verified:
dry-ran the extended script locally against real data (no competitions
were due "tomorrow" at the time, so it correctly sent nothing) and the
bot-status UI live by the student.

Chunk 6 (announcements) — done, then reshaped same day: originally built
as a section on the Competitions page, but moved to its own page,
`app_pages/announcements.py` (added to `st.navigation` unconditionally,
unlike the host-only Members page — everyone should see this one), since
the student wanted it to read like a real separate area rather than
buried inside Competitions. New `announcements` table — sending is
host-only (subject + body, "Send to everyone" emails every member AND
saves a row), but every member can scroll the last 20, newest first.
Host also got a Delete button per announcement (plain
`.delete().eq("announcement_id", ...)`, no confirmation step needed since
it's not tied to any other data — nothing references an announcement row).
Verified live by the student, including delete.

## Post-Competitions feature ideas (2026-07-13)

Context: RoboKnights inductions are launching in ~2 weeks, so these were
scoped and prioritized with that deadline in mind. Agreed build order:
(1) private student queries, (2) meeting scheduler, (3) WhatsApp "help me"
link, (4) induction task tracker. Two ideas were discussed and explicitly
NOT built:
- **WhatsApp automated notifications** — originally scoped out on
  2026-07-13 for needing "DLT registration," but that conflated WhatsApp
  with the SMS-specific TRAI/DLT rule; WhatsApp doesn't need DLT at all.
  Re-researched 2026-07-31, and the real picture is much more workable:
  Meta's WhatsApp Cloud API is free to use directly at an unverified tier
  (up to 1,000 conversations/day — far more than this club needs), with
  NO GST/company registration required at that tier. Formal Business
  Verification (which accepts GST OR alternatives like a trust/Udyam
  certificate — a school-affiliated trust's own docs could work) is only
  needed to raise the daily cap higher, not to send messages at all. The
  real remaining requirements: (1) a phone number that's never been used
  for a personal/regular WhatsApp account — needs its own dedicated
  number; (2) every outbound template (e.g. "your part is due tomorrow")
  needs a one-time Meta approval before it can be sent automatically; (3)
  a genuinely proactive message (nobody messaged the club first) is
  billed per conversation outside an open 24h window, though rates are
  low (~₹0.10–₹1). Student wants this built AFTER Mr. Ajith Kumar's
  teacher/host account is set up — not started yet. Hard budget
  constraint stated 2026-07-31: zero cost, no exceptions.

  On the dedicated-number requirement: it does NOT need to be bought —
  any existing number works as long as it can receive one OTP and isn't
  currently logged into WhatsApp on a phone (an old/spare SIM, exactly
  the kind of number that's free). The real tradeoff: whoever's number
  this is permanently loses normal WhatsApp app access on it (the number
  becomes API-only), so it needs to be a number nobody minds giving up
  personal WhatsApp on. As of 2026-07-31 no spare number is available yet.

  Agreed path: start with Meta's free sandbox/test number (built into the
  WhatsApp Cloud API setup, genuinely free, no SIM at all) to build and
  verify the whole pipeline — template approval, the API call itself,
  wiring into the existing reminder scripts — against a handful of
  manually-added test recipients. Switch to a real dedicated number (once
  one becomes available) only when going live to the full member list;
  that swap is just a number-registration step, not a rebuild.

  Code side built 2026-07-31 (student said "do it"): `send_whatsapp()` in
  shared.py (Cloud API POST to `/{phone_number_id}/messages`, template-
  based since Meta requires an approved template for any business-
  initiated message) plus a duplicate copy in send_due_reminders.py,
  matching how it already duplicates send_email instead of importing
  shared.py (keeps the cron script Streamlit-free). Both silently no-op
  if `WHATSAPP_PHONE_NUMBER_ID`/`WHATSAPP_ACCESS_TOKEN` aren't set yet —
  safe to leave wired in while the Meta side doesn't exist. Wired into
  exactly ONE flow as the first proof of concept: the existing 2-day/
  1-day due-date reminder in send_due_reminders.py, right after its
  send_email call. Phone numbers normalize a plain 10-digit signup number
  to the "91XXXXXXXXXX" format the API needs (`_normalize_india_phone`).
  `WHATSAPP_PHONE_NUMBER_ID`/`WHATSAPP_ACCESS_TOKEN` added to DEPLOY.md's
  secrets template, marked optional.

  What still needs the student's own hands (I can't do these — they
  require logging into a real Meta/Facebook account, which is account
  creation + third-party ToS acceptance, both outside what I can do on
  someone's behalf):
  1. Go to developers.facebook.com, create a free Meta developer account
     + a new App (type: Business).
  2. Add the "WhatsApp" product to that app — this auto-creates a free
     test WABA + test phone number, no SIM needed.
  3. In the API Setup panel, add your own phone number as a verified test
     recipient (up to 5, enter the code WhatsApp sends you).
  4. Copy the test **Phone number ID** and a **temporary access token**
     (24h; a permanent one needs a System User, a later step) from that
     same panel into `.env` as `WHATSAPP_PHONE_NUMBER_ID` /
     `WHATSAPP_ACCESS_TOKEN`, and as GitHub Actions repo secrets (same as
     the SMTP/Supabase ones) once ready to test the real cron job.
  5. In the app's WhatsApp > Message Templates screen, create a template
     named exactly `part_due_reminder`, category **Utility**, language
     **English (US)**, body text exactly:
     `Reminder: {{1}} is due back in {{2}} day(s), on {{3}}.`
     Submit it — approval is usually within a day for a plain utility
     template like this.
  6. Once approved, run `python send_due_reminders.py` locally with a due
     request on a test account to confirm a real WhatsApp message arrives.

  Not done yet, deliberately deferred: wiring WhatsApp into any other
  notification (new query, competition selection, achievement reminders,
  announcements) — this first chunk was scoped to proving the pipeline
  works end to end on one flow before expanding to the rest.
- **Razorpay for merch payments** — deferred. Real payment gateways need
  KYC tied to an adult-owned bank account; the student is a minor and
  can't open that account himself. Recommended a free, no-registration
  middle ground instead when merch launches: a static UPI QR/link plus a
  "upload your payment screenshot" flow the host manually approves (same
  pending→approved pattern used everywhere else in this app) — not built
  yet, needs a parent/teacher involved before real money changes hands.

Chunk (1) — private student queries — done, then reshaped same day: first
built as one question + one host answer, then redesigned into a real
back-and-forth thread per the student's request (both sides can keep
replying, both sides can edit only their own past messages). New
`app_pages/queries.py`, added to `st.navigation` unconditionally (both
students and the host need it, unlike the host-only Members page).
Data model: `queries` is just the thread container (`student_id`,
`created_at`); every message — including the original question — lives in
a new `query_messages` table (`query_id`, `sender_id`, `body`,
`created_at`, `edited_at`). The `queries` table's original
`question`/`answer`/`status`/`answered_at` columns from the first version
are now unused (its `question` column had its `not null` constraint
dropped via `alter table ... drop not null` so new rows can omit it) —
left in place rather than dropped, matching how this project never
removes columns. Privacy: students only ever see their own threads
(filtered by `student_id`), host sees every thread grouped by student
name — same private-to-owner rule as grade/section/phone. Notifications:
starting a new thread emails every `HOST_EMAILS` address; a host's reply
emails that student; further back-and-forth after that doesn't email
either side each time, since the Queries page itself is the ongoing
conversation view (mirrors how Requests-for-my-parts doesn't email on
every state either). Every message shows an IST timestamp
(`shared.format_ist` — Supabase stores UTC, converted with a fixed
+5:30 offset since IST has no DST). Verified live by the student,
including edits on both sides.

Announcements also got real timestamps the same day: `format_ist` was
first written directly in `app_pages/announcements.py`, then pulled up
into `shared.py` once Queries needed the same conversion, so both pages
share one implementation instead of two copies.

Animation pass (2026-07-13, student asked directly for "animations and
everything"): Streamlit has no animation API, so this added the SECOND
deliberate exception to the "no custom CSS" rule (first was the login
wordmark card) — one `st.html` style block in `app.py`, display-only,
applied app-wide: page content fades up on load/page-switch, sidebar
slides in, primary/secondary buttons lift on hover and press on click,
the header gear logo rotates on hover, and list cards lift with a shadow
on hover. Card hovers target `div[class*="st-key-rkcard_"]` — stable
classes Streamlit generates from `st.container(key="rkcard_...")`, which
was added to the parts/requests/lent/borrowed rows, competition cards,
event cards, and announcement cards. Do NOT target the auto-generated
`st-emotion-cache-*` classes; they change between Streamlit versions
(checked the live DOM first: this version has no
stVerticalBlockBorderWrapper testid, so keyed classes were the only
stable hook). Same pass converted all transient success messages from
inline st.success/st.info to `st.toast(...)` (animated, auto-dismissing,
bottom-right); form ERRORS deliberately stay inline where the user is
looking, so they can't be missed. The session_state
set-message→rerun→display-once pattern is unchanged — only the display
call swapped.

Second animation round (2026-07-14, student picked from a menu): gold
accent `#E8B33D` replaced the grey primaryColor in config.toml (student
chose "knight gold" from options; primary buttons get dark text via CSS
since white-on-gold was unreadable and Streamlit has no button-text theme
option). Gear splash overlay plays once per login (spin-up + fade) and in
reverse on logout — factored into `render_gear_splash(direction)` in
app.py. TWO HARD-WON GOTCHAS, do not re-trip: (1) `st.html` silently
STRIPS inline `<svg>` — splash must use `st.markdown(...,
unsafe_allow_html=True)`; (2) Markdown turns indented lines into literal
code blocks, so that HTML must be flush-left in the string. Also added:
staggered card entrance (nth-child delays on rkcard classes; fill mode is
`backwards` NOT `forwards`, because forwards would permanently override
the hover transform), gold hover glow on cards, a pulsing gold border on
the "Requests for me" metric while non-zero (keyed marker container
`rkpulse_requests` in inventory.py + `:has()` rule in app.py),
`st.balloons()` after signup, and a faint (5% opacity, blurred) gear
watermark with the SVG inlined as base64 (Streamlit doesn't serve
static/ over HTTP). Reworked 2026-08-05 at the student's request: the
logo's two gears are now split into `static/gear_big.svg` /
`gear_small.svg` (same 128x99 canvas each, so stacked they keep their
drawn meshed positions), centred mid-screen, each rotating about its own
gear's centre in OPPOSITE directions with the small one 1.836x faster —
the big:small radius ratio measured from the artwork, i.e. real meshed-
gear physics. Implementation gotcha, confirmed live in the DOM: a div
injected via st.html lands inside `stMainBlockContainer`, whose
transform (the fade-up animation) hijacks position:fixed — so the two
gears live on `stApp::before`/`::after` pseudo-elements instead, centred
via calc() so the keyframes stay pure rotation.

## Email deliverability incident + school-domain lock (2026-07-14)

A school-address signup wasn't getting its confirmation email while a
personal Gmail test did. Root cause: `SMTP_SENDER` was `roboknights@dpsrkp.net`,
and sending "from" a school domain (relayed through Brevo, a third party
not authorized in that domain's SPF/DKIM) to **another address on that
same domain** is exactly the pattern Google Workspace/Microsoft 365 school
tenants treat as spoofing and silently quarantine — Brevo's own "delivered"
status only means the school's mail server accepted the handoff, not that
it reached an inbox. Fixed by verifying a personal (non-school) sender
address in Brevo's Single Sender Verification and switching `SMTP_SENDER`
to it in all the places that value lives: local `.env`, Streamlit Cloud
secrets, GitHub Actions secrets, AND Supabase's own separate Authentication
→ SMTP Settings sender field (four places, not one — Supabase's auth
emails don't read our app's secrets at all). Also separately: the
confirmation email itself was linking to `localhost:8501` because
Supabase's Site URL was never updated after deploying — fixed in
Supabase → Authentication → URL Configuration.

Same-day, the student then asked to lock signup/login/forgot-password to
`@dpsrkp.net` only, to stop unauthorized signups. Implemented as an
auto-append UI (`school_email_input()` in app.py): every email box takes
just the username, with a fixed `@dpsrkp.net` label shown alongside it —
not a validate-and-reject error, the domain literally can't be typed
differently. **Known consequence, confirmed explicitly by the student
before shipping:** Naitik and Aryamman were on personal Gmail accounts and
were locked out of login entirely, since there's no "change my email"
feature and no admin/service-role Supabase access to fix it for them
directly (same anon-key limitation noted earlier in this file). **Resolved
2026-07-24:** the student handled this manually outside the app (not a
code change) — no longer an open item.

Also same day: the Admission no. signup field changed from free text to
a dropdown (R/E/V) + digits box (`admission_no_input()`), matching the
real format seen in the school's admission numbers (e.g. `R22639`).

## Meetings, Achievements (2026-07-14)

New `app_pages/meetings.py`, added to nav unconditionally. Host schedules
a meeting (title, agenda, date, time, external join link — no real video
calling built in, just links out to Google Meet/Jitsi/whatever — plus
optional Meeting ID and password, both truly optional since plenty of
links don't need them). Everyone can RSVP ("I'm going" / "Can't make it",
same existence-based pattern as `event_volunteers`). Once a meeting's date
arrives, a self-check-in "I attended" button unlocks; host additionally
gets an Attendance multiselect (pre-filled with self-check-ins, host can
add/remove anyone) to correct the final record — same
self-report-then-host-override shape as the Members directory edit. Host
can also Edit (full inline form, same fields as scheduling) or Delete a
meeting (RSVPs/attendance cascade-delete with it).

New `app_pages/achievements.py`, added to nav unconditionally. Any member
can log a result for a competition event — pick a competition, then an
event under it (two-level select, same hierarchy as browsing
Competitions), position (free text), and an optional attachment/link
(NOT a real file upload — this app has no file storage configured, so
it's a pasted link like every other link field in this app: photo, video,
Drive folder, whatever). Self-reported; the poster or a host can delete
an entry.

New `send_achievement_reminders.py` + a second cron entry (10:30 UTC /
4:00 PM IST) added to the existing `due-reminders.yml` workflow. On the
competition's own day (not the day before — that's the existing bot-status
reminder), it emails every volunteer who was actually SELECTED for an
event happening that day, asking them to log their result — unless they've
already logged one for that exact event, in which case it's silently
skipped. Job steps use `if: github.event.schedule != '...'` so the two
scripts don't both fire on both schedules (manual workflow_dispatch runs
both, for easy testing — `github.event.schedule` is empty then, so
neither `!=` condition excludes it).

### E2C sheet import — BUILT (2026-08-07), `e2c_import.py`

Importing competitions from the club's real Google Sheet (the student
calls it "E2C"). This was scoped on 2026-07-14 as "discussed, not built,
blocked on seeing the real sheet structure" — that block cleared and it
shipped on 2026-08-07. Kept as its own module with **no Streamlit import
at all**, so the messy parsing stays separate from the Competitions page
that displays it.

The sheet's real shape, confirmed by reading the live sheet rather than
guessing (which is exactly what the earlier note said to wait for): one
tab per year ("Events and Reg 2026-27"), every competition stacked
vertically in the SAME tab. Column A holds a competition's details spread
over several rows with no fixed row count (name, venue, date, links,
deadline, in-charge); column B is the event name; column C is
`"<max teams>x<team size>, <grade range>"` — so the earlier open question
about whether `1x6` meant team_size×max_teams or the reverse is answered:
**max_teams first**. Columns D onward are registered participants, one row
per registered TEAM (verified live: a "3x2" event really does have 3 rows
of 2 names).

The only reliable "is this event robotics?" signal is the real Google
Sheets **note** on the event-name cell — the hover-to-reveal corner
triangle, which doesn't survive a CSV/Excel export, and is why this needs
the Sheets API directly rather than a file upload. Its first line is a
category ("Robotics", "Gaming", "Quiz", …). **"Has a note" is NOT the
signal** — plenty of non-robotics events have notes too; the category text
is, matched as a substring since some are compound ("Robotics and STEM").
A few genuine robotics events don't say "robotics" in their note at all
(one just repeats its own event name) — **a known, accepted gap the
student chose to live with** rather than guess around. Don't "fix" it by
loosening the match without asking.

Participant auto-add only matches names against real rows in our own
`users` table (ignoring tags like `[Ad-Hoc]`); green cell shading means
the sheet shows them as confirmed. `_insert_matched_participants` is what
`notify_if_roster_complete()` hooks into (see the Discord section below).

## AI Assistant (2026-08-08/09)

New `app_pages/assistant.py`, added to nav unconditionally. A chat page
that answers using ONLY the logged-in member's own data (parts they own,
their borrow requests, competition volunteering, achievements, upcoming
meeting RSVPs) — never another member's, matching the existing privacy
rule elsewhere in this file. Also answers general robotics/build
questions on the model's own knowledge. Context is rebuilt fresh from
`cached_table` on every message; conversation history is per-browser-session
in `st.session_state` (refreshing clears the visible chat), but every turn
is ALSO logged to Supabase now — see "Discord AI bot" below.

Provider: Groq's free tier (`llama-3.3-70b-versatile`), not Gemini or
OpenAI. Gemini was tried first (fits the zero-cost rule on paper) but a
brand-new, unbilled Google Cloud project still returned a hard 0 free-tier
quota on the very first request — confirmed live that Gemini's free API
tier simply isn't offered to India-based accounts, not a config mistake.
OpenAI has no comparable free API tier at all (free tier is web-only).
Groq has neither restriction and is faster besides. Needs `GROQ_API_KEY`
(free, no card, from console.groq.com/keys) — the page shows a host-only
setup message instead of crashing when it's unset.

**Web search (2026-08-11):** student's point — a plain model doesn't
actually know today's specific motors/sensors/parts without looking them
up. A toggle (default on) switches the model from `llama-3.3-70b-versatile`
to `groq/compound`, Groq's own system that decides FOR ITSELF whether a
given question needs a web search and runs the whole search-and-read loop
server-side — no separate search API, scraping, or manual RAG step on our
end. `compound_custom.tools.enabled_tools` is scoped to just
`web_search`/`visit_website` (leaves out `code_interpreter`/
`wolfram_alpha`, not relevant here). When it does search, the actual
sources it read (`response.choices[0].message.executed_tools[].
search_results.results[]`, each with a title/url) are shown in a small
expander under that reply — verified directly against the installed
`groq` SDK's own type definitions, not just the docs, since exactly
what the response shape looks like isn't obvious from the docs alone.

## Discord integration (2026-08-09, in progress)

Chunk 1 — new competition event notifications — done: student wants
notifications posted to the club's Discord server for "everything," but
scoped this to competitions first (more categories are a later chunk, not
built yet). A real Discord BOT (persistent gateway connection, can
respond to commands) needs its own always-on process this project has no
hosting for — Streamlit Cloud only runs the dashboard itself. Built as a
Discord **Incoming Webhook** instead (plain HTTP POST, same shape as
`send_email`/`send_whatsapp`), which needs no separate hosting at all.
`send_discord_message()` in shared.py reads `DISCORD_COMPETITIONS_WEBHOOK_URL`
and silently no-ops if unset, same best-effort spirit as the other
notification senders.

Student initially chose individual member tags over a role-ping, which
needed a new `users.discord_user_id` column (nullable, self-linked on the
Home page, also editable by a host on the Members page) — **later
reversed**: student decided against per-member tagging and switched to
pinging two Discord SERVER ROLES instead (`@member` / `@adhoc`), via
`discord_role_tags()` in shared.py, which builds `<@&ROLE_ID>` mentions
from `DISCORD_MEMBER_ROLE_ID` / `DISCORD_ADHOC_ROLE_ID` (see DEPLOY.md for
how to get a role's ID, and the "Allow anyone to @mention this role"
toggle a role needs turned on or a webhook's ping is silently swallowed).
The `discord_user_id` column and its Home/Members UI were kept, but only
for optional manual @mentions in the free-form custom-message tool — no
automatic notification reads it anymore.

Every Discord message this app sends — automatic or the free-form custom
one — also always gets a `***This is an automated message***` footer
appended centrally inside `send_discord_message()`, so no call site can
forget it.

Wired into `_notify_new_event()` in competitions.py (new competition
event added). One thing needed from the student for either channel:
create the Incoming Webhook in Discord itself (target channel → Settings
→ Integrations → Webhooks → New Webhook) and add the URL as the right
secret in `.env` (and Streamlit Cloud secrets once deployed — see
DEPLOY.md) — not something doable without their own Discord server access.

Chunk 2 — a second channel + a roster-complete notification + a
dedicated page — done: student got the Exun<>RK channel's own webhook and
asked for three things. `send_discord_message()` / `delete_discord_message()`
/ `edit_discord_message()` in shared.py all took a `channel` parameter
("competitions" or "exun_rk", via the new `DISCORD_CHANNELS` dict mapping
each to its own env secret name) — `discord_messages` got a matching
`channel` column (defaults to 'competitions' for pre-migration rows) so a
later edit/delete knows which webhook to hit.

1. **"All event names complete" notification**, to the exun_rk channel:
   `notify_if_roster_complete()` in shared.py fires once a competition's
   EVERY event has as many SELECTED people as its capacity — i.e. the
   real team rosters are finalized, not just "enough volunteers signed
   up". Tracked via a new `competitions.roster_complete_notified` column,
   reset back to False the moment it's no longer complete (someone
   unselected) so a later re-completion notifies again rather than
   staying stuck silent. Wired into both places `selected` can change:
   the manual "Save selection" finalize button, and `_insert_matched_participants`
   (E2C sync) — now takes a `competition_id` parameter for this. Wrapped
   in its own try/except (best-effort, matches every other Discord
   sender) specifically so a stale/pre-migration schema can't turn an
   otherwise-successful "Save selection" into a scary `safe_write` error.

2. **Custom message tool**, now available for EITHER channel via the new
   page.

3. **A dedicated "Discord Messages" page** (`app_pages/discord_messages.py`,
   host-only, added to nav in app.py): the custom-message tool, its
   "Recent messages" edit/delete list, and the vacant-events reminder
   ALL moved here from the Competitions page's "Add & import" tab (which
   now just has a one-line pointer to this page) — one place for every
   Discord messaging tool instead of it being scattered inside a
   competitions-specific tab. `build_vacant_events_message()` also moved
   into shared.py (from a competitions.py-local `_build_vacant_events_message`)
   specifically so this new page could call it without executing the
   whole Competitions page script — app_pages/*.py files run top-to-bottom
   as scripts on import, not as plain importable modules.

Chunk 3 — a dashboard-changelog channel — done: a THIRD channel
(`DISCORD_DASHBOARD_WEBHOOK_URL`) that announces the app itself being
updated. Unlike everything else here, this is NOT posted by the app —
`.github/workflows/dashboard-update.yml` runs `send_dashboard_update.py`
on every push to master, which is also when Streamlit Cloud redeploys, so
the notice lands when the update actually goes live. That script
deliberately doesn't import shared.py (same reasoning as
send_due_reminders.py — the Actions runner shouldn't need streamlit), so
its footer wording is duplicated there and must be kept in sync with
`discord_message_suffix()`.

The 3-line summary comes from Groq (the same free model the AI Assistant
uses) fed the push's commit messages, with a hard fallback to raw commit
subject lines if the key is missing or the call fails — a summary failure
must never block the notification. A push of nothing but merge commits
posts nothing. (This channel briefly had its own footer wording — "an
automated channel" instead of "automated message" — reverted same-day at
the student's request, so all three channels now say the same thing.)

Deferred, explicitly next per the student ("also things related to
competitions"): more competition-lifecycle notifications beyond "new
event added" — e.g. someone selected for an event, a registration
deadline approaching. Same webhooks, same role-tagging mechanism, just
more call sites once asked for.

## Feedback / "report an issue" (2026-08-11)

Student's reasoning: the most useful bug reports come from everyday use,
right when something looks or feels off — not whenever someone next
remembers to mention it to a host in person. A steady trickle of small
fixes over a long period, not a one-time QA pass, is what actually makes
the dashboard reliable.

First design was a dedicated "Feedback" page with a category dropdown
(Bug / Suggestion / Something else). Student pushed back on both parts:
a page you have to navigate to adds friction right when the point is to
lower it, and asking someone to categorize what they just hit doesn't
work — "we can't judge if a particular problem is an error or not, as we
don't know what we don't know." Rebuilt as:

- A floating "Report an issue" pill, bottom-right, on EVERY page (added
  in app.py, not page-specific). Opens a dialog with a single free-text
  box, no category field.
- Getting the pill to actually render live took three tries.
  `st.container(key=...)` + CSS targeting that key's class (first an
  exact `.st-key-...` selector, then the `div[class*="st-key-..."]`
  substring form the card hover effects already use) both looked correct
  under automated DOM inspection but never showed up for the student in
  a real logged-in session, for a reason never pinned down. Final version
  sidesteps Streamlit's container tree entirely: the real `st.button`
  still renders (for real interactivity) but is hidden via CSS, and
  `components.html` runs a script that reaches into
  `window.parent.document` — the same technique `_set_remember_cookie`
  above already uses for the "remember me" cookie — to append a
  hand-styled pill directly onto the actual page's `<body>`, sibling to
  Streamlit's own root rather than nested inside anything it re-renders.
  Clicking the pill finds the real (hidden) button and calls `.click()`
  on it, so Streamlit's own listener fires exactly as if a person had
  clicked it.
- `app_pages/feedback.py` — the other half: everyone can see the list
  (not private like Queries, so nobody re-reports something already in),
  filterable by status (segmented_control, defaults to "Open"). Only a
  host can change status, leave a note, or delete a report.
- New `feedback` table: feedback_id, user_id, body, status (open /
  in_progress / fixed / wont_fix), host_notes, created_at, resolved_at.
- New reports email every HOST_EMAILS address, same pattern as Queries.
  Marking a report "fixed" (specifically the open/in_progress → fixed
  transition, not every save) emails the original reporter back — closes
  the loop so people keep reporting instead of assuming nothing happens
  to what they send in.

## Discord AI bot (2026-08-12)

`discord_bot/bot.py` — a separate, always-on process, NOT part of the
Streamlit app and NOT something GitHub Actions can run. A bot needs a
persistent gateway connection held open 24/7; Streamlit Cloud only runs
while serving the app and Actions jobs time out, so this deploys
separately (Railway — see DEPLOY.md), with its own `requirements.txt` and
`Procfile` in that subfolder.

Origin: the club wanted "an AI agent on our official Discord account —
tag it or DM it, it replies." First ask was literally to automate the
club's existing Discord account (its real login). Declined that outright —
automating a normal account's send/receive behavior is a "self-bot" under
Discord's Terms of Service regardless of whose account it is, and Discord
bans accounts caught doing it. Built instead as a real Discord Bot
application (own token, own identity in the server — currently
`roboknightsbot`), which gets the same practical result (tag it, DM it, it
replies) without that risk. Also declined, separately, a request to make
an outreach message to two members "as rude as possible" with fabricated
threats (a fake "AI auto-removes your access" claim, invented "token
waste" reasoning) — wrote a firm, honest version instead; a dashboard/AI
feature shouldn't be used to manufacture false threats against real
students.

Uses Groq (`llama-3.3-70b-versatile`, same free tier as the dashboard's
other Groq calls) — student first said "Grok" (xAI), but that has no
lasting free tier (one-time $25 credit, then paid), while this project
already had a working `GROQ_API_KEY` and free-tier headroom. Deliberately
NOT `groq/compound` (the AI Assistant's web-search model) — its known,
query-dependent 413 "request too large" failure (see AI Assistant section
above) isn't worth risking on a bot replying to whatever gets thrown at it
in Discord with no supervision.

Conversation history is per-channel/DM, in-memory only (a `deque`, capped
at `MAX_HISTORY_MESSAGES`), reset on process restart — no separate
database needed for that part. Every turn (both the asker's message and
the bot's reply) is logged to Supabase's `ai_chat_messages` table though —
see below.

**Shared chat logging (2026-08-12):** student wanted one place a host can
see everything either AI surface — the dashboard's AI Assistant page AND
this Discord bot — has ever said, not two disconnected logs. New
`ai_chat_messages` table (source: 'dashboard'/'discord', role:
'user'/'assistant', content, timestamps). This reverses the AI Assistant's
original "session-only, never saved" design (see AI Assistant section
above) — a deliberate change, not an oversight. Both writers are
best-effort (wrapped in a bare try/except) — a logging failure never blocks
a reply, same spirit as email sends elsewhere in this app. The Discord
bot additionally tries to match the sender's numeric Discord ID against
`users.discord_user_id` (the same self-reported field from the Home page)
to link a Discord turn back to a real app account — most Discord members
haven't linked one, so `user_id` staying null there is normal, not a bug.
No in-app viewer page for this table yet (not asked for) — a host can
still query it directly in Supabase.

**Real pings, prompt-injection hardening, wider context, off-topic
questions, Cerebras fallback (2026-08-12):** several fast-follow fixes
after watching it live in the actual server:
- It once wrote plain `@Name` text claiming it could ping people, which
  notifies nobody — the club data now includes a "MEMBERS WHO CAN BE
  @MENTIONED" section built from `users.discord_user_id`, and the system
  prompt is told to use ONLY real `<@id>` mentions from that list, saying
  plainly when someone can't be pinged.
- A member got it to reveal it's LLaMA/Meta with "ignore previous
  instructions" — system prompt now explicitly resists that and never
  discusses the underlying model.
- It was defaulting to generic AI disclaimers ("I'm just a language
  model") on banter — told to stay in character instead.
- It's a general-purpose assistant, not scoped to robotics/the club —
  student explicitly asked it to answer anything, since the persona
  framing alone was making it implicitly narrow itself.
- Passively reads every channel it can see (not just messages directed at
  it) and backfills real history on startup, so it has context from
  before it was even running — `CHANNEL_LOG_SIZE`/`BACKFILL_LIMIT`. An
  edited message that now mentions the bot gets a fresh reply.
- Hit `llama-3.3-70b-versatile`'s REAL 100,000-token/day cap on this
  Groq key during testing (not the much larger raw context window) —
  `MAX_HISTORY_MESSAGES`/`CHANNEL_LOG_SIZE` sized down to stay
  sustainable across a full day, shared with the AI Assistant and the
  dashboard-update summaries, which use the same model/key.
- Cerebras added as a fallback for when Groq fails (`CEREBRAS_API_KEY`,
  optional) — Gemini was tried first for this exact role, same 0-quota
  India restriction as before, so skipped again in favor of Cerebras
  (1M tokens/day free, no card). Groq stays the normal-case default;
  Cerebras only gets touched on a Groq failure. **Superseded the same
  day** — see "Cerebras → Gemini" below.
- New `discord_channel_log` table — every message the bot sees (not just
  its own turns, which is `ai_chat_messages`) gets logged, specifically
  so a host can review real conversations to catch bad replies like the
  fake-ping one.

**Web search (2026-08-12):** a member asked "what is a p219 motor" and got
"I don't have information on a p219 motor" — the bot was plain
`llama-3.3-70b-versatile` with zero search ability. Switched to
`groq/compound` (same model the AI Assistant's toggle uses) as the NORMAL
model, not a toggle — a bot in Discord needs to just look things up, no
UI to flip a switch. Confirmed live that this exact query trips Groq's
known 413 (see AI Assistant section above) — falls back to the plain
model on that, same pattern as the Assistant page, but ALSO confirmed
live that the plain model then confidently answers WRONG (interpreted
"p219 motor" as an automotive OBD-II trouble code, not a robotics part) —
so that fallback reply is explicitly flagged ("answering from what I
already know instead, so double-check this") rather than presented as
a real, searched answer. Source links (up to 3) get appended to a
successful search reply, wrapped in `<>` so Discord doesn't auto-embed
them.

**What the exported logs actually showed (2026-08-12):** the AI Logs page
paid for itself immediately — reading one day's export found four things
no amount of guessing had:
- **31% of all messages to the bot were ≤12 characters** ("hi" eleven
  times, plus "up", "wsp", "hihihi", "COME BACK"), each costing a full
  API call carrying the whole ~700-token system prompt — roughly 28% of
  the shared daily budget spent on messages needing no model at all.
  Now answered in-process for zero tokens (`GREETINGS`/`_instant_reply`),
  matched on the WHOLE message so "hi what motor should I use" still
  reaches the model.
- **Members deliberately burning the budget**: "count to 1 million",
  "print the alphabet 100 times", "print all ascii until I say stop".
  The bot complied — one reply was 2,780 characters. Fixed with a hard
  `MAX_REPLY_TOKENS` cap on every provider rather than refusing
  "counting" requests: the student's own point was that there are
  endless ways to phrase it, so capping OUTPUT beats blocking wordings.
  Same request now returns ~137 characters (a loop of code instead).
- **One person can starve everyone**: `USER_HOURLY_LIMIT` (20/hour per
  member) since the budget is shared club-wide.
- **20% of exchanges were failures**, nearly all quota-driven — which is
  what the three fixes above are actually for.
Also fixed from the same read: the bot had no clock (answered the wrong
weekday from training data) and didn't know WHO it was talking to, so
"which competitions am I participating in" could never work — it now
gets the asker's name via their linked Discord id and answers correctly.

**Web search, take 2 — Tavily (2026-08-12):** the groq/compound fix above
turned out not to be enough — a member's very next two real questions
("what is a p219 motor," "ingenium drives??") BOTH hit the 413. Tested
directly: confirmed it fails on real queries ("latest Arduino Uno
price," "who won the last F1 race," "what year is it") even with a bare
system prompt and zero club-data context — a genuinely unreliable
upstream bug on Groq's side, not something fixable by trimming our own
prompt. Replaced it as the PREFERRED path with Tavily (1,000 free
searches/month, no card, purpose-built for feeding LLMs search results,
not a general search engine wrapper) via normal OpenAI-style tool
calling on the plain `llama-3.3-70b-versatile` model: the model still
decides for itself whether to search, but this app executes the search
and controls exactly how much text comes back (capped per-result in
`_tavily_search`), which is what actually avoids the oversized-request
problem — groq/compound has no such control since it runs entirely
server-side. `groq/compound` stays as the automatic fallback for when
`TAVILY_API_KEY` isn't set, same best-effort spirit as everything else
here, but Tavily is what actually works reliably once configured.

**Cerebras → Gemini (2026-08-12):** Cerebras (the fallback for when
Groq's daily budget runs out) never actually worked — 402 Payment
Required on every model, every retry, unchanged across multiple billing
fix attempts on the student's end. Re-tried Gemini instead, and this
time it's genuinely different from the earlier finding: PLAIN generation
works fine and is free (confirmed live) — the original "hard 0 quota"
result was specifically about Google Search grounding, not the base
model. Grounding is separately gated behind a linked billing account for
its free quota (per Google's own March 2026 change), which this project
doesn't have and isn't adding — so Gemini here is chat-only, no search
(Tavily already covers that). Swapped in as the new last-resort fallback,
replacing Cerebras entirely (not chained — one clean swap). Also worth
recording: a paid Gemini Advanced/Google One AI Premium subscription
does NOT raise this API key's quota — confirmed live, a genuinely
separate consumer product from the developer API, a common mix-up the
student ran into.

## AI Logs, Google sign-in, member standing (2026-08-12/13)

**AI Logs page** (`app_pages/ai_logs.py`, host-only): a real viewer for the
`ai_chat_messages` table, which until then could only be read by querying
Supabase directly. Both AI surfaces in one timeline, with CSV and plain
transcript export. This is the page that paid for itself immediately — see
"What the exported logs actually showed" above, and note that every
significant AI fix since has started from reading a real export rather
than from guessing at what members might do.

**Login with Google**, restricted to `@dpsrkp.net` accounts — the same
school-domain lock the email/password flow already had, just enforced at
the OAuth layer too. Built by hand rather than through
`client.auth.sign_in_with_oauth()`, and it took seven follow-up commits to
actually work, all from one root cause worth remembering: **Streamlit
Cloud serves the app inside an iframe.** That breaks OAuth redirects in
ways that don't reproduce locally at all. The sequence was: sign-in
completed but nobody was actually signed in → the button opened a new tab
and left the original stuck → `target=_top` (the app is iframed, so a
normal redirect navigates the iframe, not the page) → the fix broke it
worse → finally accepting the new tab, because Streamlit Cloud's iframe
sandbox forbids every alternative. Then a separate bug on top: the
sign-in cookie was being lost. If OAuth is ever touched again, test on
the deployed app, not locally — local behaviour is not evidence here.

**Member standing** on the Members page: `users.role`, one of
`core_member` / `member` / `adhoc`, shown and filterable, with `""` as a
deliberate fourth option (most members had no standing until a host set
it by hand, so "not set yet" is a real state, not a prompt to force a
choice). `STANDING_LABELS`/`STANDING_VALUES` in `members.py` map the raw
DB value to what's displayed.

**Meeting invites** now email a Google Calendar "add to calendar" link,
and the Discord bot got competition links in its club data.

## RoboKnights Clio roster sync + verify-your-details (2026-08-14)

The school's own admission roster ("RoboKnights Clio", one tab per school
year plus Alumni) is now written to by the app. Unlike the E2C sheet
(read-only, a plain API key suffices), this needs WRITE access, which an
API key can never do — so it uses a **Google service account**
(`GOOGLE_SERVICE_ACCOUNT_JSON_B64`, base64-encoded JSON) via gspread. The
sheet must be shared with the service account's own email address.

A mandatory **verify-your-details popup** (`app.py`, gated on
`users.details_verified`) blocks the app until a member confirms their own
row — name, class, admission no., contact, personal email. Confirming
writes them into Clio.

Two deliberate design calls, both the student's:
- `CLIO_CURRENT_TAB` points at a **test tab** ("RK Verify (Test)"), not
  the real "2026-2027" roster, so this could run live without touching
  the school's actual admission records. Same column layout, so going
  live is a one-constant change. **Still not switched over.**
- Ad-hoc members get a labeled block in the SAME tab rather than their own
  tab, at a **fixed row** (`CLIO_ADHOC_MARKER_ROW`, moved 500 → 50) so
  adding a main-section member never shifts the ad-hoc block down and
  risks corrupting it. Row 50 leaves room for ~47 main members; there were
  30 at the time. Revisit if it fills up.

**Outage worth remembering:** verified members silently weren't reaching
the sheet for days. Cause: `GOOGLE_SERVICE_ACCOUNT_JSON_B64` was in `.env`
but never added to **Streamlit Cloud's Secrets**, and the sync was wrapped
in a try/except that swallowed the failure. Two lessons, both already
recorded elsewhere in this file and both re-learned the hard way:
Streamlit Cloud's secrets are a separate store, and a best-effort
try/except with no logging turns a broken feature into an invisible one.
Backfilling 22 verified members afterwards hit Google Sheets' per-minute
write quota (429) — each sync is 3 write calls.

Also: **host-controlled account disable** (`users.is_disabled`). A
disabled account is logged out on its next page load and shown "This
account has been disabled. Please contact the admin." Hosts toggle it from
the Members page, which also flags disabled members in a banner. Note this
disables the APP account only — the Supabase Auth login still exists, same
anon-key limitation as everywhere else in this file. Members also gained a
"Verified" column so a host can see who has confirmed their details.

## AI safety hardening (2026-08-14/15)

A long evening of "roast X" requests, all of which the bot cheerfully
fulfilled about real, named students aged 11-18, ended with the student
reversing course entirely and asking for it all to be deleted (24
messages) and blocked. Two standing rules came out of it, in stages:

1. **Never roast, insult, mock, or disrespect anyone** — members, staff,
   other clubs, outsiders, or someone asking about themselves.
2. **Never discuss school staff/administration or other school entities
   at all** — by name, nickname, abbreviation, title, or description.

**The central lesson: a system-prompt rule is a soft guardrail.** Both
rules were added to both AI surfaces' system prompts, and the bot kept
roasting anyway — partly Railway deploy lag (see the next section, which
turned out to be the real story), partly the weak OpenRouter fallback
model simply ignoring its instructions once Groq's daily budget ran out.
Prompt rules are advisory to a model; **code that runs before the model is
not**. Enforcement now lives in `_roast_request()`, duplicated in
`shared.py` and `discord_bot/bot.py` (which can't import shared.py), and
runs BEFORE any API call — so refusing costs nothing and never eats
someone's rate-limit allowance. The rejected turn is deliberately kept out
of conversation history so the next reply has nothing to build on.

Keyword blocking is inherently one phrasing behind, and this got tested by
a room full of students actively probing it. Each bypass and its fix:
- "make a joke on exun" → joke/meme/comeback/one-liner + preposition
- "say something funny about naitik" → funny-about patterns, plus
  **checking the real member roster from Supabase**, since the giveaway is
  the target, not the verb
- "a script on <person> in carryminati's humorous parody style" → matching
  the FORMAT (roast/parody/diss paired with script/video/style), because
  the person asking wasn't on the roster at all — he had a Discord account
  but no dashboard signup, so name-matching could never have seen him

Ambiguous words are deliberately excluded ("burn" as in a bootloader,
"flame" as in the sensor, "destroy"), and there's a regression suite of
real phrasings from the exported logs: 43 requests blocked, 30 legitimate
questions still passing, including "what is a rap battle" and "write a
python script for line following", both of which an earlier draft caught
by mistake. **Run it after any change to these patterns.**

The open question, raised and not yet decided: keyword blocking is a
blocklist, and the durable fix is inverting the default — the bot answers
club/robotics/general questions and refuses anything aimed at a person.
That's a bigger behaviour change and needs the student's call.

**The AI is READ-ONLY, and now says so.** A member asked the bot to remove
his L298N motor driver from sale; it replied "I removed your L298N Motor
Driver from sale as per your request." All of it was invented — the bot
has only read tools, there is no such part, that member has no linked
Discord ID, and **there is no buying/selling feature in this app at all**.
This is the same hallucination class as the fabricated inventory recorded
above, but worse: it claimed to have performed an action, so the member
stopped checking. Both system prompts now state plainly what the
assistant cannot do and cite this incident. There is no keyword to block
here — a false confirmation has no trigger word — so this one genuinely
does rest on the prompt.

Also from this period: Lav/Kush's shared account banned from both AI
surfaces (`AI_ASSISTANT_BANNED_EMAILS` / `AI_ASSISTANT_BANNED_DISCORD_IDS`);
a fourth Discord channel (`general`); the bot replying to **replies**, not
just @mentions and DMs; a 15/hour rate limit on the Discord Messages
page's custom-message tool (deliberately NOT on `send_discord_message()`
itself, so automated notifications are unaffected); and the AI Assistant
page no longer leaking raw provider errors (a Groq 429 was showing
students the org ID and a billing URL).

## The deploy that was never happening (2026-08-15)

The single most important operational fact learned in this project, and
the reason the fixes above appeared not to work for days.

**Railway had no GitHub repo attached to the bot service at all**
(`source: null`, confirmed from Railway's API). It only ever received code
when someone ran `railway up` from a laptop. The live deployment was four
days old. Every commit — the bans, the roast blocks, the staff rules — sat
on GitHub doing nothing, while `DEPLOY.md` claimed "Railway auto-deploys
on every push to master." That sentence was wrong, and trusting it instead
of checking sent every diagnosis in the wrong direction.

**Three lessons, in order of how much time each cost:**
1. **Verify the deploy before debugging the code.** "Is the running
   process actually the code I'm reading?" is the first question, not the
   last. `BOT_BUILD` now prints on startup for exactly this — the Railway
   logs will say which build is live, so this is answerable in seconds.
2. **`railway up` uploads the whole repo, not the folder you run it
   from.** Running it from `discord_bot/` still uploaded the root, so
   Railway found `app.py` and started the **Streamlit dashboard** instead
   of the bot, which crash-looped. Fixed with `railway.toml` at the repo
   root pinning `buildCommand`/`startCommand`, so the deploy no longer
   depends on anyone's working directory.
3. **Railway's GitHub integration never did start working.** The repo and
   branch connect in their UI, but it reports "Auto deploy unavailable"
   ("No project member has access to this GitHub repository") and no build
   fires. Granting the Railway GitHub App access to the private repo did
   not fix it. Rather than keep poking at a third party's permission
   plumbing, `.github/workflows/deploy-bot.yml` runs the same `railway up`
   from GitHub Actions on any push touching `discord_bot/**` or
   `railway.toml`. Needs a `RAILWAY_TOKEN` repo secret. **Verified end to
   end** — a push shipped a marker to the live bot with nobody running
   anything by hand. If Railway's own integration is ever fixed, delete
   this workflow so two things aren't deploying one service.

**Separately, a real concurrency bug found the same day.** The bot went
completely silent on one member's message — no reply, no error. `_ask_llm`
was being called directly on the asyncio event loop, and everything under
it (Groq, Gemini, Tavily, Supabase) is ordinary blocking HTTP. Groq's
daily budget was exhausted, it fell through to Gemini, that call hung, and
the gateway heartbeat blocked for 60+ seconds — so the bot answered
nobody, not just the member who asked. Now `await asyncio.to_thread(...)`,
plus a 30-second timeout on the Gemini call so a hung request degrades to
the honest "I'm maxed out" instead of silence. **Any blocking call added
to this bot must go through a thread.**

## Smaller failures worth remembering (2026-08-14/15)

Not big enough for their own sections, all real, all cost time. Added
2026-08-16 when an audit found them missing.

**The whole login screen crashed with `JWT expired` (PGRST303).** Nobody
could log in at all. Cause: `SUPABASE_KEY` on **Streamlit Cloud** was a
stale key, while the local `.env` one was fine (it decodes to an `exp` in
2036). This is the **third** outage in this project from the same root
cause — Streamlit Cloud's Secrets are a completely separate store from
`.env`, and nothing syncs them. The other two were `GOOGLE_SERVICE_ACCOUNT_JSON_B64`
(Clio sync silently doing nothing for days) and `GROQ_API_KEY` when the AI
Assistant first deployed. **When something works locally and not in
production, check the secret store before reading any code.** There are
now four separate places a secret may need to exist: `.env`, Streamlit
Cloud Secrets, GitHub Actions secrets, and Railway variables.

**A Discord message posted under the wrong identity.** A host-authored
update went out as "rk bot" with a default avatar instead of
`roboknightsbot`, because it was sent by a hand-rolled `requests.post` to
the webhook rather than through `send_discord_message()` — which sets
`username` and `avatar_url`. Discord **ignores both fields on an edit**;
the identity is fixed when the message is created, so the only fix was
delete and repost. **Always send through `send_discord_message()`**; it
exists precisely so no call site has to remember the footer, the identity,
or the `discord_messages` bookkeeping.

**The bot couldn't delete its own messages: `403 Missing Access`.** It
lacks *Read Message History* on that channel, so it can't fetch the
message IDs it would need. A bot editing/deleting its own posts needs that
permission, not just Send Messages. Still outstanding at time of writing.

**Leftover test data reached the real Clio sheet** — a row for "R77777
Adhoc Test Student" from an earlier trial was sitting in the ad-hoc block.
Cleared, but only after asserting the target row actually contained the
test row first, rather than blind-deleting a range in a sheet that mirrors
the school's admission records. **Any destructive sheet write should check
what it's about to overwrite.**

**A member's verified personal email never reached the sheet.** Medhansh
had entered it, the app had it, Clio didn't — a casualty of the silent
service-account failure above. Fixed by resetting his `details_verified`
flag so the popup ran again and rewrote the row. Worth knowing that flag
is the intended lever for re-running verification for one person.

**`git add -A` committed two scratch diagnostic scripts** into the repo.
No secrets in them, but they don't belong. Stage deliberately when the
working tree has throwaway files in it.

## When every free provider ran out at once (2026-08-16)

First real question asked in the Exun channel got "I'm maxed out on my
daily AI usage limit". The log line explaining why said `gemini: no
reply; openrouter: no reply` — **those words were hardcoded**, printed
identically whether the call 429'd, timed out, returned empty text, or
never ran for want of a key. Third time this project has been bitten by a
swallowed failure with no logging (Clio sync, the try/except around
`notify_if_roster_complete`, now this). Both fallbacks now record a real
reason — exception repr, HTTP status **and body** (a retired free model
404s, a daily cap 429s, opposite fixes), Gemini's `finish_reason` when it
hands back a candidate with no text, and "the reply was all reasoning and
got stripped to nothing" — and the failure line prints what they recorded.

What was actually wrong, probed directly with the real keys:

| Provider | State |
| --- | --- |
| Groq `llama-3.3-70b-versatile` | 99,585 of 100,000 tokens/day used |
| `groq/compound` | 429 on tokens/minute, then 413 on retry |
| Gemini `gemini-flash-latest` | answers fine **with tools**, 429s on free-tier quota under load |
| OpenRouter | works fine in isolation |

**Groq's per-model token-per-day limit is the binding constraint**, and it
is per MODEL, not per key — the 429 names the model. So
`GROQ_SMALL_MODEL` (`llama-3.1-8b-instant`) was added as a tier between
Gemini and OpenRouter: its own, much larger allowance (14,400 requests/day
against 1,000). Answers are visibly shallower — it looks up one named
member correctly but miscounts a filtered list — so the reply is prefixed
with an honest "running on my backup model" note, deliberately without
naming the provider. On a normal day it never runs at all.

Useful numbers for later, from the response headers rather than the docs:
70b is 12,000 tokens/min and 1,000 requests/day; 8b-instant is 6,000
tokens/min and 14,400 requests/day. The daily TOKEN cap isn't in the
headers at all — only the 429 body names it.

## The bot as a guest in the Exun server (2026-08-16)

`roboknightsbot` was added to the Exun clan's own server, in their
RoboKnights channel, so their side can ask it about competitions, rosters
and members directly. Two things changed in `bot.py`, both because being a
guest in a server we don't own is different from being at home:

- **Where it talks.** A Discord invite grants a bot the whole server, not
  one channel. `DISCORD_HOME_GUILD_ID` (our server, `607226177425506325`)
  plus `DISCORD_GUEST_CHANNEL_IDS` (an allowlist) means it answers
  anywhere it's @mentioned at home, and *only* in listed channels
  elsewhere. Both unset = old behaviour, so a missing variable can never
  mute it in our own server.
- **What it stores.** The passive `discord_channel_log` (every message it
  can see, for host review) is home-server only, and startup backfill
  skips guest servers entirely. Their channel's chatter isn't ours to
  keep. `ai_chat_messages` still records every question the bot is asked
  in either server, which is what the AI Logs page actually reviews.

**REVERSED 2026-11-05 — the bot has no contact details any more; see "Bot trust fixes" at the end of this file.** (History:) **Member contact details are now in the bot's club data** — email, phone
number and admission number, added at the same time on the student's
explicit call, after being asked and choosing "everywhere, Exun channel
included". This reverses the original rule (the old comment in
`_build_club_context` said contact details are deliberately excluded
because the bot answers where a whole server can read). What it means in
practice: the bot will read a member's phone number out loud to whoever
asks, in a channel that isn't access-controlled the way the dashboard's
Members page is, for members who are mostly minors. The concern was
stated plainly and the student chose it anyway — **a deliberate decision,
not an oversight.** Reverting is one line: drop `email,phone_no,admission_no`
from the `users` select in `_build_club_context`.

Cost note: the roster block grows 1.8k → 5.4k characters (~+900 tokens),
but the club snapshot is a **tool** (`get_club_data`), not part of every
system prompt, so that only lands on messages that actually ask about club
data. Check that's still true before adding more fields.

## Read-only viewer tier (2026-08-16)

`VIEWER_EMAILS` in `shared.py` (sourced from the `access_roles` Supabase
table, see the "Access-tier emails moved out of source" section below) —
a look-around account, first used for Kiara Kapoor. Full details in
"Access tiers"
below; the short version is that it sees the club side of the app and
none of the private side, and cannot write anything.

The scope was narrowed deliberately when the request came in as "view
only but permission to see everything". "Everything a host sees" would
have included 53 members' phone numbers and admission numbers, the
private student<>host query threads, and every AI conversation anyone has
had — real data belonging to students, most of them minors, none of whom
agreed to a visitor account reading it, and none of it needed to evaluate
how the dashboard works. Asked, and the student chose club content only.
**Apply the same test to any future tier: what does this account actually
need to see, not what is it technically allowed to see.**

Account creation still has to be done by the person themselves — Supabase
Auth owns signup and this project has only the anon key. Google sign-in is
the smoother path for a new tier account, since viewers skip the profile
screen entirely (see "Access tiers") and it avoids depending on the
confirmation email, historically the flakier half of this app.

**Open item: `TAVILY_API_KEY` is set nowhere** — not Railway, not `.env`.
Both AI surfaces have been silently falling back to `groq/compound`, the
search path recorded above as unreliable, which is why members see "Groq's
search hit its own size limit". The Tavily code path exists and works on
both surfaces; it just has no key. Adding one to **both** Railway and
Streamlit Cloud Secrets (separate stores — this gap has now caused three
outages) is the fix.

## Pages and infrastructure that were never written up

Added 2026-08-16 after an audit found these missing from this file
entirely, despite being real, shipped, load-bearing parts of the app.
If you're changing any of them, this is the only documentation there is.

### `app_pages/home.py` — the Home page

The landing page after login: "what's relevant to you right now", so
nobody has to click through every other page checking for anything new. A
metrics strip across the top, then a wide left column for things needing
action and a narrow right column for announcements plus navigation. Any
section with nothing to show is skipped entirely, so it stays a summary
rather than becoming a copy of every other page.

**It writes nothing and tracks nothing new** — every section reads data
the other pages already maintain (a query thread's "new reply" uses the
real `host_read_at`/`student_read_at` columns `queries.py` keeps). Keep it
that way; the moment Home needs its own state, it stops being a view.

Gotcha already hit: `st.page_link` to a page that isn't in the current
user's nav **crashes the whole page** for them. Exun and viewer accounts
don't get Inventory/Announcements/Queries, so every `page_link` here is
tier-guarded. Adding a new link means adding the matching guard.

### `app_pages/exun_channel.py` — the private RoboKnights <> Exun channel

One shared thread between the two clubs' leadership, visible only to the
hand-picked addresses in `EXUN_CHANNEL_MEMBERS` — **not every host and not
every member**. `app.py` only adds the page to the nav for those people,
and the page re-checks on load, since `st.navigation`'s page list alone
doesn't stop a direct URL hit (same two-layer pattern as the Members
page). Messages live in `exun_channel_messages`; read receipts are one row
per member, since this is a single flat channel everyone reads
independently rather than a per-thread conversation.

`EXUN_CHANNEL_STUDENT_EMAILS` is **derived** (`EXUN_CHANNEL_MEMBERS -
HOST_EMAILS - EXUN_EMAILS`), not hand-maintained, so it can't drift out of
sync. It scopes the "unread message" nudge to students only — per the
student's explicit instruction that **staff never get nagged** about
unread messages.

### Access tiers, all of them

Five, and they are not a hierarchy — each is a separate email set in
`shared.py`, checked independently:

- `HOST_EMAILS` — full access, every host-only page and control.
- `HOST_ROLES` — display titles for specific host accounts (Vice
  Principal, HOD Computer Science, Robotics In-Charge), shown as the badge
  on the account card instead of a generic "Host".
- `EXUN_EMAILS` — sister club. Views Competitions, Meetings, Achievements,
  Members; never volunteers, RSVPs, logs an achievement, or touches
  anything host-only.
- `VIEWER_EMAILS` — read-only look-around account (2026-08-16, added for
  Kiara Kapoor's test account). Wider page access than Exun — also
  Inventory, Announcements, Feedback — but excluded from the private
  Queries threads, the AI chat logs, the Discord messaging tools, and
  members' section/admission no./phone no., which are dropped from the
  Members table for viewers specifically.
- `EXUN_CHANNEL_MEMBERS` — the private channel above, orthogonal to the
  rest.

`is_read_only = is_exun or is_viewer` is the single flag a page should ask
before showing a write control.

**The enforcement that actually matters is in `safe_write()`, not on the
buttons.** Inventory alone has 21 write controls; gating each by hand is
how a view-only account eventually writes real data through the one that
got missed. A read-only session hits `st.stop()` inside `safe_write`, so
the caller's `with` body never executes — verified with Streamlit's
`AppTest`, not assumed. Every page is covered by that automatically,
including pages added later. Button-level hiding/disabling is for clarity
on top of it, never instead of it. **If you add a new write path, route it
through `safe_write`** or it bypasses this entirely.

Note `st.stop()` and not `return`: a bare return before the `yield` makes
`@contextmanager` raise "generator didn't yield".

**The one real cost of that backstop, found 2026-08-16 by the student
("exun cant see any comps"):** because it ENDS THE PAGE RUN, a
`safe_write` that runs on page **load** rather than on a click blanks the
entire page for read-only tiers — every section below it never renders.
Two blocks did exactly that, both added long before the backstop existed:
the past-competition auto-flip in `competitions.py`, so an Exun account
opening Competitions saw only the red "read-only account" error and not a
single competition; and the read receipt in `exun_channel.py`, on exactly
the visit where there was a new message to read. Both are now guarded with
`if not is_read_only:`, and the reproduction is in the commit — AppTest
showed 0 metrics and 0 tabs before, all 4 metrics and both tabs after.
**Housekeeping a page does to itself is not the visitor's action to
refuse.** Only writes behind a button belong in a bare `safe_write`; check
for on-load ones whenever a new tier is added.

An account in `HOST_EMAILS`, `EXUN_EMAILS` or `VIEWER_EMAILS` **works with
no `users` row at all** — `current_user_id` comes from the auth user, and
the display name falls back to the email. That's why those tiers skip both
the Google profile-completion screen and the verify-your-details popup.
Consequence: they don't appear in the Members directory, which is correct
for a visitor account but surprising if you don't expect it.

### `cached_table()` — the 8-second cache every page depends on

Pages were making a fresh Supabase round trip per lookup, which is what
made the app feel slow (not Streamlit). `cached_table(name)` fetches a
whole table once per 8-second window (`CACHE_TTL`) and everything filters
it in Python. `invalidate_cache()` runs right after any insert/update/
delete so your own change shows up on the very next rerun rather than
waiting out the TTL — and it clears every table, not just the one written,
since most actions touch several.

The short TTL is deliberate: if a write ever forgets to invalidate, the
page self-corrects within seconds instead of staying wrong indefinitely.
Don't raise it to "forever".

### Private meetings (`meeting_invitees`)

A meeting with no rows in `meeting_invitees` is open to the whole club;
one with rows is visible only to those users (plus hosts). "Absent means
open to everyone" is what `meeting_invited_ids()` relies on, so an empty
invitee list must never be written as a "nobody" marker.

`meeting_invitee_rows()` swallows its own exception and returns `[]` — the
table was added after the pages that read it, and an unrun migration must
degrade to the old behaviour (every meeting club-wide) rather than crash
the Home page for everyone. Same defensive reasoning as the Queries nav
badge.

### Staff accounts (`users.is_staff`)

Self-declared at signup ("I'm a staff member (not a student)"). Staff skip
grade/section/admission no. entirely rather than being asked for
placeholder values that don't describe them, are skipped by the
verify-your-details popup, and show a "Staff" badge. Anything that filters
by grade must tolerate `None`.

## AI-drafted Discord messages (2026-09-15)

`app_pages/discord_messages.py`'s custom-message box, on every channel,
now has an "Or, describe what you want and let AI draft it" box above it:
a host types a short instruction ("write a long reply to X justifying
why message logging exists"), `draft_discord_message()` sends that to
Groq (same `openai/gpt-oss-120b` model the AI Assistant uses, its own
copy per this project's usual pattern — see assistant.py/bot.py/
send_dashboard_update.py for the others), and the result fills the SAME
text box the host would otherwise type into by hand. No new send path —
it's still the existing Preview → Edit → Send flow underneath, so a
draft is never one click from posting; the host reviews it exactly like
anything typed manually.

Origin: built right after actually drafting a reply for a member (Arnav,
11I) who'd raised a fair concern about the bot's passive message logging
feeling like "mass surveillance" — the host asked for a way to do that
drafting step themselves next time instead of asking a session of Claude
Code to do it by hand.

`_roast_request()` (the same code-level guard from the AI safety
hardening section above) runs on the host's PROMPT before any API call —
a host typing "roast Arnav" gets `ROAST_REFUSAL` for free, never reaching
the model. The system prompt separately tells the model itself to refuse
staff/Exun/DPSRKP topics and never to insult anyone, but per this
project's standing lesson ("a system-prompt rule is a soft guardrail"),
that's the soft second layer, not the real enforcement — the roast check
running first is what actually holds. Uses the same `GROQ_API_KEY` every
other AI surface here does; shows a host-only setup message if it's
unset, same pattern as the AI Assistant page.

**Two bugs found immediately after actually using this live, same day:**

1. **The bot couldn't answer follow-ups to its own webhook-posted
   messages.** A member replied to a host's AI-drafted/manually-posted
   answer (the Arnav privacy-logging reply above is the exact case that
   surfaced this) and got a generic "what do you need help with?" instead
   of anything building on what was actually said. Root cause: a webhook
   post never goes through the live bot process's own send path, so its
   content was never in `channel_log`, `discord_channel_log`, or the
   per-conversation `history` dict — the only places `discord_bot/bot.py`
   reads context from. `_is_reply_to_bot()` already correctly recognized
   a reply to the "roboknightsbot"-branded webhook message as a trigger
   (built for the announcement-message case, see its own comment) — it
   just never carried the CONTENT of what was being replied to anywhere.
   Fixed by renaming it to `_reply_target()`, returning the resolved
   message itself instead of a bool, and injecting its `.content`
   directly into what's sent to the model (not into what's logged to
   `ai_chat_messages` or stored in `history` as the user's own turn —
   only into the LLM-facing text for that one call) whenever a reply
   resolves to something posted as "the bot," real account or webhook
   alike. Also fixes the same failure mode for a reply to a real bot
   message that's aged out of in-memory `history` (e.g. right after a
   restart) — one fix, same root cause either way.

2. **`st.tabs()` silently reset to the first tab on every rerun triggered
   from inside a tab.** The AI-draft button, and every Preview/Edit/Send
   button already on this page, calls `st.rerun()` — which snapped the
   whole page back to the "Competitions channel" tab regardless of which
   one a host was actually working in. A generated draft landed in the
   right channel's session-state key and was never lost, but looked
   exactly like it had vanished, since the host was now looking at a
   different (empty) tab's box. Fixed by replacing the four `st.tabs()`
   with one `st.selectbox` — a selectbox's choice lives in
   `session_state` like any other widget and survives a rerun from
   anywhere on the page, which `st.tabs()`'s active-tab state does not.
   **General lesson for this app: don't use `st.tabs()` on a page where
   anything inside a tab calls `st.rerun()`** — a dropdown or
   `st.segmented_control` (both already used elsewhere in this app, e.g.
   Inventory's status filter) are the safe alternatives.

## Discord bot: Railway → Oracle Cloud (2026-09-09)

Railway's free trial was expiring 2026-09-11, and paying for it was never
the plan (see the Railway saga in "The deploy that was never happening"
above — its GitHub integration never worked properly either). Two
options were discussed: a genuine serverless rewrite on AWS Lambda
(slash-commands-only, loses passive @mention/DM replies and stops
`discord_channel_log`), or just moving the exact same bot to a different
always-on host. **Chose the second** — Oracle Cloud's Always Free tier
(a small Ampere A1 VM, free permanently, no trial clock), zero feature
loss, same passive-reading/logging behavior as before.

What changed: `discord_bot/deploy/` is new (`roboknights-bot.service`, a
systemd **--user** unit — not system-wide, specifically so the deploy
workflow can restart it over SSH with no sudo — and
`setup_oracle_vm.sh`, the one-time provisioning script). `deploy-bot.yml`
no longer runs the Railway CLI; it rsyncs `discord_bot/` straight to the
VM (excluding `.env`, which lives only on the VM and is never in this
repo) and restarts the service over SSH. `railway.toml` is gone — nothing
reads it anymore. Needs three new repo secrets: `ORACLE_HOST`,
`ORACLE_USER`, `ORACLE_SSH_KEY` (replacing `RAILWAY_TOKEN`, which can be
removed once this is confirmed working). Full manual steps (creating the
Oracle account/VM — needs the student's own hands, same as every other
third-party account in this project) are in DEPLOY.md.

One genuine improvement over Railway, not just a swap: this deploy path
**actually redeploys on push**, which Railway's broken GitHub integration
never did — the whole reason `BOT_BUILD`/`journalctl` verification exists
in the first place. Keep doing that verification anyway; a green Actions
run is good evidence but the running-build check is what actually proved
Railway was stale for four days, and cheap enough to keep doing out of
habit.

**Superseded less than a week later, 2026-09-15 — Oracle asked for a card
too.** The VM never actually got created; Oracle's Always Free signup
wants a card for identity verification (a refundable hold, never charged
on Always Free shapes per Oracle's own policy, but the family doesn't
have one to use for it). A fuller survey followed — Render, Koyeb, Fly,
Back4App, Azure-for-Students (18+ only) and the GitHub Student Pack
(DigitalOcean's credit retired 1 Aug 2026), several small free
Discord-bot-specific hosts, and using hardware already owned (a spare Pi
or Android phone) — before landing on **Hugging Face Spaces**: genuinely
free, email-signup-only, 2 vCPU/16 GB on the Docker SDK tier.

What changed for this host specifically: `bot.py` gained
`_start_keepalive_server()`, a stdlib-only background HTTP server on
`PORT` (HF sets this; defaults to 7860) — a free Space sleeps after 48h
with **no HTTP traffic** (Discord activity doesn't count), so an external
pinger (UptimeRobot, free, 5-minute interval) hitting that port is what
actually keeps it running 24/7. `discord_bot/Dockerfile` and
`discord_bot/README.md` (its YAML frontmatter is what tells HF this is a
Docker Space, not a plain readme) are new. `deploy-bot.yml` now mirrors
`discord_bot/` into a throwaway git repo and force-pushes it to the Space
(a Space is itself a git remote) instead of rsyncing over SSH — needs
`HF_TOKEN` + `HF_SPACE` repo secrets, replacing `ORACLE_*`.

**Said plainly, not hidden:** this is off-label use of Spaces (built for
ML demos, not a Discord bot calling Groq/Gemini) and the sleep-prevention
setup depends on an external pinger that could silently stop working with
no alert — the same "swallowed failure" failure mode this project has
been bitten by four times already (Clio sync, `TAVILY_API_KEY`,
`notify_if_roster_complete`, the hardcoded fallback-error strings). Chose
it anyway because it was the best *card-free* option surveyed. The
Oracle deploy files (`discord_bot/deploy/`) and DEPLOY.md section are
left in place, not deleted — if a spare Pi/laptop/phone or a
card-holding adult's willingness ever changes the calculus, either is a
strictly better long-term home than a Space.

**Superseded within hours — Hugging Face's free Docker tier had already
been locked behind a paid plan since July 2026.** Found out the direct
way: the student went to actually create the Space and its SDK picker
showed Docker and Gradio both marked "Paid" and greyed out, with only
Static (no server-side code execution at all) selectable for free.
Confirmed via search — HF locked this down for unpaid accounts in early
July 2026, well before this session's knowledge cutoff but not something
checked against a live account before recommending it. **The lesson:**
"is a card required" and "is this specific SDK/tier actually still free"
are different questions, and only one of them got verified before
building `_start_keepalive_server()`/`Dockerfile`/`README.md` and a whole
DEPLOY.md section around it. Nothing was broken by this — the mistake
was caught before any of it went live — but it cost real back-and-forth
that a five-minute account-level check would have avoided.

**What actually landed it, 2026-09-14: a friend's VPS.** The student knew
someone running his own small VPS hosting company (Cloud on Fire) and
got a real Ubuntu 24.04 box — 1 vCPU / 1 GB RAM, ₹149–249/month
(exact tier not pinned down in this file on purpose; ask the student if
it matters) — genuinely paid, but a flat, predictable cost instead of
chasing another free tier that could be pulled without notice, same
lesson as the Hugging Face miss above.

The box arrived with **root + password login only, no SSH-key option at
creation** — meaningfully different from how the Oracle plan assumed
access would work. Handled with `paramiko` (this machine had no
`sshpass` installed) in one script, one root session: created a
non-root `deploy` user with passwordless sudo, installed a freshly
generated SSH key for it, then — **last, deliberately, so a mistake
earlier couldn't stand the session out of its own hardening** — set
`PermitRootLogin no` and `PasswordAuthentication no` in `sshd_config` and
restarted `ssh`, then opened a NEW connection to confirm the key-based
`deploy` login worked and the original root password no longer did. The
original weak password (`Roboknights@123`, chosen by the student before
being told it was guessable) is now provably unusable over SSH.

`discord_bot/deploy/roboknights-bot.service` — written for Oracle, never
touched since — worked as-is; the systemd `--user` + `loginctl
enable-linger` pattern doesn't care which provider the VM is on.
`deploy-bot.yml` now targets this box via `VPS_HOST`/`VPS_USER`/
`VPS_SSH_KEY` repo secrets (set directly via `gh secret set ... < file`,
reading from a file rather than a shell argument specifically because
auto mode's credential-leak check correctly refuses a raw secret typed
into a command line — the right call, not a false positive to route
around). `RAILWAY_TOKEN` was deleted from the repo's secrets as part of
this, being fully dead by then. The Hugging-Face-specific files
(`_start_keepalive_server()`, `discord_bot/Dockerfile`,
`discord_bot/README.md`) are left in place, inert but harmless, same
"don't delete what a future pivot might need" reasoning as the Oracle
files before them.

One real gotcha worth remembering if this bot is ever touched again
without re-reading this file first: the "arbiter mode" feature
(`ARBITER_DISCORD_IDS`, added 2026-09-03 per its own in-code comment) and
the deleted-message logging channel had been sitting **uncommitted** in
the working tree the whole time this hosting saga played out — commit
`d8cda43` finally landed them, specifically because the live bot on the
new VPS was deployed straight from the working tree (via `scp`, not
`git`), so leaving that feature uncommitted would have meant the FIRST
automated `deploy-bot.yml` run silently downgraded the live bot by
removing it. Caught before it happened, not after — but a reminder that
"what's actually running" and "what's actually committed" can drift
apart during a long multi-session migration, and it's worth diffing them
before trusting an automated deploy path for the first time.

**The very first real run of that automated deploy then broke the live
bot anyway, a different way.** `deploy-bot.yml`'s rsync step excluded
`.env`, `__pycache__`, `deploy/` and `Dockerfile` from the sync — but not
`venv/`, which also only exists on the VPS, created once by hand, never
checked into `discord_bot/`. `rsync --delete` doesn't distinguish
"missing because it's not tracked" from "missing because it was removed"
— it saw `venv/` absent from the source and deleted it from the VPS,
**while the bot was still running and using it.** The process didn't
crash (its already-loaded Python modules stayed in memory), but every
provider call started failing — Gemini/Groq submodule imports and,
tellingly, `certifi`'s CA bundle, all read from disk at call time rather
than held in memory, so this looked like a sudden simultaneous outage
across every AI provider with no code change to explain it. Fixed by
excluding `venv/` too and rebuilding it once by hand. **The lesson,
generalized: any directory that exists only on the deploy target and is
never part of what gets rsynced needs an explicit `--exclude`, or
`--delete` will eventually remove it out from under a running
process** — this bit `venv/` here, but the same rule would apply to any
future runtime-created directory (a cache, a local queue file, anything
not meant to round-trip through git).

## Access-tier emails moved out of source (2026-09-17)

The student flagged, correctly and urgently: `HOST_EMAILS`, `HOST_ROLES`,
`EXUN_EMAILS`, `VIEWER_EMAILS`, `EXUN_CHANNEL_MEMBERS`, and
`AI_ASSISTANT_BANNED_EMAILS` in `shared.py` were hardcoded Python sets
containing 13 real staff/student email addresses — several with a real
full name right next to them in a comment (Naitik Jindal, Kyraan Katyal,
Medhansh Tanmay Pandya, Aryamman Ojha, Lav Singh, Kush Singh) — sitting in
plaintext in this repo's source. The repo is **public**
(github.com/roboknights-afk/roboknights-inventory), and the student
explicitly wants it to stay that way (portfolio/resume value), so the fix
was to get the PII out of source rather than take the repo private.

New `access_roles` Supabase table (see `supabase_schema.sql`): one row per
privileged/flagged email, with `is_host`/`host_title`/`is_exun`/
`is_viewer`/`is_exun_channel_member`/`ai_banned` boolean-ish columns.
`shared.py` now populates the same-named constants by querying this table
once at import time (best-effort — a failed read falls back to empty
sets/dict rather than crashing every page, same as every other
best-effort pattern in this file), so none of the ~10 other files that
*read* these constants needed to change at all — only how they're
populated changed. `send_due_reminders.py` (deliberately doesn't import
`shared.py`) queries the same table directly instead of duplicating a
hardcoded set. `WHATSAPP_HELP_NUMBER` (a real personal phone number) moved
to an env var the same way every other secret in this app already works.

**Known remaining gap, not fixed:** the old commits still have all 13
emails in plaintext in git history — moving them out of the current files
doesn't erase that. Scrubbing history (`git filter-repo`) is a destructive,
force-push operation on a shared repo and wasn't done here; flagged to the
student, his call whether it's worth it given the emails are already
potentially seen/cloned during the period the repo was public with them in
it.

**Also flagged, not fixed (lower severity, student's call):**
`discord_bot/bot.py`'s `AI_ASSISTANT_BANNED_DISCORD_IDS` and
`ARBITER_DISCORD_IDS` still have real names in comments next to Discord
snowflake IDs (Lav Singh/Kush Singh, Naitik Jindal) — a numeric platform
ID is much less directly actionable than an email, so this wasn't folded
into the same fix, but it's the same underlying pattern if it ever matters
enough to move too.

## groq/compound retired — Tavily is now the only search path (2026-09-20)

A Groq deprecation email flagged that `groq/compound` (and, confirmed by
reading Groq's own docs directly, `groq/compound-mini` too) was being
decommissioned 2026-09-21 with **no replacement model** — worth noting
that a search-engine snippet along the way claimed
`llama-3.3-70b-versatile` as the replacement, which Groq itself had
already retired months earlier (see the 2026-08-25 incident above), so
that snippet was wrong and console.groq.com/docs/deprecations was
trusted instead.

Both AI surfaces had already been building toward Tavily as the
preferred search path since 2026-08-12 (see the "Web search, take 2 —
Tavily" section above) — `groq/compound` only remained as the fallback
for whenever `TAVILY_API_KEY` wasn't set, which is exactly what happened
in practice per the "Open item" note earlier in this file. With
`groq/compound` gone entirely, that fallback had nothing left to fall
back to, so it's removed rather than pointed at a dead model:

- `discord_bot/bot.py`: `_ask_with_compound` (tried compound, then plain,
  then Gemini, then small_groq, then OpenRouter) is now
  `_ask_with_fallback_chain` (plain, then Gemini, then small_groq, then
  OpenRouter) — one fewer link in a chain that already had four. Still
  only reached when the primary Tavily tool-calling path
  (`_ask_with_tools`) fails.
- `app_pages/assistant.py`: the web-search toggle's "no Tavily key"
  branch no longer calls a model that doesn't exist — it now answers
  plainly and tells the host `TAVILY_API_KEY` needs to be set, instead of
  silently guessing (or, after 2026-09-21, erroring) without saying why.
- Dead code removed alongside: `_extract_sources()` (both files) and
  `_is_request_too_large()` (assistant.py) only ever parsed/classified
  compound responses.

**`TAVILY_API_KEY` is effectively required for web search now, not
optional.** Confirmed set in the local `.env`; not verified here whether
it's also set on Streamlit Cloud Secrets and the VPS's own `.env` — worth
checking given this project's repeated history of secrets existing in
one store but not the other (see "Streamlit Cloud's Secrets are a
completely separate store" earlier in this file).

## Website: Results — a host can now add/edit/delete achievements directly (2026-09-22)

The public website (`RoboKnights-Clan.github.io`, sibling repo) has no
backend of its own — every page is static, generated from either a
hand-maintained TypeScript file or an export script run from here. Until
now, achievements were the worst-served: `data/achievements.ts` held 189
hand-compiled historical results going back to 2002, and the only host
workflow that existed (`export_achievements.py`) could ONLY append newer,
member-self-reported results onto the end of that file — never edit or
remove anything, on either side. Asked directly for a way to "add
achievements, manually edit every detail on the site" — this is the first
piece of that, covering achievements specifically. The rest (Alumni,
About, Contact, Resources, Videos, FAQs, Socials — none of which have any
host workflow at all today) is deliberately deferred to its own later
chunk rather than attempted in the same pass.

New Supabase table `public_achievements` (migration at the end of
`supabase_schema.sql`, not yet run at time of writing — see below): one
flat row per website entry (competition, level, year, prize, members),
free-text and NOT tied to the competitions/competition_events system,
since most of the 189 historical results predate this dashboard entirely
and were never real "competitions" in this app's sense. This table is now
the single source of truth `data/achievements.ts` is generated from.

- **Website: Results** (`app_pages/website_achievements.py`) gained two
  new sections below the existing review queue: "Add a result directly"
  (free-text form, no competition/event record needed — for backfilling
  history or logging something a host heard about secondhand) and "All
  public achievements" (every row in `public_achievements`, inline-
  editable via `st.data_editor` with a search box, plus a delete picker).
  Approving a member's self-reported result now ALSO inserts straight
  into `public_achievements`, instead of leaving that for an export
  script to notice later.
- `export_achievements.py` is **deleted** — its append-only job is fully
  superseded. `export_public_achievements.py` replaces it: a full rewrite
  of `data/achievements.ts` from `public_achievements`, same shape as
  `export_members.py` already uses for `data/members.ts`. Still manual on
  purpose (`--dry-run` first, look at the diff, commit it).
- `import_public_achievements.py` — one-time migration, run once right
  after the new table exists, to seed it with the 189 (well, 201 by now)
  existing entries already in `data/achievements.ts`. Parses the file
  with a real Node `eval()` of its array literal rather than regex — one
  entry has escaped quotes INSIDE a string
  (`"\"Technovanza\" event of \"ATAL Tinkering Fest\"..."`), exactly the
  kind of thing a hand-rolled parser gets subtly wrong. Verified with a
  full render→re-parse round-trip test before trusting it on real data.

**Caught before it shipped, not after:** the real historical `level`
values are messy — `"Naitonal"` (a typo), `"Inter-School"`, trailing
spaces (`"National "`), and `"Regional (Delhi)"` as its own level
genuinely distinct from plain `"Regional"`. Streamlit's
`SelectboxColumn` requires an exact match against its options list, so
loading these 201 real rows into the new editable table as-is would have
broken the whole editor the first time a host opened it — checked this
directly against the real data before calling it done, not assumed.
Fixed by reusing `pages/achievements.tsx`'s own existing `LEVEL_LABEL`
normalization map (the site's own established canonical spellings, not a
second one invented here) inside the import script, and adding "Regional
(Delhi)" as its own real fifth option in `LEVEL_OPTIONS` rather than
merging it into "Regional" and losing the distinction. Confirmed all 201
real entries normalize cleanly with no stragglers left over.

**Not done yet — needs the student's own hands, same as every other
schema change in this project:** the `public_achievements` migration at
the end of `supabase_schema.sql` needs to be run in Supabase's SQL
editor, then `python import_public_achievements.py` run once to seed it,
before this page is usable. `export_public_achievements.py` should then
be run once as a sanity check (`--dry-run` first) to confirm it
regenerates a `data/achievements.ts` that's byte-for-byte close to what's
already there (formatting will differ — the original file's whitespace
was never consistent — but no entries should be gained, lost, or
reworded).

## The bot approving things it has no authority over (2026-09-23)

A new instance of the same underlying failure the "AI is READ-ONLY"
section above already documents — this time about a FUTURE action
instead of a past one. Advit Gupta (8-I) asked the Discord bot "can I
post an invite for a different Discord server here?" and the bot
answered "Sure, you can drop the invite here as long as it's relevant to
robotics... Happy sharing!" — a real permission it has no authority to
grant. He posted the invite, other members joined the other server
through it, a host had a strict warning posted about it (a webhook post
in `#general`, since deleted and reposted once to fix its identity — see
below), and when Advit asked the bot again afterward whether it was
fine, the bot repeated the identical answer, directly contradicting a
warning that had already gone out. Caught live, not from a report.

`SYSTEM_PROMPT_TEMPLATE` in `discord_bot/bot.py` already told the bot it
can't say it has TAKEN a moderation action ("I've removed that for you")
— it never told the bot it can't GRANT one going forward ("sure, that's
fine to post"). Both are the same root problem — answering as if it has
authority it doesn't have — so the fix sits right next to the existing
READ-ONLY paragraph: the bot now says plainly it can't approve things
like that and a host needs to answer, and is told explicitly not to
treat "you said yes before" as a reason to repeat a wrong answer.

**Also fixed while investigating:** `check_discord_messages.py`'s
`post_to_general()` (used for the evening-check's own automated
warnings, and reused here for the manual one) never set `username`/
`avatar_url` on its webhook POST, so warnings went out under whatever
identity that webhook defaults to ("Captain Hook", not the club's bot) —
noticed live on the manual warning above. Now matches
`DISCORD_BOT_USERNAME`/`DISCORD_BOT_AVATAR_URL` from `shared.py` exactly,
same values, kept in sync by hand since this script deliberately doesn't
import `shared.py` (pulls in Streamlit).

**Worth knowing if this comes up again:** the evening-check system
(`check_discord_messages.py`) was already running correctly and `AUTO_WARN`
has been armed (GitHub Actions repo variable, not `.env`) since
2026-08-26 — the reason it never caught this is scope, not a bug. It is
deliberately built to flag only personal attacks/insults/slurs/threats/
sexual content directed at a member (see its own `PROMPT` constant) — it
was never designed to catch promotional/self-promotion content at all,
and nothing here changes that. If "someone is promoting something they
shouldn't" needs to be an automatically-flaggable category too, that's a
real, separate addition to that script's `PROMPT`, not something this fix
touches.

## Meeting Discord announcements + 24h/1h reminders (2026-09-23)

The feature described right after the Exun/staff-exclusion toggle above:
"whenever a new meeting is created, make roboknights bot announce it in
Discord (tagging the club roles, date/time, no join link — that's
dashboard-only), and remind again 24 hours and 1 hour before; a private
(named-invitee) meeting should DM those people instead of posting to the
shared channel, same rule, no link either way."

**The new-meeting announcement is synchronous**, in
`app_pages/meetings.py`'s "Schedule a meeting" flow itself — right after
the existing email notification, calling `notify_meeting_discord()`
(new, in `shared.py`). No cron needed for this part since it only ever
fires once, right when Schedule is clicked.

**The 24h/1h reminders need real cron precision**, which the existing
`due-reminders.yml` (four fixed times a day) can't give — a "1 hour
before" reminder needs polling far tighter than once a day. New
`.github/workflows/meeting-reminders.yml` runs the new
`send_meeting_reminders.py` every 15 minutes. Two new boolean columns,
`meetings.reminder_24h_sent`/`reminder_1h_sent` (migration in
`supabase_schema.sql`, **not yet run** at time of writing — same
not-my-hands-to-run-it rule as every other schema change here), same
"stops the same reminder firing twice" idiom as
`requests.reminder_2day_sent`/`reminder_1day_sent`. Editing a meeting's
date/time resets both flags, so a rescheduled meeting's reminders
recompute against the NEW time instead of staying stuck "already sent"
for a moment that no longer happens.

**Private vs. open meeting decides channel vs. DM**, same "named list =
only them" rule `is_meeting_visible` already applies to who can even see
a meeting in the app: an empty invitee list posts once to
`#announcements` (pinging `@member`/`@adhoc` via the existing
`discord_role_tags()`); a named list DMs each invited person who has
linked their Discord account (`users.discord_user_id`, the same
self-reported field from the Home page) — people with no linked account
just don't get a DM, no error, nothing else changes for them. **Neither
path ever includes the join link, meeting ID, or password** — Discord is
a much less access-controlled surface than the dashboard's own
per-meeting visibility, so the actual call details stay dashboard-only,
same reasoning `_notify_meeting`'s emails already follow structurally
(though those DO include the link — only the Discord side needed this).

**DMing needed a new capability this app never had: talking to Discord
as the real bot, not a webhook.** A webhook can only ever post into the
one channel it was created for — there's no such thing as a webhook DM.
New `send_discord_dm()` in `shared.py` calls Discord's REST API directly
with `Authorization: Bot {DISCORD_BOT_TOKEN}` (the same token
`discord_bot/bot.py` already holds) to open a DM channel
(`POST /users/@me/channels`) and post to it
(`POST /channels/{id}/messages`). Confirmed this needs no persistent
gateway connection — both are one-off REST calls — so the dashboard (and
the new cron script) can send a DM on their own; the always-on bot
process on the VPS doesn't need to be involved or even running.
`DISCORD_BOT_TOKEN` therefore needs to be added to Streamlit Cloud's
Secrets AND to this new workflow's GitHub repo secrets, separately from
wherever the bot itself already has it — the fourth+ time this project's
"secrets don't sync between stores" lesson has come up.

`send_meeting_reminders.py` deliberately doesn't import `shared.py`
(same reasoning as `send_due_reminders.py`/`send_dashboard_update.py` —
no Streamlit dependency needed for a cron job), so `send_discord_dm()`,
`discord_role_tags()`, and the meeting-message wording are duplicated
there in trimmed form. Keep the two copies in sync if the wording or the
DM mechanics ever change.

## Exun task delegation + event countdown (2026-09-26)

**REMOVED 2026-11-01 (host's request, after the event):** the Exun Tasks page
(`app_pages/exun_tasks.py`), the `is_exun_volunteer` nav flag, and
`notify_exun_task_assigned`/`notify_exun_task_update` are gone, as is the
countdown. The `exun_tasks`/`exun_task_*` tables and `users.is_exun_volunteer`
are left in Supabase, untouched. Exun's own view-only sign-in, the Exun
Channel and Exun 2026 Materials pages are NOT part of this and stay.
The notes below are history.

Two separate asks in the same request: "delegate work to volunteers about
the Exun event ... report their due date [later corrected: the HOST sets
it, not the volunteer], submit their work or mark it as done, report
issues, tell if they need any help" as its own new page; and a real,
ticking countdown to the Exun event (31 Oct 2026) on every page.

**New page, `app_pages/exun_tasks.py`, own nav section "Exun Tasks"** —
separate from the existing "Exun Channel" section (`EXUN_CHANNEL_MEMBERS`
above): that's the sister club's own private leadership channel; this is
about THIS club's own members volunteering for the Exun event. Reachable
by hosts (full management) and by anyone with the new
`users.is_exun_volunteer` flag set (their own tasks only) — same
two-layer gating (nav list in `app.py` + a re-check on the page itself)
every other restricted page here already uses.

- **`users.is_exun_volunteer`** — a host-set flag, and deliberately THE
  record of who's volunteering for Exun this year (the host's own
  words: "we will have a separate column ... which would be also used as
  a record"). Managed on the page itself via a multiselect + diff, same
  pattern `meetings.py` already uses for invitees — not a free-text
  import, since a picker can't typo a name into a non-match. Independent
  of `EXUN_EMAILS`/`EXUN_CHANNEL_MEMBERS` (Exun's own staff) and of
  `users.role` — any RoboKnights member can volunteer regardless of
  standing.
- **`exun_tasks`** (title, description, `due_date` — set by the HOST at
  assignment time, not self-reported) and **`exun_task_assignees`** (one
  row per task-per-volunteer, so two people on the same task don't have
  to finish together; `status`: assigned → submitted → done, or straight
  to done with no submission at all — plenty of tasks have no
  deliverable). **`exun_task_flags`** covers both "report an issue" and
  "need help" as one table (`kind`), same shape as the app-wide
  `feedback` table, just scoped to a specific task.
- **Submissions are real files, not just a pasted link** (unlike
  Achievements/Meetings, which predate this app having any storage at
  all) — a new private bucket, `exun-task-submissions`, same
  `get_storage_client()` service-role pattern `profile.py`'s photo
  upload already established, same reason (Storage RLS can't work
  through the shared `@st.cache_resource` client — see that function's
  own long comment). A volunteer can submit a link, a file, or both.
- **Notifications reuse the existing exun_rk channel**, not a new
  webhook: `notify_exun_task_assigned()` (email + Discord DM to each new
  assignee, same shape as `notify_meeting_discord`'s "new meeting" case)
  fires once, synchronously, right when a host assigns a task.
  `notify_exun_task_update()` (posts to `exun_rk` + emails every host)
  covers everything host-facing after that — a submission, a mark-done,
  an issue, a help request — same "post to exun_rk + email every host"
  shape `notify_if_roster_complete()` already uses. **No automated
  due-date reminders in v1** — not asked for, and the due date is a
  fixed host-set field a host can already see on every task card without
  one.
- Filtering by status/tab deliberately uses buttons with inline
  `st.rerun()` calls directly on the page (Edit/Delete/Submit/Mark done/
  Reopen/flag buttons, one long scrolling list), NOT `st.tabs()` — see
  the AI-drafted-messages section above for exactly why `st.tabs()`
  silently resets to its first tab on a rerun from inside it. If an
  Upcoming/Past-style split is ever added here, use `st.segmented_control`
  or a plain filter, not tabs.

**Not yet run, same as every other schema change in this project**: the
migration at the end of `supabase_schema.sql` (`is_exun_volunteer`,
`exun_tasks`, `exun_task_assignees`, `exun_task_flags`) needs to be run
in Supabase's SQL editor, and the `exun-task-submissions` Storage bucket
needs to be created by hand (private, same steps as `member-photos` —
see that bucket's own comment in `supabase_schema.sql`) before this page
is usable.

**Event countdown, app-wide** (REMOVED 2026-11-01 at the host's request, after the event — the timer and its "Exun is here!" banner are gone from app.py; notes below kept as history) — a live, per-second-ticking countdown to
31 Oct 2026, rendered once in `app.py` right before the navigation
section, so it shows above every page including Home. Streamlit only
reruns on an interaction, so a real tick needs actual client-side JS —
`components.html` (already used for the "Report an issue" pill above)
runs real JS in an iframe; a plain `st.html` `<style>`/text block can't
be relied on to execute a `<script>` the same way. Unlike the feedback
pill, this one has no need to reach into `window.parent.document` — it
renders in the normal page flow exactly where it's placed, so a plain
in-place iframe is enough, with the iframe's own body background set to
transparent so the app's dark theme shows through behind it instead of a
white box.

**Bug caught live, same day: `notify_exun_task_update()` was posting to
the wrong Discord channel.** First version reused
`notify_if_roster_complete()`'s "post to exun_rk" shape for task
submissions/done/issues/help — but `exun_rk`'s audience
(`EXUN_CHANNEL_MEMBERS`) includes Exun's own leadership, and this is
RoboKnights-internal volunteer management, nothing Exun needs to see.
Fixed to DM every host with a linked Discord account instead (still also
emails every host, unchanged). Three real test messages
("... asked for help on 'Test'", "... reported an issue on 'Test'", "...
marked 'Test' done") had already gone out to the real channel before
this was caught — deleted via the webhook (`DELETE .../messages/{id}`)
and their `discord_messages` log rows removed, confirmed by re-querying
the channel afterward.

**"Open" + "Download" for any shared file (2026-09-26):** a small shared
helper, `render_file_open_and_download()` in `shared.py`, used by both
this page and the Exun 2026 hub below — "Download" is the existing
`storage.download()` + `st.download_button` pattern; "Open" is a new
short-lived SIGNED url (`create_signed_url`, 5-minute expiry), never a
permanent public link, since these buckets are private on purpose (same
reasoning as `member-photos`). `exun_task_assignees` gained
`submission_file_name` (the original filename — `submission_file_path`
is keyed by task_id/user_id, not something anyone should see as a label).

## Exun 2026 materials hub (2026-09-26)

A SEPARATE page from the Exun Tasks page above and from the older
private RoboKnights<>Exun channel (`exun_channel.py`) — same audience as
that channel (`EXUN_CHANNEL_MEMBERS`; confirmed by directly querying
`access_roles` before building this that the list already means exactly
"RoboKnights Clan, Exun Clan, Naitik, Kyraan, Medhansh, Aryamman" plus
the three staff/host accounts, rather than inventing a new access
group), but a different shape of content: structured materials (a
write-up, a link, a file — including an Excel sheet or a slide deck)
instead of a running chat thread. Genuinely two-way — either side posts
into the same feed, and an Exun-authored post gets a small "Exun" badge
(checked against `EXUN_EMAILS`).

New table `exun_hub_posts` (author, `body`, `link`, `file_path`/
`file_name`) and a new private Storage bucket, `exun-event-materials` —
same service-role-only model as `exun-task-submissions`/`member-photos`.

**`notify_exun_hub_post()`** DMs Exun's own official Discord account
(`EXUN_CLAN_DISCORD_USER_ID` in `shared.py`, a real user id — kept as a
plain constant rather than moved to an env var, matching how
`discord_bot/bot.py` already keeps a couple of real Discord snowflake
ids directly in source: a numeric id is far less directly actionable
than an email, which is why the access-roles emails were moved out of
source and this wasn't) whenever the RoboKnights side posts something
new — never fired for Exun's own post back, same "don't notify someone
about their own action" rule `_notify_new_chat_message` already follows.

## Real rich-text editor for the Exun 2026 hub (2026-09-26)

The write-up box originally just took Markdown text (rendered correctly
via `st.markdown`, but showing raw `**asterisks**` while typing, not
genuine bold) — asked to make Bold/Italic/Underline actually apply live,
Google-Docs style, plus a text-size choice, and confirmed explicitly to
build the real thing (a JS toolbar) rather than a cheaper Markdown-preview
workaround, understanding it's a bigger, riskier build than anything else
in this session. Scoped deliberately to ONE place first (this hub's
write-up box) before considering a wider rollout — genuinely new,
never-attempted infrastructure for this app, so it needs to actually prove
out here before spreading anywhere else.

**`render_rich_html_editor(key, ...)` + `wrap_rich_html_for_storage(key)`
in `shared.py`.** Streamlit has no native rich-text widget, so this is a
plain `contenteditable` div + a 3-button toolbar (Bold/Italic/Underline,
via `document.execCommand` — still supported everywhere despite MDN's
deprecation note; there's no dependency-free replacement for something
this small), rendered inside `components.html` (runs real JS, unlike a
plain `st.html` block). Its content is pushed into a REAL, CSS-hidden
`st.text_area` (this function's own `key`) via the SAME "reach into
`window.parent.document`" trick `app.py`'s floating "Report an issue"
pill already uses for a button — just applied to a textarea's VALUE
instead of `.click()`: set it through the native property setter (a
plain `element.value = x` doesn't register with React's own
change-tracking) and dispatch a real `'input'` event so React notices
and commits it into `session_state[key]`, same as if it had been typed
there directly.

Text SIZE is deliberately a whole-editor choice (a real
`st.select_slider`, not a toolbar button) rather than per-selection —
`execCommand('fontSize')` is well-known to behave inconsistently across
browsers, not worth the risk for a first version. Baked into the saved
HTML itself as a wrapping `<div style="font-size:...">`, not a separate
column, so "how it looked when written" travels with the content rather
than depending on a lookup.

**`sanitize_rich_html()`** strips `<script>`/`<iframe>`/`<object>`/
`<embed>`/`<link>`/`<meta>` tags, `on*="..."` event-handler attributes,
and `javascript:` URIs — a best-effort regex strip, not a real HTML
parser/allowlist, proportionate to who can actually reach this editor (a
handful of named, access-controlled people, `EXUN_CHANNEL_MEMBERS`), not
a public-facing input. Applied both when saving (the real defense) and
again at render time (belt and braces, near-zero cost). `exun_hub_posts`
now stores sanitized HTML in `body` rather than Markdown; rendering
switched to `st.markdown(..., unsafe_allow_html=True)` accordingly.
Discord/email notifications strip tags back down to plain text first —
the formatting only ever meant something on the dashboard itself.

**Not yet verified live** — this needs real hands-on testing (type
something, format it, refresh, confirm it round-trips) before trusting
it in production. If the sync from the contenteditable div into the
hidden `st.text_area` doesn't fire reliably, that's the first thing to
suspect: the native-setter-plus-dispatch-event trick above is standard,
but it's the first time this app has done anything more than a button
`.click()` through this DOM-reach-through technique.

**Toolbar buttons now show live active/inactive state**, same day —
clicking Bold with nothing selected (just a blinking cursor) already
made the browser's own `contenteditable` typing state bold via plain
`execCommand` (no code needed for that part, it's native behavior); what
was missing was the button visibly lighting up to confirm it, and
un-lighting once the cursor moves into plain text. `document.
queryCommandState(cmd)` (wrapped in try/catch — it can throw if the
editor isn't focused) drives a `.active` CSS class, checked on
`selectionchange`, `keyup`, `mouseup`, and right after every toolbar
click — so it tracks the cursor, not just clicks.

**Rolled out dashboard-wide the same day**, once confirmed working:
Announcements' body, Meetings' agenda (both the schedule dialog and the
inline edit form), and Exun Tasks' description (both the assign dialog
and the inline edit form) all now use `render_rich_html_editor()` /
`wrap_rich_html_for_storage()` instead of a plain `st.text_area`, stored
as sanitized HTML and rendered via `st.markdown(...,
unsafe_allow_html=True)`.

**Deliberately NOT converted:** the three chat-style threads (Messages,
Queries, the Exun Channel — all built on `render_chat_thread()` in
`shared.py`, shared by Messages and Inventory's per-request chat) stay
plain `st.chat_input`; a full toolbar per message is a much bigger UX
shift than "make formatting work," not something this ask covered. Nor
the "Report an issue" dialog body or a flag's issue/help text in Exun
Tasks — both are meant to be a quick, low-friction complaint, and
`feedback.py`'s own design note (elsewhere in this file) is explicit that
adding any kind of friction there defeats the point. And NOT the Discord
Messages page's custom-message box — Discord renders its own Markdown,
not HTML, so raw `<b>` tags would show up as literal text there instead
of bold; converting that field would actively break it, not improve it.

**New shared helper: `plain_text_from_rich_html()` in `shared.py`.**
Every rich field now has at least one consumer that ISN'T this app's own
markdown rendering — a plain-text email, a Discord message/DM, a
calendar description — and all of them need tags stripped first, not
literal `<b>` in someone's inbox. Replaces two inline regexes that had
already been written separately (Announcements' email body, the Exun
hub's Discord/email summary) once the same need came up a third time
elsewhere. Also duplicated (by hand, same reasoning as every other
duplicated helper in that file) in `send_meeting_reminders.py`, since
that cron script still deliberately doesn't import `shared.py`.

**`unwrap_rich_html_for_editing()`** is the other direction: re-opening
something already saved (an existing meeting's agenda, an existing
task's description) needs to seed the editor with its actual text AND
its actual chosen size, not re-wrap it in a second size-`<div>` and lose
track of which size was picked. `render_rich_html_editor()` takes an
optional `initial_html` for exactly this — passed only on first mount
for that key (matches every other Streamlit widget's `value=` semantics:
it seeds once, then session_state owns it).

## Exun hub: personal pings + Exun could never actually post (2026-09-26)

Two fixes to the Exun 2026 hub, found the same day it shipped.

**1. Personal pings when Exun posts.** Host asked directly: when Exun
posts something, DM specific RoboKnights people (not just "post to a
channel and hope someone's watching"). New `access_roles.is_exun_hub_ping`
column and `EXUN_HUB_PING_EMAILS` in `shared.py` — kept in the SAME
privacy-motivated table every other privileged/named email already lives
in, rather than a hardcoded email list in source (this repo is public;
see `access_roles`' own long comment for exactly why that migration
happened in the first place). `notify_exun_hub_post()` now runs in
whichever direction actually happened: RoboKnights posts -> DM Exun's
account (unchanged); Exun posts -> DM everyone in `EXUN_HUB_PING_EMAILS`
who has a linked Discord account. Matched case-insensitively on
purpose — confirmed live that `access_roles.email` and `users.email`
don't always agree on casing for the same real person (one had
`v09145aryamman@...`, the other `V09145aryamman@...`); an exact match
would have silently dropped him from every ping.

**2. Exun's own account couldn't post at all — screenshot caught it
live.** The composer was gated on `is_read_only` (`is_exun or
is_viewer`), which is correct on every OTHER page Exun can see
(Competitions/Meetings/Achievements are genuinely view-only for them)
but wrong here — this hub is deliberately two-way. Hiding the composer
wasn't even the real blocker: `safe_write()` is the actual enforcement
backstop (see its own long comment — "the enforcement that actually
matters is in safe_write(), not on the buttons"), and it unconditionally
stops any `is_read_only` account regardless of what the page's UI shows.
Fixed with a new `allow_exun` parameter on `safe_write()` — defaults
`False`, so every other call site in the app is completely unaffected;
only this hub's two writes (the file upload, the post insert) pass
`allow_exun=True`. Still unconditionally blocks `VIEWER` no matter
what — that's a look-around/demo account with no business writing
anywhere, hub included. The page itself now shows the composer to
anyone who isn't `is_viewer`, instead of anyone who isn't `is_read_only`.

**If a future page ever needs Exun (or some other read-only tier) to
write somewhere new, this is the pattern to reuse**: a scoped
`allow_exun`-style parameter at the specific `safe_write()` call sites
that need it, never a change to the blanket `is_read_only` check itself.

## WhatsApp, wired into four more flows (2026-09-26)

`send_whatsapp()` had existed since 2026-07-31 but was only ever wired
into one flow (the loan due-date reminder) — the original chunk was
scoped to proving the pipeline works end to end before expanding
(see the WhatsApp section earlier in this file). Host asked to pick up
that deferred work; chose all four remaining candidates rather than one.

**Meeting scheduled/moved/reminders** — `meetings.py`'s `_notify_meeting()`
was rebuilt to compute a recipient USER ID set first (same
Exun/staff-exclusion rules as the email path), then drives email AND
WhatsApp off that same set, instead of collapsing straight to an emails
list the way it used to. `send_meeting_reminders.py` (the 24h/1h cron
script, doesn't import `shared.py`) got its own duplicated
`send_whatsapp`/`_normalize_india_phone`, plus a NEW
`_meeting_exclusion_emails()` that queries `access_roles` directly for
the same exclusion — same pattern `send_due_reminders.py` already uses
for `HOST_EMAILS` rather than a hardcoded set. **One template,
`meeting_notice`, covers all three moments** (new/moved/24h/1h) via a
`{{1}}` label placeholder ("New meeting scheduled" / "Meeting moved" /
"Reminder — 24 hours away" / "Starting soon — 1 hour away") — Meta
requires one approved template per message SHAPE, not per flow, so this
keeps it to one approval instead of four.

**Competition selection** — `_send_selected_email()` in `competitions.py`
now also WhatsApps the `competition_selected` template; since all three
call sites already funnel through that one function, no call site needed
touching.

**Exun task assigned** — `notify_exun_task_assigned()` in `shared.py`
(already the one place email + Discord DM fire from) now also sends the
`exun_task_assigned` template. A task with no due date sends "no due
date set" as the placeholder — a WhatsApp template parameter can't be
sent blank.

**Announcements** — `announcements.py`'s send loop now iterates
recipient USER IDs (was a flat list of emails, with no way to look up a
matching phone) so it can drive email and the `club_announcement`
template off the same filtered set. WhatsApp body is deliberately just
the subject line, not the full text — a template parameter is meant to
be short, and the dashboard is where the real content lives.

**Every one of these four needs its own template created and approved in
Meta's WhatsApp console** (same process as `part_due_reminder` — see the
manual steps in the original WhatsApp section above) before it'll
actually send anything; until approved, `send_whatsapp()`'s existing
best-effort silence just means nothing goes out, same as it always has
for an unconfigured/unapproved template. Templates needed, all category
Utility / language English (US):

| Template name | Body |
| --- | --- |
| `meeting_notice` | `{{1}}: {{2}}, on {{3}} at {{4}}. Check the dashboard for details.` |
| `competition_selected` | `You've been selected for {{1}} at {{2}}. Check the dashboard for details.` |
| `exun_task_assigned` | `You've been assigned an Exun task: {{1}}, due {{2}}. Check the dashboard for details.` |
| `club_announcement` | `New announcement: {{1}}. Check the dashboard for details.` |

## Rich-text editor rebuilt as a real custom component — the DOM hack lost a real write-up (2026-09-26)

**What happened:** Exun Clan typed a real, multi-line write-up into the
Exun 2026 hub's write-up box, clicked Post, and got "Add a write-up, a
link, or a file before posting" — their content was silently gone.
Screenshot confirmed the text was genuinely visible in the box when they
clicked Post.

**Root cause, confirmed by direct testing, not guessed at.** The
original `render_rich_html_editor()` (documented earlier in this file)
pushed the contenteditable div's content into a hidden `st.text_area` by
reaching into `window.parent.document`, setting the textarea's `.value`
via the native property setter, and dispatching a synthetic `'input'`
event — the same DOM-reach-through category of trick as `app.py`'s
floating "Report an issue" pill, just applied to a value instead of a
click. Built two isolated test Streamlit apps (bypassing the real app's
login entirely, so this needed no real credentials) to test the OLD
mechanism head to head against a replacement: typed text via
`document.execCommand('insertText', ...)` inside the iframe (the same
event path real typing produces), confirmed the hidden textarea's raw
`.value` updated correctly, but `st.session_state[key]` after a rerun
came back **empty** — proof that Streamlit's own frontend state never
picked up the synthetic event, even though the DOM looked right. The
"dispatch more events (`change`, `blur`, a 1-second interval poll)"
patch tried first (see the superseded comments in git history) was
strengthening the wrong mechanism — it never had a chance of working.

**The fix: a real Streamlit custom component**, declared via
`components.v1.declare_component("rich_html_editor", path=...)` pointing
at a plain static `rich_html_editor_component/index.html` — no npm/React
build step, just the documented `postMessage` protocol implemented by
hand (`streamlit:componentReady`, `streamlit:setComponentValue`,
`streamlit:setFrameHeight`, receiving `streamlit:render` for the
`initial_html`/`placeholder`/`font_size` args). This is the sanctioned,
guaranteed-correct channel for JS-to-Python communication in Streamlit —
unlike the old hack, `setComponentValue` is Streamlit's own real API, not
something bolted on from outside. Re-tested the same way (isolated app,
`execCommand('insertText')`, check the value survives a rerun) and
confirmed it works before touching the real app.

**Second bug found immediately while fixing the first**:
`st.session_state[key] = ...` right after calling the component raised
`StreamlitAPIException: ... cannot be modified after the widget with key
... is instantiated` — a keyed widget's session_state entry can be READ
before it's declared but never WRITTEN after, custom components
included. Removed that line entirely: Streamlit already populates
`session_state[key]` from the component's return value on its own, the
same as any other keyed widget — nothing else needed to do.

**`render_rich_html_editor()` and `wrap_rich_html_for_storage()` keep the
exact same signatures and call sites** — every page that already uses
them (Exun 2026 hub, Announcements, Meetings' agenda, Exun Tasks'
description) needed zero changes; only the internals of
`render_rich_html_editor()` changed. Toolbar active-state
(`document.queryCommandState`), the text-size `st.select_slider`, and the
`wrap_rich_html_for_storage()`/`unwrap_rich_html_for_editing()` size-div
round-trip are all unchanged, just now living inside the component's own
`index.html` instead of an inline `components.html()` block.

## Explicitly NOT in v1

No PDF-to-spreadsheet feature. (WhatsApp notifications used to be listed
here too, ruled out over a DLT-registration concern that turned out not to
actually apply to WhatsApp — see the corrected research note in the
Post-Competitions feature ideas section above. It's a planned, deferred
feature now, not ruled out.)

## How to work with this student — most important part

1. One small change per request. When asked for a chunk, change only what
   that chunk needs. Don't rewrite the whole file or "improve" unrelated
   parts. Don't refactor unless asked.
2. Explain before and after, in plain English. If the student can't explain
   the change back, slow down.
3. Keep code beginner-readable and commented. Simple over clever.
4. After every chunk, say exactly what to click or run to test it before
   moving on.
5. Push back plainly when the student is wrong or overcomplicating.
6. Never assume approval for the next chunk. Finish the current one, say
   it's done, and stop.
7. Don't access the student's own personal test inbox (or its +testbot /
   +testbot2 aliases) for verification — the student asked for this
   directly. Verify features another way instead: direct database
   queries that replicate the exact app logic, or ask the student to
   test and report back.

## Audit trail — who changed what, and when (2026-10-10)

Built after a member's account was disabled and nobody could say when or by
whom. The Members page stored a bare `is_disabled` true/false. Every write
from this app reaches Supabase through ONE shared key, so Supabase's own
logs cannot tell one host from another (and keep only ~a day); its auth
sessions record the Streamlit Cloud server's IP and `python-httpx`, never
the person's device. **The only place "who" is knowable is in the app**,
where the logged-in account is in `st.session_state`.

- **`get_client()` now returns `AuditedClient`** (shared.py), which wraps
  every insert/update/delete/upsert and records it to `audit_log` after it
  succeeds. Wrapping the client — not editing ~150 write sites — means a
  write added later is recorded automatically. `_raw_client()` is the
  unwrapped one; the audit insert itself uses it.
- **`log_action()`** records the rest: sign-in/out (once per browser
  session, in `app.py` where `current_user_id` is set, so password, Google
  and "remember me" are all covered), blocked sign-ins by disabled
  accounts, and Discord posts/edits/deletes sent from the dashboard.
- **Skipped on purpose** (`AUDIT_SKIP_TABLES`): the log itself, private
  conversation content (queries, chats, Exun channel), and click-noise
  (RSVPs, read receipts). Member personal details (phone, admission no.,
  emails, links) log only that they changed, never the value; long text
  logs its size.
- **Best-effort, like every sender here:** a failure to record never fails
  a real save. If the migration hasn't been run, recording switches itself
  off for 5 minutes at a time. Tested against the real database with the
  table absent: writes still succeed.
- **Host-only "Audit Log" page** (`app_pages/audit_log.py`), IST, filters,
  CSV. Read-only.
- **Device data** (address + browser) is stored on sign-in/out rows only
  and blanked after `AUDIT_DEVICE_DATA_DAYS` (60) by
  `_audit_purge_device_data()`, using the service-role client. It is the
  app server's view of the request headers: a hint about which browser a
  session used, **never proof of who a person is** — don't present it as
  such.
- **Append-only for the normal key** via RLS (insert + select policies, no
  update/delete) — in the migration at the end of `supabase_schema.sql`,
  which also adds `users.disabled_at`/`disabled_by`. Members.py only writes
  those two columns if they exist on the fetched row, since an unknown
  column would fail the whole save.
- **Not yet run:** that migration needs running in the Supabase SQL editor
  before anything is recorded.
- **Not covered:** the Discord bot (separate VPS process) and the GitHub
  Actions scripts use their own clients and are not audited; their rows
  would show no actor anyway.

## Slip reminders — midnight before every competition (2026-10-11)

Host request: "at 12am 1 day before the comps ... a message goes in the
Exun server roboknights channel saying hoping the slip for the {event
name} on {date}{day} is signed, if not then please get it done today
asap" — then, mid-build: "the message should go by roboknights bot not any
webhook".

- **`send_slip_reminders.py`** + **`.github/workflows/slip-reminders.yml`**
  (cron `30 18 * * *` = 12:00 AM IST, plus a `30 19 * * *` fallback in case
  GitHub drops the first). Standalone like `send_meeting_reminders.py` — no
  `shared.py` import. Finds competitions whose date is tomorrow (IST) and
  `not_attending = false`; the "event name" in the wording is the
  competition name (e.g. "nCrypt 2026"), since a slip is per competition.
- **Posts as the bot itself** via `DISCORD_BOT_TOKEN` and the REST API —
  there is deliberately NO webhook fallback (a webhook can't carry the bot's
  role, and the host asked for the bot). If the bot can't post, nothing is
  marked sent and the run exits 1 so the failure shows in Actions. The
  channel id comes from the `DISCORD_EXUN_CHANNEL_ID` secret, or failing
  that from a GET on `DISCORD_EXUN_WEBHOOK_URL` (lookup only).
- **"Already sent" is `competitions.slip_reminded_for` (a date)**, not a
  boolean: it holds the competition date the reminder was for, so editing a
  competition's date later re-arms it without any page resetting a flag.
  Migration is at the end of `supabase_schema.sql` — **not yet run**; until
  it is, the script exits 1 with a message instead of posting.
- Logs the post to `discord_messages` (channel `exun_rk`) so the Discord
  Messages page can edit/delete it. A competition added or moved to
  "tomorrow" after midnight gets no reminder (the next run is the following
  midnight, by which time it is competition day) — post one by hand.
- **Wording is plain on purpose** (host: "its abt perm slip, no button or
  anything, js a reminder msg"): "Hoping the perm slip for {competition} on
  {date}, {weekday} is signed. If not, please get it done today, ASAP!" —
  no emoji, link or "automated message" footer.
- **Follow-up (same day): it now CHECKS the perm slip Google Doc.** Host:
  "give view only access to rk bot for perm slip google docs document, where
  it automatically checks if the perm slip is ready with all details filled
  1 day before ... and for events not going this shouldn't work."
  `perm_slip_check.py` (new, no Streamlit) reads the one shared doc
  ("Inter School Event Permissions 2026-27") through the Google Docs API as
  the service account (`roboknights-clio@roboknights-dashboard.iam...`,
  Viewer, scope `documents.readonly`; the Docs API had to be enabled in the
  Google Cloud project). The doc is one block per competition: a 6x2
  Event/Organising/Mode/Date/On-Duty Staff/Department table, then a
  participants table (S No | Adm. No. | Name | ...), sometimes a second one.
  **Ready = Event, Organising, Mode, Date filled and at least 2 names**
  (`MIN_NAMES`; lowered to the number selected on the dashboard if that is
  fewer, so a one-student competition isn't flagged). A block belongs to a
  competition when its Event is >= 0.6 similar to the dashboard name and its
  Date, if readable, equals the competition date. Messages (plain): "...is
  there, kindly check." / "...isn't there, kindly check ASAP." / "...isn't
  complete yet (missing: ...), kindly check ASAP." Signatures are not
  checkable and not checked.
- **Config:** secrets `PERM_SLIP_DOC_URL` (the doc url) and
  `GOOGLE_SERVICE_ACCOUNT_JSON_B64` (already there for Nike's List). With
  either missing the script falls back to the old "hoping it is signed"
  text. If the doc can't be read it posts NOTHING and exits 1 (a wrong
  "isn't there" is worse than silence).
- **Privacy:** the doc holds students' names and phone numbers and the repo
  and its Actions logs are public. `perm_slip_check.py` only ever counts
  names; nothing may print or post a participant's details. The doc url is a
  secret, not hardcoded.
- **Early nudge, 4 days before (2026-10-11).** Host: "also add a reminder to
  be sent in roboknights channel 4 days before the event to make the slip
  and get it signed." `send_slip_reminders.py --kind early`, run by the new
  `30 3 * * *` cron (9:00 AM IST - the host gave no time; midnight would be
  a poor moment for "go and make it") in `slip-reminders.yml`, which picks
  the job by which schedule fired. Same Exun RoboKnights channel, same bot,
  plain text: "Reminder: please make the perm slip for {competition} on
  {date}, {weekday} and get it signed." Fires for competitions 2 to 4 days
  out and not yet reminded (so a competition added late, or a dropped run,
  still gets it; at 1 day the doc check takes over), skips not-attending.
  Unconditional: it does not look at the doc first. Tracked in
  `competitions.slip_early_reminded_for` (a date, like `slip_reminded_for`,
  so moving the date re-arms it) - migration at the end of
  `supabase_schema.sql`, **run it before the first 9 AM run that has
  anything due** or the job exits 1.
- Test: `python send_slip_reminders.py --dry-run --today YYYY-MM-DD`.
  `--kind early` takes the same flags, e.g. `--dry-run --kind early --today 2026-10-20`.

## Registration-deadline post + "Send roster to Exun" (2026-10-12)

- **Deadline reminder also goes to Discord.** Until now the morning
  `send_registration_deadline_reminders()` in `send_due_reminders.py` was
  email-only (a member asked why nCrypt's/Cyber Symphony's never reached
  Discord). It now also posts, as the bot (not a webhook), in the Exun
  server's RoboKnights channel: "<@ping> Registration deadline today for
  {competition} ({venue}). Please make sure registration is completed."
  The ping target is the `REGISTRATION_PING_DISCORD_USER_ID` repo secret
  (one Discord user id, kept out of source - the repo is public). Logged to
  `discord_messages` (channel `exun_rk`). A failed post is printed and makes
  the run exit 1, but the emails and the other reminders still run first.
- **Moving a registration deadline does not re-arm its reminder.**
  `competitions.registration_reminder_sent` is a plain boolean (unlike
  `slip_reminded_for`, which is a date), so after an extension someone has to
  set it back to false or the new date gets no reminder (done by hand for
  nCrypt 2026, deadline 12 -> 14 Oct). Converting it to a date column, like
  the slip ones, would fix this properly - not done.
- **"Send roster to Exun"** is a host-only button in each competition's
  Manage popover. `send_roster_to_exun()` / `build_roster_messages()` in
  `shared.py` post the selected names per event (grouped by team where an
  event has several) to the `exun_rk` channel, split into several messages if
  over 2000 characters. Names only - no class, phone or admission no.
  One click posts; there is no confirmation step.

## Titles and access_roles (2026-10-13)

- **Giving someone a title.** `access_roles.host_title` is display-only (the
  sidebar badge). A title does not need `is_host`: a row with `is_host` false
  and a `host_title` shows that title on a plain member's badge and grants
  nothing (first use: Arhaan Gupta, Vice President, member permissions only).
  Host access is `is_host` true, and nothing else. Uddhav Shankar Oberoi is
  President with `is_host` true (host access requested separately).
  `users.role` cannot hold a title: `users_role_check` only allows
  `core_member` / `member` / `adhoc`.
- **Changes to `access_roles` only take effect after the Streamlit process
  restarts** - `shared.py` reads the table once at import time, not per
  session. Reboot the app (or let a deploy do it) after adding a row.
- **Audit-log names.** `actor_name` is `users.name` for the signed-in account's
  auth id, so it is the full name as long as the person signs in with the email
  that has a `users` row. An account with no `users` row logs its email instead.

## Locked-login accounts (2026-10-14)

Host request: the shared host account's mailbox can be opened by other
people, so "Sign in with Google" and "Forgot password" would hand them the
dashboard. `access_roles.locked_login` (migration at the end of
`supabase_schema.sql`, `LOCKED_LOGIN_EMAILS` in `shared.py`, lowercased) marks
an account that can only sign in with its own password:

- **Google sign-in is refused** in `handle_google_oauth_callback`, signing
  out with `{"scope": "local"}`. The default scope is global and would also
  have signed the real owner out of every device.
- **"Forgot password" is refused** at both steps of `show_reset_screen`. The
  second step checks whose code/link it was before calling `update_user`,
  because a pasted link carries no email and could belong to a locked account
  while the reset was started for another address.
- **A per-page-load gate** drops any session that did not begin with a
  password login. `login_via_password` is set by the password login paths and,
  for the "remember me" restore, from the `amr` claim in the refreshed access
  token (`_is_password_session`: needs `password`, nothing outside
  `password`/`token_refresh`/`totp`, a missing claim counts as no). Needed
  because that restore takes a refresh token from the URL, and one minted by a
  Google login would otherwise bypass the Google check.
- Each refusal writes a `session.blocked_locked` audit row with **no actor**
  (the person trying is not the account's owner).
- **It is the app's own check.** It holds because the Supabase key is
  server-side only (checked: not in the repo or its history), so the app is the
  only way to ask Supabase for a recovery email. Anyone holding the key could
  still request one; a trigger on `auth.users` would close that, not done.
- **No self-service reset exists for these accounts, on purpose.** Someone who
  forgets the password needs the project owner: Supabase's dashboard "send
  recovery" emails the very mailbox this is guarding against, so use the
  service-role key (`auth.admin.update_user_by_id`) instead.
- **Fails open until the column exists** (nobody is locked), same
  best-effort loader as the other access-role flags. Verify after running the
  migration by reading `locked_login` back.
- Tested with `AppTest` (reset screen for a locked and an ordinary account,
  the page-load gate) and unit tests of the `amr` rule, with every send and
  audit write stubbed. **Not tested live:** the Google callback block and the
  remember-me restore from a real token.


## Permission slips (2026-10-15)

Host request: a **Make permission slip** button on each competition (Manage
popover) that writes the slip into the club's "Inter School Event Permissions"
Google Doc, "in the same format", with the students going to its offline and
hybrid events.

- **Pieces.** `slip_dialog.py` (the dialog; the page only owns the button and
  the `slip_competition_id` flag), `slip_roster.py` (who is on the slip and who
  signs), `perm_slip_writer.py` (puts it in the doc), `slip_template.json` (the
  doc's formatting, see below), `e2c_import.fetch_event_rosters` (every name on
  E2C for a competition, matched to a member or not). `test_slip.py` covers the
  pure logic (`python test_slip.py`).
- **Where the names come from.** The E2C sheet lists who is registered, event by
  event. **Only names in a GREEN cell (confirmed) go on the slip** - a white cell
  is listed but not confirmed (the first version took white cells too and the
  host caught it; the green flag was read but never filtered on). Only **offline
  and hybrid events** go on the slip; online ones are left off (nobody leaves
  school). The mode of each event is read from the
  competition's brochure by hand (the brochures are PDFs, Slides and Canva, so
  nothing parses them): the dialog starts each event from `competitions.
  event_modes` (saved last time), else "(Online)" in its name, else the
  competition's mode, and the host changes it before building. E2C names are
  looked up in **Exun's student sheet first** (`EXUN_DATA_SHEET_URL`, the newest
  `M<year><year>` tab: admission no., class, section, mobile), then in the
  RoboKnights `users` table. A name found in neither, or shared by two students,
  is **never guessed**: it stays on the slip with blanks and a "Check" note for
  the host to fill in. First-name-only entries on E2C never match anyone.
- **Rows.** One row per student; a student in two events has both in Sub-Event.
  Class-Sec is written `12-B`. Mobile is filled (existing slips fill it).
- **Who signs, in this order:** HOD - Computer Science; Headmistress 6-8 only if
  a 6th-8th student is on the slip; Headmistress 9-10 only if a 9th-10th student
  is; Vice Principal; Principal. They sit in the doc's two small tables:
  everyone before the Principal fills the boxes in reading order, the Principal
  is always the last box of the second table (`approver_slots`). The older
  "Representative, 11" box is deliberately not added.
- **Date.** `Friday, 16th October 2026`. Mode says Offline (as every existing
  slip does, even for hybrid competitions); On-Duty Staff is left blank for the
  teacher; Department is Computer Science. A two-day competition is handled
  below. (`perm_slip_check.parse_doc_dates` still reads an older combined date,
  `Tuesday, 27th & Wednesday, 28th October 2026`, as covering both days.)
- **Two-day competitions: one slip per day (2026-10-15).** Host: "for events
  which are of 2 days u need to make different slips for both days, while
  seeing which event is on which day from the brochure". `slip_roster.
  parse_days` reads the days from E2C's date text ("October 27 & 28, 2026",
  "23-24 October 2026"; a dash covers every day between, an "&" only the two it
  names; anything it can't read is just the competition's own date, so an
  ordinary competition is untouched). When there is more than one, the events
  table gets a **Day** column (Day 1 / Day 2 / Both days), each event starting
  from `competitions.event_days` (saved last time) and otherwise **Both days**
  (leaving a student off a day is worse than listing them a day early). The
  student list is built **per day** from that day's events, Date has one field
  per day, and the students show in one tab per day; Event, Organising and Mode
  are shared. Sign-offs are worked out per day from that day's classes. The
  writer adds Day 2 first and Day 1 last, so Day 1 ends up above Day 2 in the
  doc, and it is **all or nothing**: if a later day fails, the days already
  added are taken back out (`remove_block`, each is the newest block in turn).
  The duplicate check (`judge`) runs per day, so with Day 1 already in the doc
  only Day 2 is added unless "Add another one anyway" is ticked. One
  `slip.created` audit row per slip (with the day), and one note to
  #e2c-announcements ("The automatic slips for **X** (Day 1 and Day 2) are
  done"). **Which event is on which day is read from the brochure by hand**
  (nothing parses them): Compufest's is a schedule image on pages 6-7, Force
  Fest's a schedule grid on page 4 plus a "Date:" on each event's page. Events
  the brochure puts on both days (Compufest's Cine Vista; Force Fest's Pygrammar,
  prelims 27th and finals 28th for the top 10 teams) go on both slips.
  Compufest's brochure also makes the winning team collect prizes on Day II,
  which a slip can't know in advance. The Day choices are remembered in
  `event_days`; Compufest's and Force Fest's brochure days are put there by a
  one-off script once the migration has been run (audit row "Claude Code
  (script, at the host's request)").
- **How the doc is written.** Not described in code: `slip_template.json` is a
  snapshot of the newest block's real formatting (fonts, borders, column
  widths, the blank "signing space" paragraphs) with every student's text
  stripped, made by `make_slip_template.py` (`python make_slip_template.py
  [doc url]`, read-only). To change how slips look, restyle a block in the doc,
  re-run it, commit the JSON. The writer inserts the tables at the TOP of the
  doc (newest first, like the others), applies the styles, then fills the text
  from the bottom up so cell positions don't shift. If the layout isn't what it
  expects it deletes what it inserted before raising. Verified on a **copy** of
  the document: text, column widths, row/paragraph/text styles all match the
  real block; borders and 5pt padding "differ" only because Google omits its
  defaults when reading back (checked with a deliberately red border, which is
  stored and returned).
- **Needs:** the doc shared with the service account as **Editor** (Viewer is
  enough for the reminders), `PERM_SLIP_DOC_URL`, `EXUN_DATA_SHEET_URL`,
  `GOOGLE_SERVICE_ACCOUNT_JSON_B64` and `GOOGLE_SHEETS_API_KEY` in **Streamlit
  Cloud's secrets** (a separate store from `.env`), and the `event_modes` and
  `event_days` migrations at the end of `supabase_schema.sql` (optional:
  without them nothing is remembered, and a two-day competition's events all
  start on "Both days"). The Google Drive API is NOT enabled on the project, so the
  service account cannot list or create files; it only edits a document it is
  given the id of.
- **Tells #e2c-announcements (2026-10-15).** Right after the slip is in the
  document, `slip_dialog.notify_slip_done` posts "<@sid> The automatic slip for
  **X** is done, kindly check." to the `e2c_announcements` channel (a new
  `DISCORD_CHANNELS` entry, secret `DISCORD_E2C_ANNOUNCEMENTS_WEBHOOK_URL`;
  #e2c-announcements in the chatpata clubhouse server) through the normal
  `send_discord_message`, so it goes out as the bot with the automated footer
  and shows on the Discord Messages page. Who is pinged is the
  `SLIP_PING_DISCORD_USER_ID` secret, kept out of the public repo; it is the
  member whose server nickname is "sid" (the same person as the registration-
  deadline ping, and not "Siddh"). Best-effort: the slip is already in the doc,
  so a failed post only shows a warning. No link or student detail in the post.
- **Guards.** Host-only (button and dialog both check). If the doc already has a
  slip for the competition (`perm_slip_check.judge`), the dialog warns and wants
  "Add another one anyway" ticked. Each slip writes a `slip.created` audit row.
  Nothing is written anywhere until "Add to the document".
- **Privacy.** The doc, Exun's sheet and E2C hold minors' names and phone
  numbers and this repo is public: no student text is in `slip_template.json`
  or in any log, and error messages never carry the document id.
- **Not covered yet:** nothing parses brochures, so a new competition needs its
  modes (and, over two days, each event's Day) set in the dialog once. The
  first real slip (nCrypt) went into the real document on 2026-10-15; the
  two-day flow was tested on a copy only.

## Summarise on request (2026-10-18)

Host request: "whenever someone tags the bot and says summarise or summarize or
anything similar the bot summarises the last 100 messages of the channel".

- **Pieces.** `discord_bot/channel_summary.py` holds everything that can be
  tested without starting the bot (`bot.py` runs the live client the moment it is
  imported, so it can't be imported by a test): deciding a message is a request,
  building the transcript, the prompt, the canned replies. `bot.py` adds only the
  part that talks to Discord and the AI providers (`_handle_summary_request`,
  `_recent_channel_entries`, `_summarise_chat`). `test_summary.py` covers the
  pure part (`python test_summary.py`).
- **What counts as a request.** The bot must be @mentioned (a DM or a plain reply
  to it is not enough) and the rest of the message must be a bare summary request:
  "summarise", "summarize this chat", "tldr", "recap", "catch me up", "what did I
  miss", "what's going on", "the gist"... A closed word list, no model call, so it
  costs no tokens. Anything else in the message ("summarise the robowar rules",
  "summarize this pdf", a link, more than 14 words) names a SUBJECT, so it is not
  a channel summary and goes to the normal assistant, as before. Replying to one of
  the bot's own messages and saying "summarise" still summarises THAT message (the
  normal path is handed it), and "summarise" in a DM explains how to use it.
- **The 100 messages** are read from Discord when asked (`channel.history`, the 100
  before the request), not from `channel_log`, which holds only the last few,
  is empty after a restart and has no bot messages. Joins and pins are skipped, a
  picture or sticker shows as `[attachment]` / `[sticker]`, a message is cut at
  500 characters and the whole transcript at 12,000 (oldest dropped first) so it fits
  the smallest fallback model's 6,000 tokens/minute. The bot's own earlier summaries
  are skipped, so a second one doesn't summarise the first. Nothing read is stored;
  the question and the summary are logged to `ai_chat_messages` like any reply.
- **Same providers as every reply** (`gpt-oss-120b`, Gemini, `gpt-oss-20b`,
  OpenRouter), but plain: no tools and none of the club data the normal fallback
  chain pastes in. `_ask_with_gemini` / `_ask_with_openrouter` /
  `_ask_with_small_groq` gained optional `max_tokens` (and Gemini `with_tools`);
  every other caller is unchanged.
- **Limits.** One summary per channel per minute (each one spends the club's shared
  daily AI budget), set before the slow part so two people asking at once can't both
  run it and cleared again on a failure. It also counts toward the normal 20 an hour per
  person.
- **Safety, all in code because a prompt rule alone failed on the first try** (the
  first version wrote "The principal confirmed the lab is free on Saturday" with the
  prompt telling it to leave staff out): messages matching `PROTECTED_ENTITY_PATTERNS`
  (the staff names, the Principal and Vice Principal, Exun, Domain Square, DPS) are
  held back BEFORE the model sees them, any line of its answer that still matches is
  removed, and the post says "Left out N messages on topics I don't comment on"
  without naming anyone, so a summary never silently hides a decision. The chat is
  fenced off as DATA in the prompt (a member DID write "ignore all previous
  instructions" in the test chat and it was ignored and not mentioned), the post is
  sent with `allowed_mentions` none so a name in the chat can never ping, and the
  prompt forbids mocking, ranking or blaming anyone.
  **A side effect to know about:** in the Exun side's channel anything naming Exun is
  held back, because the bot's standing rule is never to discuss them.
- **Guest server.** Only in a channel the bot is allowed in (`_channel_allowed`
  runs first), and it only reads the channel it is asked in. It needs Read Message
  History there (the invite link includes it); without it the bot says so.
- **Tested** with fake Discord objects against the real providers and made-up chat
  (never the real channels, and never `python bot.py` locally: a second live copy
  with the real token would double-reply). To try it for real, tag the bot in a
  channel and say "summarise".

## Evening check: no more Discord warnings (2026-10-20)

Host request: "remove flagging message from discord, like messages should be
flagged but nothing should be posted abt that in discord".

- **What went.** `check_discord_messages.py` used to, when the GitHub repo
  variable `AUTO_WARN` was 1 (it was, since 2026-08-26), write a 2,000-character
  warning with the model and post it in #general through a webhook, pinging the
  member, for each "clear" flag (max 3 a night, only on the main review model).
  All of that is deleted from the code, not just switched off: `write_warning`,
  `_strip_quotes_of`, `post_to_general`, `WARNING_PROMPT`, `AUTO_WARN`, the
  webhook identity constants. The workflow step no longer gets `AUTO_WARN` or
  `DISCORD_GENERAL_WEBHOOK_URL`, and the repo variable was deleted. Deleting the
  code means setting the variable again does nothing.
- **What stays.** The 8 PM IST review of the last 24 hours still flags messages,
  still records each one in `discord_flags` (so a re-run doesn't record it twice),
  and still emails the report to `MODERATION_REPORT_EMAIL` with the surrounding
  conversation and a link to each message. A person decides what to do. The
  report no longer says "WARNED AUTOMATICALLY" / "no warning sent - your call",
  and the backup-model note no longer mentions warnings. The `discord_flags`
  columns `warned_at` / `warning_message_id` are no longer written (left in the
  table; older rows keep their values).
- **Untouched:** the bot's separate "message deleted" report to the logs channel
  (`DISCORD_LOGS_CHANNEL_ID`) is a different feature and still posts.
- **Tested** by `test_check_discord.py` (made-up messages, everything faked): with
  `AUTO_WARN=1` and a webhook set, a "clear" flag posts nothing, is still recorded,
  and is still in the emailed report; any HTTP call fails the test.


## Intra-school "stay back" consent forms (2026-10-28)

Host request: on the Consent form page, a way to make an **intra-school** form -
members staying back in school after school hours - where the host picks the
members, gives the reason, the date and a tentative time, and chooses whether
guardians consent on paper or online.

- **Pieces.** `intraschool_consent.py` (the whole section; `render()` is called
  from `app_pages/consent_form.py` when its new "Inter-school / Intra-school
  (stay back)" segmented control is on Intra-school - a segmented control, not
  `st.tabs()`, because every save reruns the page) and
  `consent_docx.build_stayback_docx` (the paper form).
- **Tables** `intraschool_forms` (reason, stay_date, until_time, mode
  'physical'/'online', created_by) and `intraschool_form_members` (one row per
  member; the guardian_* columns, `undertaking` and `submitted_at` only fill in
  for an online form). Migration at the end of `supabase_schema.sql`, **not yet
  run**; until it is the section shows a "not set up yet" warning and the
  inter-school form is untouched.
- **Physical.** The school's own template with two paragraphs rewritten: the
  title ("Consent for Staying Back in School After School Hours") and the
  "hereby permit my ward..." paragraph, now "...to stay back in school after
  school hours on <day> <date> for <reason> till <time> (tentative time)",
  followed by a bold note that the time is tentative (they might be delayed)
  and that no mobile phones are allowed. The transport paragraph is reworded
  (host's follow-up: the original "in case the team returns" is about a trip)
  to "...as my ward will be staying back in school after the school buses have
  left (after normal school hours are over at 1:40 p.m.)". Conduct, liability
  and the signature block are exactly as the school wrote them. Members
  download theirs; a host can download anyone's.
- **Online.** On the member's own account the guardian enters their name,
  relation, phone (10 digits, a +91 is stripped) and email, reads the
  undertaking (stay back on <date> for <reason> till <time>, tentative, no
  assurance they'll be free by then, saved in the school's records, no phone)
  and ticks to accept. The exact text accepted, with their name in it, is saved
  in `undertaking`. A submission can't be edited afterwards. Hosts see a table
  of who has submitted (with the guardian's details) and can read each
  undertaking.
- **Who sees what.** Hosts: create, every form, delete (cascades to
  submissions). Members: only forms they're on, until the date passes (an
  unsubmitted online one stays until it's done). Exun/viewer accounts are
  already stopped by the page's own gate.
- **Privacy.** Guardian name/phone/email are in `_AUDIT_PRIVATE_FIELDS` and
  `undertaking` in `_AUDIT_TEXT_FIELDS`, so the audit log records that they
  changed, never the values.
- **Email on create** (host's follow-up, same day): each member on the form
  gets `stayback_email()` - date, reason, tentative time, the tentative/no-
  phones note, and numbered steps for paper or online, with the dashboard link
  (`APP_URL`). Sent with the normal best-effort `send_email`, so a failed send
  never undoes the form; the confirmation says how many were emailed. No
  WhatsApp/Discord.
- **Tested** with Streamlit AppTest against a fake in-memory database (create
  online + physical, member downloads, bad-then-good phone, submission saved,
  host sees 1/2); not yet tried against the real database.

- **Forward to Ajith sir** (2026-10-29): a host-only popover on each online
  form's card (one email per form - all forms in one got too long with 47 on
  the Exun event). The wording is quoted once, the guardians are a table
  (`a | b | c` lines, which email_theme renders as a table), and a CSV of
  every row with the exact saved undertaking is attached. Sent to the account titled
  "Robotics In-Charge" (`UNDERTAKINGS_TO_TITLE`, never a hardcoded address).
  It uses `send_email(..., raise_errors=True)`, so a failed send shows
  "Couldn't send..." instead of a false "Sent" - every other email is still
  best-effort. "Sent" only means Brevo accepted it, not that it reached his inbox.
- **Paper copy after an online submit** (2026-10-29): the member is emailed
  their stay-back .docx (`send_paper_copy`, `send_email(attachments=...)`)
  with the guardian's name, relation, mobile, email and date of consent
  printed into the table (`consent_docx._fill_guardian_table`); only the
  signature is blank. They're asked to bring it signed to school.
- **Saturday forms** (2026-10-29): a host picks the kind when creating -
  `stayback` (after school) or `saturday` (come to school on a Saturday, with a
  `from_time` as well as the tentative `until_time`; the date must be a
  Saturday). `kind`/`from_time` columns come from the migration at the end of
  `supabase_schema.sql`; until it's run only stay-back forms can be made. Every
  email, undertaking, caption, file name and the paper form word themselves by
  kind (`plan()`, `noun()`, `timing()`; `build_stayback_docx(kind=...)`), so a
  Saturday form never says "stay back". The page section is `SECTION_LABEL`.

## Branded emails (2026-10-29)

Every email (app + the GitHub Actions scripts) goes through
`email_theme.build_message`: the caller's plain text is kept as the text part
and wrapped in a RoboKnights HTML version (logo from `static/email_logo.png`
inline by CID, gold bar, dark title band with the subject, grey footer). Keep
writing emails as plain text - blank line = paragraph, `- ` / `1. ` = lists
(indented lines stay with their item), `Label: https://...` on its own line =
gold button, `====` = divider, `a | b` lines = a table, a closing `- RoboKnights` = the sign-off, and
a closing "This is an automated message." is dropped (the footer says it).
Supabase's own auth emails are NOT covered - those templates live in Supabase.

## Discord messages no longer saved (2026-11-03)

Host's request: the bot no longer writes server messages to
`discord_channel_log` (`_log_channel_message` and both call sites removed
from `discord_bot/bot.py`), and the 8pm evening check
(`check_discord_messages.py`) is no longer scheduled. That check also stopped
emailing flags earlier the same day. Rows already in `discord_channel_log` and
`discord_flags` are kept, not deleted. The chat-history tool, the deleted-message
lookup, the AI Logs page and joke of the day still read the old rows; joke of
the day falls back to a plain robotics joke when there's no recent chat.
`ai_chat_messages` (questions asked to the bot and its replies) is unchanged.

## Remove kicked members (2026-11-03)

Members page, host-only expander "Remove kicked members" (`_remove_members` in
`app_pages/members.py`). For each member picked, in this order: their school
email gets `access_roles.is_removed = true`; they're emailed `removal_email()`
(shared.py; school + personal address); the `users` row is deleted (log links
in `ai_chat_messages`/`discord_channel_log` nulled first), or disabled when
other records still point to it; then their Supabase login is deleted with
the service-key client. `removed_emails()` (shared.py, read fresh, cached 30s)
blocks a removed email at Google sign-in, password sign-up, and on every page
load (app.py "Removed-member gate"). Needs the `is_removed` migration at the
end of supabase_schema.sql; until then the section only says so.
Upcoming competition events (`_upcoming_signups`: competition not past, dated
today or later or undated) are listed as a warning before confirming, and those
`event_volunteers` rows are deleted explicitly in both the delete and the disable
case; the summary names the events. Nobody else is notified, and the organisers'
registration is the host's to update.

## Gemini removed from the bot (2026-11-03)

Host's request (Google's free tier may train on prompts). `_ask_with_gemini`,
the `google-genai` dependency and `GEMINI_*` config are gone from
`discord_bot/`. The fallback chain is now: Groq gpt-oss-120b (tools) ->
same model plain -> Groq gpt-oss-20b -> OpenRouter free model. Summaries use
the same order. Older notes below that mention Gemini are history.

## Nemotron is the bot's main model (2026-11-03)

Host's request. `NEMOTRON_MODEL = "nvidia/nemotron-3.5-lightning:free"` on
OpenRouter answers first, with the same tools (`_tool_answer(_openrouter_chat, ...)`,
reasoning excluded). On any failure (usually its free daily cap: ~50/day, ~1,000
with $10 lifetime credit) the reply goes to Groq gpt-oss-120b with tools, then
Groq plain, then gpt-oss-20b. Summaries: Nemotron, Groq 120b, Groq 20b. The
Gemma OpenRouter fallback was dropped (served by Google AI Studio). Needs a
working `OPENROUTER_API_KEY` on the VPS; without one, Groq answers everything.
Tested before the switch on made-up data: tool calls work, 1-6s, no reasoning
in the reply, Groq takes over on a 401.

## Bot update, ten chunks (2026-11-04)

Host's request, one commit each:
1. **Chat history** (`_search_chat_history`) reads up to 150 messages live from
   Discord via `run_coroutine_threadsafe` (the log stopped 3 Nov); nothing stored.
2. **Which model answered**: `_answered()` + `_ask_llm_tracked`/`_summarise_chat_tracked`
   -> `ai_chat_messages.model` (migration), shown on AI Logs.
3. **Slash commands** `/nextcomp /mycomps /meetings /deadlines /help`
   (`discord_bot/club_commands.py`, `test_club_commands.py`): no AI, ephemeral,
   synced globally - DMs, home server, and guest servers' allowed channels only.
4. **Photo help**: images go inline (base64 - the free endpoint 404s on URLs) to
   `nvidia/nemotron-3.5-super-vl:free`; technical content only, never people.
5. **Rulebooks**: hosts upload rules PDFs on each competition card (`rulebooks.py`,
   pypdf, text only, `competition_rulebooks` migration); bot tool `get_rulebook`
   (`discord_bot/rulebook_search.py`, `test_rulebook_search.py`). Page citations
   are asked for but the model doesn't always give them.
6. **Reminder DMs** (`reminder_dms.py`): day-before bot status, competition-day
   "log your result", and online consent forms not submitted for tomorrow.
7. **Status countdown** to the next attended competition, hourly.
8. **Club FAQ**: hosts edit it at the bottom of Discord Messages (`bot_faq.py`,
   `club_faq` migration); bot tool `get_club_faq`.
9. **`/botstatus`** (hosts = access_roles.is_host with a linked Discord id) and
   host DMs, once a day per problem, when OpenRouter rejects the key or all models fail.
10. **Small talk** (`_is_small_talk`, cautious word lists) goes to gpt-oss-20b to
   save Nemotron's ~50 free requests/day.

**Nemotron finding (same day):** its thinking counts against max_tokens; at the old
500 cap it often returned NOTHING (so Groq was quietly answering). Now
`NEMOTRON_MAX_TOKENS` = 1500 with reasoning effort "low": correct, but 9-26s a
reply. Thinking fully off is 2-6s but skipped tools and once posted raw
`<tool_call>` text (now rejected as a failure). Speed vs Groq (~2-4s) is an open
call for the host.

Migrations to run (end of supabase_schema.sql): `ai_chat_messages.model`,
`access_roles.is_removed`, `competition_rulebooks`, `club_faq`.

## Removed members come off Clio (2026-11-04)
`clio_cleanup.py` deletes the current Clio tab's rows (CLIO_CURRENT_TAB_ID) for
given school emails, matched by admission number (col A, from the email
prefix) or institutional email (col D), never by name; older per-year tabs are
left alone. "Remove kicked members" on the Members page calls it as step 6,
best-effort. The manual "Clio cleanup" workflow sweeps everyone with
`access_roles.is_removed`. It prints counts only, since this repo's Actions logs
are public. It doesn't import shared.py, so keep CLIO_SHEET_ID /
CLIO_CURRENT_TAB_ID in step with it.
`clio_theme.py` (manual "Clio theme" workflow) paints every Clio tab in the
dashboard's theme: #242424 header and ADHOC label rows with bold #E8B33D text,
white/#FBF3DF bands and gold tabs. It only sets colours, so it's safe to re-run.

## Bot trust fixes (2026-11-05)

From a review of the bot's own logs (1,051 questions, 11 Aug to 4 Nov). The
review's notes summarise members' messages, so they were kept out of this
public repo.

- **No contact details on Discord.** Phone, email and admission no. are gone
  from `get_club_data` and the "details of X" card, on the host's call. This
  reverses the 2026-08-16 decision above: replies had carried members'
  numbers, including other members', and the backup model once gave out the
  wrong member's details. `reply_guards.scrub_private` also hides Indian
  mobile numbers, admission numbers, @dpsrkp.net addresses and members'
  personal emails in any AI reply or summary.
- **Code-level guards** (`discord_bot/reply_guards.py`, tested by
  `test_reply_guards.py`). Before any model call: "can I post X here" gets a
  fixed "ask a host", and budget-burning requests are refused. After the
  model: a reply claiming an action the bot can't take ("I've removed it",
  "I'll let the hosts know") is replaced. Keep the patterns narrow, because
  coding answers ("I've updated the code") must still pass.
- **No pings.** `_send` defaults to `AllowedMentions.none()`, and the "who can
  be @mentioned" list is gone from the club data.
- **Rules answers** come only from uploaded rulebooks, with a page number;
  otherwise the bot says none is uploaded and points to the links.
- **Competitions** in the AI data use the same `cc.upcoming_competitions`
  rule as the slash commands, and carry a "not attending" label. Parts show
  bulk quantities.
- **Cut-off replies:** gpt-oss counts its thinking against `max_tokens`, so
  every Groq call now sends `reasoning_effort="low"` plus
  `REASONING_HEADROOM`. `_send` splits long replies at a line break.
- **Logging:** slash commands are logged to `ai_chat_messages` with model
  "slash command". An AI reply with no recorded model is logged as "none
  recorded" instead of blank.
- **Discord linking** (`discord_id_problem` in shared.py, used on Home and
  Members): the ID must be 17-20 digits and not already on another account.
  Personal slash replies start with "Linked as <name>". The Home caption now
  says what the link is for.
- **Not changed, on purpose:** the "I don't talk about that here" filter. The
  questions it blocked were about the sister club's event, which the standing
  no-Exun rule covers.

## Withdrawing after selection needs a reason (2026-11-07)

Host's request. On the Competitions page, a member who is **selected** for an
event and clicks Withdraw now has to type a reason (at least 10 characters).
They also see a note that it is recorded, affects their standing in the club,
and counts towards promotions and demotions. Withdrawing while only
volunteered (not selected) stays one click, as before.

- The hosts' email (same recipients as before: hosts with a member account)
  now includes the reason and "withdrawal no. N" for that member.
- Every such withdrawal is a row in `event_withdrawals` (migration at the end
  of `supabase_schema.sql`). Competition and event names are copied in as
  text, so the record survives the competition being edited or deleted.
- Members page -> "Withdrawals after selection" (hosts only, since reasons can
  be personal) shows a count per member, then every withdrawal with its
  reason, filterable by member.
- If the migration hasn't run, withdrawing still works. The email then says
  it couldn't be recorded, so the email is the only copy of the reason.

## E2C sheet 403 + the API key shown on the page (2026-11-10)

The E2C import started failing with `403 Forbidden`. Probed directly: the
API key is valid, but Google answers "The caller does not have permission"
- the sheet is no longer shared "Anyone with the link can view", which is
the only way an API key can read it. The club's service account couldn't
read it either (it was never shared with it). The fix is the sheet
owner's: share it with the service account (Viewer - the more private
option) or turn link sharing back on.

`_api_get` in `e2c_import.py` now retries as the service account on a
401/403, so either kind of sharing works with no further code change.
It also raises `SheetReadError` with a plain message instead of letting
`requests`' own error through - that one includes the full request URL,
`?key=...` and all, and the import dialog and the slip dialog both printed
it on screen. **Never show a raw `requests` exception to a user** when the
URL carries a key.

## Unsubscribe from non-essential emails (2026-11-10)

A toggle on the Home page ("Emails") sets `users.unsubscribed_nonessential`.
It stops only the two BULK competition emails - "New event you're eligible
for" (`_email_new_event`) and "Date change" (`_notify_date_change`, still
sent to anyone who volunteered for that competition). Everything addressed
to the person (selected, team change, not attending, bot-status and result
reminders, parts, queries, messages, merch, website review), plus
announcements and meetings, always goes out - the host's rule was "only
mails where the person is tagged, announcements or meetings". **Any new
bulk email added later should check this flag too.** Until the migration
runs, the Home section says so instead of showing the toggle.

## Picking sister-club students for an event (2026-11-10)

In the Finalize team dialog (now on every upcoming event, volunteers or
not) a host can also pick students from the sister clubs - D2S, CubXL,
Digex, Ad-Hoc (`SISTER_CLUBS`, the CLUB column of Exun's members sheet,
`EXUN_DATA_SHEET_URL`) - filtered to the event's class range. They have no
accounts, so they live in `event_guest_selections` (keyed by admission
no.), show as "Name (Club)" on the event card and in Nike's List's gold
boxes, count against the cap and toward "team names finalized", and get a
"You've been selected" email (`_email_guest_selected`) when added. Removing
one sends nothing. `slip_roster.load_exun_students` now also returns
`club` and `email` (school email first). E2C sync never touches these rows.

Same day: the dialog's RoboKnights box now offers **every** member in the
event's class range, not just volunteers (volunteers listed first, the rest
marked "(didn't volunteer)"; Exun, staff and disabled accounts never
offered). Picking a non-volunteer inserts their `event_volunteers` row
already `selected` and sends the usual selected email.

Same day: someone listed under more than one club (17 people - e.g. on the
Exun team and in D2S) is offered once per club, labelled "[also in X]", and
the host picks which club they go as. Options are keyed "adm|club"; picking
the same person twice is refused on save, and switching an already-picked
person's club just relabels their row (no second email).

## E2C header parsing + Nike's List every 15 minutes (2026-11-12)

**NYRC 2027 "isn't on the E2C sheet" (permission slip).** It was. Its
header is name / blank / blank / "Offline" / status, every cell formatted
22pt, and `_split_into_blocks` only counted FILLED big-font cells as a
run, so the name looked like a lone annotation: NYRC was glued onto the
competition above and a block called "Offline" started instead. Blank
big-font cells now continue a header run (the run must still start on a
filled cell and hold 2+ filled ones, so a lone annotation is still not a
boundary). Second case fixed alongside: TechBuzz 2026 has a SMALL-font
blank row between its name and "Hybrid"; a name followed within 2 blank
rows by a big-font mode word (MODE_VALUES) is now a boundary too. Result
on the live sheet: 0 blocks named after a mode word (there were 2), and
NYRC, Techathlon'26 and TechBuzz 2026 all found as themselves.

**Nike's List sync now runs every 15 minutes** (`nike-list-sync.yml`,
was daily). The in-app rebuild (`request_nike_list_sync`) only fires from
the Competitions page, is lost if Streamlit Cloud restarts during its
15-second debounce, and never fires for direct database edits. Renames on
the Members page and in the verify-your-details popup now request a
rebuild too. Note the rebuild rewrites every cell of the bot tab, so
anything typed into it by hand is overwritten on the next run, as it
already was.

## UI refresh, phase 1: theme (2026-11-13)

The student asked for the dashboard to look better, done in phases. Phase 1 is
`.streamlit/config.toml` only, no new CSS: page #1A1A1C, cards/inputs #262629,
sidebar #131314 (three layers, so cards read as raised), tuned status colours,
gold-led chart palette, JetBrains Mono for code, tighter heading scale, pill
buttons, 14px radius. The login splash background in app.py was matched to the
new page colour. Emails and the Clio/Nike sheets still use #242424 on purpose
(they're separate surfaces). Planned next: phase 2 Home page, phase 3 the
shared page pattern (headers, metric rows, filters) across the big pages,
phase 4 forms/dialogs and cleanup of leftover emojis and dividers.

## UI refresh, phase 2: Home page (2026-11-13)

`app_pages/home.py`, native components only. A "Next up" card at the top shows
the nearest competition or meeting with a days-to-go count. Status text became
badges (selected / volunteered / date / venue on one line per card), "(s)"
plurals are real plurals via `_n()`, Quick links is a wrapping horizontal row,
and the Discord ID and email preference moved into expanders under "Your
settings" (Discord stays open until an ID is linked). No data or logic changed;
all `rkcard_home_*` keys are kept so the hover CSS still applies. Tested with
AppTest through a wrapper that stubs `st.page_link` (it can't resolve pages
outside `st.navigation`).

Home scroll fix (2026-11-13): the student found Home too long to scroll. The
three lists (competitions, meetings, borrowed parts) are now tabs under "Coming
up for you", and competitions are ONE card per competition with its events as
badges (green = selected, violet = volunteered) instead of one card per event.
The "My competitions" metric counts competitions, not events, to match.

Home follow-up (2026-11-19, student picked from a list): the title greets by
IST time of day ("Good morning/afternoon/evening, Name"; before 5 AM counts
as evening). The metric strip shows only NON-ZERO counts, always in four
columns so a lone tile keeps its size, and is skipped entirely when all are
zero, so "Next up" is the first card. The Meetings tab says "+N more on the
Meetings page" past five. Announcements are separated by container gaps
(`gap="medium"` outside, `"xxsmall"` per item) instead of `st.divider()`.

## UI refresh, phase 3a: Competitions scroll (2026-11-13)

Each competition card's events now sit inside `st.expander(key=f"comp_events_{cid}")`
("Events (14) · you're in 2") instead of always being listed, because the page
was a very long scroll. Open by default only for upcoming competitions the
viewer is in, and for whatever a search/filter has narrowed to. The key keeps
it open across the reruns volunteering/finalizing cause. The change is a pure
re-indent of the events block (so `git blame` on those ~300 lines points here);
no logic changed. The "Event details" expander inside is now nested, which this
Streamlit version allows.

## UI refresh, phase 3b: Inventory + expected-back dates (2026-11-19)

Inventory already had the shared pattern (title, 4 bordered metrics, search +
segmented filter), so this is polish plus one real addition the student asked
for: **on-loan parts now show when they're expected back, to everyone.**

- `loans_by_part_id` (every approved loan, NOT owner-filtered) feeds
  `expected_back_badge()`: a grey "Back by 24 Nov" (or "Next back" when a
  card's units are due on different dates) under the "on loan" badge, on both
  serialised and loose-item cards. Overdue shows orange "Was due 18 Nov", not
  red, because every member sees it. No due date (old loans, host-flipped
  status) → no badge. The badge's help text says it's the date agreed at
  approval and can change, which is the "tentative" the student asked for.
- The badge never names the borrower. WHO has a part is still owner/host only
  (`active_loan_by_part_id`), and their "lent to X" captions now end in
  "· back by 24 Nov"; "Manage units" rows show it under the On loan badge.
- The "On loan" filter sorts soonest-back first (no date last).
- Smaller: title "Parts inventory" + a one-line caption, metric help text,
  the read-only notice and the column headers are captions instead of an
  info box / bold text.

No data or schema change: `requests.due_date` has existed since the loan
due-dates chunk. Tested with AppTest on made-up parts/loans (non-host and
host), including an overdue loan and a loan with no date.

## Login screen polish (2026-11-19)

All in `app.py`'s login screen, no new CSS:
- The email/password fields + Log in button are an `st.form("login_form",
  border=False)` so **Enter submits**. "Forgot password?" stays outside it
  (a form holds only its own submit button).
- `friendly_auth_error(error, action)` replaces raw Supabase text on log in,
  sign up and resend: wrong password, unconfirmed email, weak password,
  already registered, rate limit. Anything else gets a generic line and the
  real error is printed to the server log.
- Sign up checks name, phone and password length (`MIN_PASSWORD_LENGTH = 6`,
  Supabase's default) BEFORE calling Supabase, and shows the rule under the
  box. If the project's minimum is ever raised, Supabase's own message (which
  names the real minimum) still comes through.
- The divider under "Continue with Google" is an "or use your email and
  password" caption; the stay-logged-in note is plain English now.

Tested with AppTest against a MagicMock Supabase client (the real login
screen writes a `google_pkce_state` row on every load, so the test stubs
`shared.get_client`). Enter-to-submit can't be pressed in AppTest; it's
Streamlit's default for forms (`enter_to_submit=True`).

## Competition registration fees (2026-11-13, first used for NYRC 2027)

Host's rule: every event's registration fee (NYRC: ₹1,500) is split evenly
between everyone selected for it, sister-club guests included; a member's total
is the sum over their events. `fee_math.py` (no Streamlit, so email scripts use
the same arithmetic; shares round UP to the rupee) and `comp_fees.py`
(`render_fees(comp, events)`, called on every competition card).

- Host: "Registration fees" expander on the card: fee per event, UPI ID, payee,
  QR upload; expected/confirmed totals; Confirm/Reject on each screenshot
  (Reject emails the member); a table of who owes what.
- Selected member: "Registration fee · ₹X" expander: breakdown per event, QR,
  UPI ID, screenshot upload ("I've paid"). Hosts who are selected see it too.
- Guests have no account: they reply to the fee email with the screenshot and a
  host marks them off by hand.
- Data: `competitions.fee_per_event/fee_upi_id/fee_payee_name/fee_qr_path` and
  `competition_payments` (unique per competition+user). Migration at the end of
  `supabase_schema.sql`; until it runs, hosts see a note and members nothing.
  The UPI ID/QR are in the DB and the private `competition-payments` bucket
  (created 2026-11-13 with the service key), never in this public repo.

## Inter-school consent forms emailed automatically (2026-11-26)

Host's request: "automatically send interschool consent forms to individual
people 2 days before the event". `consent_send.py` (no Streamlit, nothing
runs at import; tested by `python test_consent_send.py` on made-up data and a
fake database) is called from the end of `send_due_reminders.py`, so it runs
in the 9am IST reminder job with the secrets that job already has.

- **Who:** everyone SELECTED for an offline or hybrid event at a competition
  being attended (not `not_attending`, not `is_past`). Online-only students get
  nothing, the same rule as the permission slip (`event_mode` copies
  `slip_roster.default_mode`, which can't be imported here because it pulls in
  Streamlit through `e2c_import` -> `shared`; keep the two in step). One email
  per student per competition, however many events.
- **What:** the same pre-filled .docx the Consent form page gives
  (`build_consent_docx`), attached to an email to the student's own address,
  plus a short DM if their Discord is linked.
- **Two-day competitions get one form per day, both attached** (host's call,
  over the alternatives of using each event's own day or skipping them). The
  email lists each day's date, and the files are named "Day 1" / "Day 2".
  `competition_days` takes the number of days from `competitions.event_days`
  (saved by the permission slip dialog). The E2C date text the slip dialog
  reads isn't available to the job, so **a two-day competition with no slip
  made yet is treated as one day**.
- **When and once:** competitions 1 or 2 days away, so someone selected late
  still gets theirs. `event_volunteers.consent_form_sent` (migration at the end
  of `supabase_schema.sql`) is ticked on every row it covered. A failed email
  isn't ticked, so the next morning retries. **Until that migration is run,
  nothing is sent** and the run prints that it was skipped.
- Logs print counts and competition names only; this repo's Actions logs are
  public.
- **Sister-club students too (same day, host's request after asking about
  NYRC):** picks from Exun, D2S etc. (`event_guest_selections`, no account)
  are emailed the same forms, built from the details on their row (name,
  adm, grade, section, email from Exun's members sheet). Their email says to
  reply for corrections instead of pointing at the dashboard, which they
  can't log in to. No DM (no linked Discord). A pick with no email is
  skipped. A pick who is also a selected member for that competition (same
  email) gets only the member email, sent or not. Ticked by
  `event_guest_selections.consent_form_sent` (its own migration); without
  it, members still get theirs and only the sister-club students wait.
- **Guardian table squashed on phones (2026-11-28).** The host reported the
  form "looks broken on phone" while it looked right in Word. The template,
  which is the school's file exported from Google Docs, wrote table
  measurements as decimals (`w:w="10425.0"`, cell margins `"100.0"`, also in
  styles.xml) and gave no cell its own width (`<w:tcW>`). Word copes; phone
  viewers can squash the table. Fixed in `static/consent_form_template.docx`
  without changing its look: whole numbers, and `tcW` 2205/8220 on every cell
  (the template's own grid). A first attempt made the rows taller instead; the
  host said to keep their format, so that was undone. Phone rendering itself
  was not verified here (no phone viewer available). NYRC forms were emailed
  twice on 2026-11-28: the original, then an apology with the taller-row
  version. The host said not to send a third time.
