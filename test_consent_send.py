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


class FakeQuery:
    # Just enough of supabase's query builder for consent_send.py.
    def __init__(self, db, table):
        self.db, self.table, self.filters, self.update_values = db, table, [], None

    def select(self, *_):
        return self

    def eq(self, col, val):
        if col not in self.db.columns.get(self.table, {col}):
            self.db.missing_column = True
        self.filters.append(lambda r: r.get(col) == val)
        return self

    def in_(self, col, vals):
        self.filters.append(lambda r: r.get(col) in vals)
        return self

    def update(self, values):
        self.update_values = values
        return self

    def execute(self):
        if self.db.missing_column:
            raise RuntimeError("column does not exist")
        rows = [r for r in self.db.tables[self.table] if all(f(r) for f in self.filters)]
        if self.update_values is not None:
            for r in rows:
                r.update(self.update_values)
        return type("Result", (), {"data": [dict(r) for r in rows]})


class FakeClient:
    def __init__(self, has_column=True):
        import copy
        self.tables = {
            "competitions": copy.deepcopy(COMPS), "competition_events": copy.deepcopy(EVENTS),
            "event_volunteers": copy.deepcopy(VOLUNTEERS), "users": copy.deepcopy(USERS),
        }
        self.columns = {} if has_column else {"event_volunteers": {"selected", "volunteer_id", "event_id", "user_id"}}
        self.missing_column = False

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
assert sorted(e[0] for e in emails) == ["a@example.com", "b@example.com"], emails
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
