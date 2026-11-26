# Checks consent_send.py with made-up data and a fake database, so nothing
# is emailed or written. Run: python test_consent_send.py

import io
import zipfile
from datetime import date

from consent_send import competition_days, event_mode, forms_to_send, send_interschool_consent_forms

TODAY = date(2027, 1, 10)

COMPS = [
    # In 2 days, offline, two days long (a day-2-only event).
    {"competition_id": 1, "name": "Test Robofest", "competition_date": "2027-01-12", "venue": "Test School",
     "mode": "offline", "event_modes": {"web quiz": "online"}, "event_days": {"sumo": [2]},
     "not_attending": False, "is_past": False},
    # In 5 days: outside the window.
    {"competition_id": 2, "name": "Later Fest", "competition_date": "2027-01-15", "venue": "",
     "mode": "offline", "not_attending": False, "is_past": False},
]
EVENTS = [
    {"event_id": 10, "competition_id": 1, "name": "Line Follower"},
    {"event_id": 11, "competition_id": 1, "name": "Sumo"},
    {"event_id": 12, "competition_id": 1, "name": "Web Quiz"},
    {"event_id": 20, "competition_id": 2, "name": "Maze"},
]
USERS = [
    {"user_id": "a", "name": "Test Student A", "email": "a@example.com", "grade": 9, "section": "B",
     "admission_no": "R00001", "discord_user_id": "111"},
    {"user_id": "b", "name": "Test Student B", "email": "b@example.com", "grade": 11, "section": "C",
     "admission_no": "R00002", "discord_user_id": None},
    {"user_id": "c", "name": "Test Student C", "email": "c@example.com", "grade": 8, "section": "A",
     "admission_no": "R00003", "discord_user_id": None},
]
VOLUNTEERS = [
    # A: two offline events at comp 1 -> ONE email, a form for each day.
    {"volunteer_id": 100, "event_id": 10, "user_id": "a", "selected": True, "consent_form_sent": False},
    {"volunteer_id": 101, "event_id": 11, "user_id": "a", "selected": True, "consent_form_sent": False},
    # B: only the day-2 event -> still both days' forms.
    {"volunteer_id": 102, "event_id": 11, "user_id": "b", "selected": True, "consent_form_sent": False},
    # C: only the online event -> no form.
    {"volunteer_id": 103, "event_id": 12, "user_id": "c", "selected": True, "consent_form_sent": False},
    # C volunteered but isn't selected for line follower -> no form.
    {"volunteer_id": 104, "event_id": 10, "user_id": "c", "selected": False, "consent_form_sent": False},
    # Comp 2 is outside the window.
    {"volunteer_id": 105, "event_id": 20, "user_id": "b", "selected": True, "consent_form_sent": False},
]


GUESTS = [
    # A sister-club (Exun) student picked for two offline events -> one email.
    {"guest_id": 500, "event_id": 10, "adm": "R09999", "name": "Guest Student X", "club": "Exun",
     "grade": 10, "section": "D", "email": "x@example.com", "consent_form_sent": False},
    {"guest_id": 501, "event_id": 11, "adm": "R09999", "name": "Guest Student X", "club": "Exun",
     "grade": 10, "section": "D", "email": "x@example.com", "consent_form_sent": False},
    # Picked only for the online event -> nothing.
    {"guest_id": 502, "event_id": 12, "adm": "R09998", "name": "Guest Student Y", "club": "D2S",
     "grade": 9, "section": "A", "email": "y@example.com", "consent_form_sent": False},
    # No email on file -> nothing (can't be sent).
    {"guest_id": 503, "event_id": 10, "adm": "R09997", "name": "Guest Student Z", "club": "Digex",
     "grade": 9, "section": "A", "email": None, "consent_form_sent": False},
    # Same email as member A (listed in both) -> A's member email only.
    {"guest_id": 504, "event_id": 10, "adm": "R00001", "name": "Test Student A", "club": "Exun",
     "grade": 9, "section": "B", "email": "A@example.com", "consent_form_sent": False},
]


class FakeQuery:
    # Just enough of supabase's query builder for consent_send.py.
    def __init__(self, db, table):
        self.db, self.table, self.filters, self.update_values = db, table, [], None
        self.missing_column = False

    def select(self, *_):
        return self

    def eq(self, col, val):
        if col in self.db.missing.get(self.table, ()):
            self.missing_column = True
        self.filters.append(lambda r: r.get(col) == val)
        return self

    def in_(self, col, vals):
        self.filters.append(lambda r: r.get(col) in vals)
        return self

    def update(self, values):
        self.update_values = values
        return self

    def execute(self):
        if self.missing_column:
            raise RuntimeError("column does not exist")
        rows = [r for r in self.db.tables[self.table] if all(f(r) for f in self.filters)]
        if self.update_values is not None:
            for r in rows:
                r.update(self.update_values)
        return type("Result", (), {"data": [dict(r) for r in rows]})


