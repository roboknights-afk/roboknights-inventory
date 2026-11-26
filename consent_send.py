# Emails each student their filled-in inter-school consent form, 2 days
# before the competition (2026-11-26, host's request). It's the same .docx
# the Consent form page gives them (consent_docx.build_consent_docx), sent as
# an email attachment to the student's own address, plus a short Discord DM
# to them only, so nobody has to remember to go and download it.
#
# Run by send_due_reminders.py in the 9am IST reminder run. Its own module,
# with no Streamlit import and no work done at import time, so test_consent_send.py
# can check who gets what without sending anything.
#
# Who gets one: everyone SELECTED (not just volunteered) for an offline or
# hybrid event at a competition the club is attending, including
# sister-club students (Exun, D2S, ...) a host picked for an event, who have
# no account (event_guest_selections). An online event means
# nobody leaves school, so a student whose events are all online gets none
# (the same rule as the permission slip). A student in two events gets one
# email, not two. A two-day competition sends one form per day, both in the
# same email (see competition_days).
#
# When: 2 days before. Someone selected later (1 day before) still gets
# theirs on the next morning run. Each is sent once: event_volunteers.
# consent_form_sent is ticked on every one of their rows for that
# competition (migration at the end of supabase_schema.sql). Until that
# migration is run, nothing is sent and the run says so.
#
# PRIVACY: the form carries the student's name and admission number, and the
# Actions logs of this repo are public, so nothing here prints a name.

import re
from datetime import timedelta

from consent_docx import build_consent_docx

DAYS_BEFORE = 2

# Same rule as slip_roster.default_mode (not imported: slip_roster pulls in
# e2c_import, which imports shared.py and Streamlit). Keep the two in step.
_MODES = ("offline", "hybrid", "online")


def event_mode(event_name, competition_mode, stored_modes=None):
    stored = (stored_modes or {}).get((event_name or "").strip().lower())
    if stored in _MODES:
        return stored
    if re.search(r"\(\s*online\s*\)", event_name or "", re.I):
        return "online"
    mode = (competition_mode or "").strip().lower()
    return mode if mode in _MODES else "offline"


def competition_days(comp):
    """Every date the competition runs, first to last. A two-day competition
    is known from competitions.event_days, which the permission slip dialog
    saves (e.g. {"sumo": [2], "pygrammar": [1, 2]}): the highest day number
    in it is how many days there are. Nothing saved = one day. (The E2C date
    text the slip dialog reads isn't available to this scheduled job.)"""
    from datetime import date

    n_days = 1
    for days in (comp.get("event_days") or {}).values():
        if isinstance(days, list):
            n_days = max([n_days] + [d for d in days if isinstance(d, int) and 1 <= d <= 7])
    first = date.fromisoformat(comp["competition_date"])
    return [first + timedelta(days=n) for n in range(n_days)]