class FakeClient:
    def __init__(self, has_column=True, guests_have_column=True):
        import copy
        self.tables = {
            "competitions": copy.deepcopy(COMPS), "competition_events": copy.deepcopy(EVENTS),
            "event_volunteers": copy.deepcopy(VOLUNTEERS), "users": copy.deepcopy(USERS),
            "event_guest_selections": copy.deepcopy(GUESTS),
        }
        # Columns whose migration "hasn't been run" in this fake database.
        self.missing = {}
        if not has_column:
            self.missing["event_volunteers"] = {"consent_form_sent"}
        if not guests_have_column:
            self.missing["event_guest_selections"] = {"consent_form_sent"}

    def table(self, name):
        return FakeQuery(self, name)


def run(client):
    emails, dms = [], []
    send_interschool_consent_forms(
        client, TODAY,
        lambda to, subject, body, attachments: emails.append((to, subject, body, attachments)),
        lambda uid, text: dms.append((uid, text)),
        "https://example.com",
    )
    return emails, dms


def docx_text(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.read("word/document.xml").decode("utf-8")


# Pure helpers.
assert event_mode("Virtual Warriors (Online)", "offline") == "online"
assert event_mode("Web Quiz", "offline", {"web quiz": "online"}) == "online"
assert event_mode("Sumo", "hybrid") == "hybrid"
assert [d.isoformat() for d in competition_days(COMPS[0])] == ["2027-01-12", "2027-01-13"]
assert [d.isoformat() for d in competition_days(COMPS[1])] == ["2027-01-15"]

# Who gets an email.
users = {u["user_id"]: u for u in USERS}
selected = [v for v in VOLUNTEERS if v["selected"]]
forms = {f["user"]["user_id"]: f for f in forms_to_send(COMPS[:1], EVENTS, selected, users)}
assert set(forms) == {"a", "b"}, forms.keys()
assert sorted(forms["a"]["volunteer_ids"]) == [100, 101]

# The full send, against the fake database.
client = FakeClient()
emails, dms = run(client)
assert sorted(e[0] for e in emails) == ["a@example.com", "b@example.com", "x@example.com"], emails
x_email = next(e for e in emails if e[0] == "x@example.com")
assert "Line Follower, Sumo" in x_email[2] and len(x_email[3]) == 2
assert "Reply to this email" in x_email[2] and "Consent form on the dashboard" not in x_email[2]
x_xml = docx_text(x_email[3][0][1])
assert "Guest Student X" in x_xml and "R09999" in x_xml and "Test Robofest" in x_xml
guests_sent = {g["guest_id"] for g in client.tables["event_guest_selections"] if g["consent_form_sent"]}
assert guests_sent == {500, 501}, guests_sent
a_email = next(e for e in emails if e[0] == "a@example.com")
assert "Test Robofest" in a_email[1] and "Tue 12 Jan - Wed 13 Jan" in a_email[1], a_email[1]
assert "Line Follower, Sumo" in a_email[2] and "Day 2: Wednesday, 13 Jan 2027" in a_email[2]
assert [n for n, _ in a_email[3]] == [
    "Consent form - Test Robofest - Day 1 - Test Student A.docx",
    "Consent form - Test Robofest - Day 2 - Test Student A.docx",
]
day1, day2 = docx_text(a_email[3][0][1]), docx_text(a_email[3][1][1])
assert "Test Student A" in day1 and "R00001" in day1 and "Tuesday" in day1 and "12 Jan 2027" in day1
assert "Wednesday" in day2 and "13 Jan 2027" in day2
assert len(dms) == 1 and dms[0][0] == "111" and "one per day" in dms[0][1]  # B has no Discord linked
sent = {v["volunteer_id"] for v in client.tables["event_volunteers"] if v["consent_form_sent"]}
assert sent == {100, 101, 102}, sent

# A one-day competition: one form, no "Day 1" in the name.
one_day = [dict(COMPS[0], event_days=None)]
form = forms_to_send(one_day, EVENTS, selected, users)[0]
from consent_send import email_text, form_attachments
subject, body = email_text(form, "https://example.com")
assert subject.endswith("(Tue 12 Jan)") and "Day 1" not in body
assert len(form_attachments(form)) == 1 and "Day" not in form_attachments(form)[0][0]

# Second run the same day sends nothing new.
emails, dms = run(client)
assert emails == [] and dms == []

# Someone selected late (1 day before) still gets one.
client.tables["event_volunteers"].append(
    {"volunteer_id": 106, "event_id": 10, "user_id": "c", "selected": True, "consent_form_sent": False})
emails, _ = run(client)
assert [e[0] for e in emails] == ["c@example.com"]

# Guest migration not run: members still get theirs, guests wait.
emails, _ = run(FakeClient(guests_have_column=False))
assert sorted(e[0] for e in emails) == ["a@example.com", "b@example.com"], emails

# Migration not run: nothing sent, nothing crashes.
emails, dms = run(FakeClient(has_column=False))
assert emails == [] and dms == []

# A failed email isn't ticked, so it's retried next run.
client = FakeClient()
def failing(*_):
    raise OSError("smtp down")
send_interschool_consent_forms(client, TODAY, failing, lambda *_: None, "https://example.com")
assert not any(v["consent_form_sent"] for v in client.tables["event_volunteers"])

print("All consent_send tests passed.")