def forms_to_send(competitions, events, volunteers, users, guests=(), member_emails=()):
    """Works out every email to send. Pure: takes plain lists of rows (only
    competitions already in the send window, only unsent selected volunteer
    rows and unsent sister-club picks) and returns one dict per (student,
    competition): {"user", "competition", "days", "event_names",
    "volunteer_ids", "guest_ids", "is_guest"}.
    "days" is every day of the competition: for a two-day competition the
    student gets a form for BOTH days (host's call, 2026-11-26), so whichever
    day they end up competing on, they have the right one."""
    comps = {c["competition_id"]: c for c in competitions}
    events_by_id = {e["event_id"]: e for e in events if e["competition_id"] in comps}
    found = {}
    for v in volunteers:
        event = events_by_id.get(v["event_id"])
        user = users.get(v["user_id"])
        if not event or not user or not user.get("email"):
            continue
        comp = comps[event["competition_id"]]
        if event_mode(event["name"], comp.get("mode"), comp.get("event_modes")) == "online":
            continue
        form = found.setdefault((v["user_id"], comp["competition_id"]), {
            "user": user, "competition": comp, "days": competition_days(comp),
            "event_names": [], "volunteer_ids": [], "guest_ids": [], "is_guest": False,
        })
        form["event_names"].append(event["name"])
        form["volunteer_ids"].append(v["volunteer_id"])

    # Sister-club students (Exun, D2S, ...) picked in the Finalize team dialog
    # (2026-11-26, host's request). They have no account, so their details
    # come from their event_guest_selections row (copied from Exun's members
    # sheet), keyed by admission no. Someone who is ALSO a selected member for
    # the same competition (same email address) gets only the member email:
    # member_emails is {(lower-case email, competition_id)} for every selected
    # member, sent already or not, so they aren't sent a second one later.
    member_emails = set(member_emails) | {
        (f["user"]["email"].strip().lower(), cid) for (_, cid), f in found.items()
    }
    for g in guests:
        event = events_by_id.get(g["event_id"])
        email = (g.get("email") or "").strip()
        if not event or not email:
            continue
        comp = comps[event["competition_id"]]
        if (email.lower(), comp["competition_id"]) in member_emails:
            continue
        if event_mode(event["name"], comp.get("mode"), comp.get("event_modes")) == "online":
            continue
        person = {
            "name": g.get("name"), "email": email, "grade": g.get("grade"),
            "section": g.get("section"), "admission_no": g.get("adm"), "discord_user_id": None,
        }
        form = found.setdefault(("guest:" + str(g["adm"]).strip().upper(), comp["competition_id"]), {
            "user": person, "competition": comp, "days": competition_days(comp),
            "event_names": [], "volunteer_ids": [], "guest_ids": [], "is_guest": True,
        })
        form["event_names"].append(event["name"])
        form["guest_ids"].append(g["guest_id"])
    return list(found.values())


def form_attachments(form):
    # -> [(file name, .docx bytes)], one per day, each filled in exactly as
    # the Consent form page would fill it for that date.
    user, comp = form["user"], form["competition"]
    name = (user.get("name") or "").strip()
    two_or_more = len(form["days"]) > 1
    attachments = []
    for number, day in enumerate(form["days"], 1):
        data = build_consent_docx(
            name, str(user.get("admission_no") or "").strip(), str(user.get("grade") or "").strip(),
            (user.get("section") or "").strip(), comp["name"].strip(), day.strftime("%A"),
            day.strftime("%d %b %Y"), (comp.get("venue") or "").strip(),
        )
        label = f" - Day {number}" if two_or_more else ""
        attachments.append((f"Consent form - {comp['name'].strip()}{label} - {name or 'student'}.docx", data))
    return attachments


def _short(day):
    return day.strftime("%a %d %b")


def email_text(form, app_url):
    comp, days = form["competition"], form["days"]
    events = ", ".join(form["event_names"])
    if form.get("is_guest"):
        fix_line = "Something on the form wrong? Reply to this email and a RoboKnights host will sort it out."
    else:
        fix_line = (
            f"Something on the form wrong? Download a corrected copy from Consent form on the "
            f"dashboard, or ask a host: {app_url}"
        )
    if len(days) == 1:
        day = days[0]
        subject = f"Your consent form for {comp['name']} ({_short(day)})"
        body = (
            f"You're selected for {events} at {comp['name']} on {day.strftime('%A, %d %b %Y')}. "
            f"Your inter-school consent form is attached, already filled in with your details.\n\n"
            f"1. Print it.\n"
            f"2. Have your parent or guardian fill in their name, relation, mobile, email and the "
            f"date, and sign it.\n"
            f"3. **Bring it with you on the day of the event.**\n\n"
            + fix_line
        )
        return subject, body
    span = f"{_short(days[0])} - {_short(days[-1])}"
    day_lines = "\n".join(
        f"- Day {n}: {d.strftime('%A, %d %b %Y')}" for n, d in enumerate(days, 1)
    )
    subject = f"Your consent forms for {comp['name']} ({span})"
    body = (
        f"You're selected for {events} at {comp['name']}, which runs over {len(days)} days:\n\n"
        f"{day_lines}\n\n"
        f"There's one consent form for each day attached, already filled in with your details "
        f"(the file names say which day).\n\n"
        f"1. Print the form for each day you'll be at the event. If you're not sure, print both.\n"
        f"2. Have your parent or guardian fill in their name, relation, mobile, email and the "
        f"date on each, and sign them.\n"
        f"3. **Bring the right form with you on each day you go.**\n\n"
        + fix_line
    )
    return subject, body


def dm_text(form, app_url):
    comp, days = form["competition"], form["days"]
    if len(days) == 1:
        what = f"Your consent form for {comp['name']} ({_short(days[0])}) is in your school email."
    else:
        what = (
            f"Your consent forms for {comp['name']} ({_short(days[0])} - {_short(days[-1])}), "
            f"one per day, are in your school email."
        )
    return (
        f":memo: **{what}**\n"
        f"Print, get signed by your parent/guardian, and bring on the day. "
        f"You can also download it from Consent form on the dashboard: <{app_url}>"
    )


def send_interschool_consent_forms(client, today, send_email, send_dm, app_url):
    # client: a supabase client. send_email(to, subject, body, attachments)
    # and send_dm(discord_user_id, text) are passed in so the reminder
    # script's own senders are used and a test can swap in fakes.
    window = [(today + timedelta(days=n)).isoformat() for n in range(1, DAYS_BEFORE + 1)]
    competitions = [
        c for c in client.table("competitions").select("*")
        .in_("competition_date", window).eq("not_attending", False).execute().data
        if not c.get("is_past")
    ]
    if not competitions:
        print("No inter-school consent forms to send.")
        return
    events = (
        client.table("competition_events").select("event_id, competition_id, name")
        .in_("competition_id", [c["competition_id"] for c in competitions]).execute().data
    )
    if not events:
        print("No inter-school consent forms to send.")
        return
    try:
        volunteers = (
            client.table("event_volunteers").select("volunteer_id, event_id, user_id")
            .in_("event_id", [e["event_id"] for e in events])
            .eq("selected", True).eq("consent_form_sent", False).execute().data
        )
    except Exception as e:
        print(f"Inter-school consent forms NOT sent: run the consent_form_sent migration ({type(e).__name__}).")
        return
    users = {
        u["user_id"]: u for u in client.table("users")
        .select("user_id, name, email, grade, section, admission_no, discord_user_id").execute().data
    }
    try:
        guests = (
            client.table("event_guest_selections").select("guest_id, event_id, adm, name, grade, section, email")
            .in_("event_id", [e["event_id"] for e in events]).eq("consent_form_sent", False).execute().data
        )
    except Exception as e:
        # Members still get theirs; only the sister-club students wait for the migration.
        print(f"Sister-club consent forms NOT sent: run the event_guest_selections migration ({type(e).__name__}).")
        guests = []

    # Every selected member's email per competition, sent already or not, so a
    # sister-club pick who is also a member is never emailed twice.
    comp_of_event = {e["event_id"]: e["competition_id"] for e in events}
    member_emails = set()
    if guests:
        for v in (
            client.table("event_volunteers").select("event_id, user_id")
            .in_("event_id", list(comp_of_event)).eq("selected", True).execute().data
        ):
            email = (users.get(v["user_id"]) or {}).get("email")
            if email:
                member_emails.add((email.strip().lower(), comp_of_event[v["event_id"]]))

    sent = 0
    for form in forms_to_send(competitions, events, volunteers, users, guests, member_emails):
        subject, body = email_text(form, app_url)
        try:
            send_email(form["user"]["email"], subject, body, form_attachments(form))
        except Exception as e:
            # Not ticked, so tomorrow's run tries again (if it's still in the window).
            print(f"Couldn't email a consent form for {form['competition']['name']} ({type(e).__name__}).")
            continue
        if form["user"].get("discord_user_id"):  # not linked = email only
            send_dm(form["user"]["discord_user_id"], dm_text(form, app_url))
        if form["volunteer_ids"]:
            client.table("event_volunteers").update({"consent_form_sent": True}).in_(
                "volunteer_id", form["volunteer_ids"]
            ).execute()
        if form["guest_ids"]:
            client.table("event_guest_selections").update({"consent_form_sent": True}).in_(
                "guest_id", form["guest_ids"]
            ).execute()
        sent += 1
    print(f"Sent {sent} inter-school consent form(s).")
