"""DT-16 live check: the full demo journey over real HTTP against a running server.

    python manage.py seed_demo
    python manage.py runserver 127.0.0.1:8000
    python tools/live_smoke.py http://127.0.0.1:8000

Creates one new opportunity per run and completes the resulting placement, so it can be re-run.
"""
import http.cookiejar
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PW = "demo-InternTrack-2026"
D = "@demo.interntrack.example"
RUN = str(int(time.time()))[-5:]


class Browser:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def csrf(self):
        return next(c.value for c in self.jar if c.name == "csrftoken")

    def get(self, path):
        try:
            r = self.op.open(BASE + path)
            return r.status, r.geturl(), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, path, e.read().decode()

    def post(self, path, data):
        data = dict(data, csrfmiddlewaretoken=self.csrf())
        req = urllib.request.Request(BASE + path, urllib.parse.urlencode(data).encode(),
                                     headers={"Referer": BASE + path})
        try:
            r = self.op.open(req)
            return r.status, r.geturl(), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, path, e.read().decode()

    def login(self, who):
        self.get("/login/")
        return self.post("/login/", {"username": who + D, "password": PW})


def check(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        sys.exit(1)


title = f"Smoke Test Intern {RUN}"
rep = Browser()
s, url, html = rep.login("ravi.rep")
check("rep login lands on /org/opportunities/", url.endswith("/org/opportunities/"))
dl = (datetime.now() + timedelta(days=9)).strftime("%Y-%m-%dT%H:%M")
start = (datetime.now() + timedelta(days=20)).strftime("%Y-%m-%d")
end = (datetime.now() + timedelta(days=80)).strftime("%Y-%m-%d")
rep.get("/org/opportunities/new/")
mentor = re.search(r'<option value="(\d+)">Ravi Rep', rep.get("/org/opportunities/new/")[2]).group(1)
s, url, html = rep.post("/org/opportunities/new/", {
    "title": title, "description": "Smoke", "eligibility": "Any year", "mode": "REMOTE", "location": "",
    "start_date": start, "end_date": end, "deadline": dl, "mentor": mentor, "action": "submit"})
check("rep submits for review", "sent to the coordinator for review" in html and "Pending Review" in html)

coord = Browser()
s, url, html = coord.login("coordinator")
check("coordinator lands on Needs action queue", url.endswith("/coordinator/") and "waiting for review" in html)
s, url, html = coord.get("/coordinator/opportunities/")
ids = re.findall(r'<h2>([^<]+)</h2>.*?/coordinator/opportunities/(\d+)/approve/', html, re.S)
opp_id = dict(ids)[title]
s, url, html = coord.post(f"/coordinator/opportunities/{opp_id}/approve/", {})
check("coordinator approves -> published", "is published" in html)

stu = Browser()
s, url, html = stu.login("student1")
check("student lands on opportunity list", url.endswith("/opportunities/") and title in html)
check("deadline shown in IST", "IST" in html)
s, url, html = stu.get(f"/opportunities/{opp_id}/apply/")
s, url, html = stu.post(f"/opportunities/{opp_id}/apply/", {"statement": "Smoke apply", "year_of_study": "4",
                                                              "skills": "Python"})
check("student applies -> receipt on My applications", url.endswith("/my/applications/") and "Application sent" in html)
s, url, html = stu.post(f"/opportunities/{opp_id}/apply/", {"statement": "Again", "year_of_study": "4"})
check("second apply blocked", "already applied" in html)
s, url, html = stu.get("/coordinator/")
check("student cannot open coordinator queue (404)", s == 404)

s, url, html = rep.get("/notices/")
check("rep got APP_SUBMITTED notice", "A new application was received." in html)
s, url, html = rep.get(f"/org/opportunities/{opp_id}/applicants/")
app_id = re.search(r"/org/applications/(\d+)/recommend/", html).group(1)
s, url, html = rep.post(f"/org/applications/{app_id}/recommend/", {"suggestion": "SELECT", "rationale": "Smoke ok"})
check("rep recommends Select", "Recommendation sent" in html)
s, url, html = coord.get(f"/coordinator/applications/?opportunity={opp_id}")
check("coordinator sees recommendation", "Smoke ok" in html and "Select" in html)

# --- FR6/FR7: coordinator decision -> placement + goals
dec = f"/coordinator/applications/{app_id}/decide/"
coord.get(dec)
s, url, html = coord.post(dec, {"new_status": "UNDER_REVIEW", "public_reason": "Checking fit",
                                "public_next_step": "Wait a few days"})
check("coordinator moves to Under Review", "is now Under Review" in html)
s, url, html = coord.post(dec, {"new_status": "SELECTED", "public_reason": "Great match", "public_next_step":
                                "Open your placement", "internal_note": "SMOKE-PRIVATE", "goal_1": "Ship a report",
                                "goal_2": "Automate one check", "goal_3": ""})
check("coordinator selects -> placement + goals", "Placement and learning goals created." in html
      and "Decision recorded" in html)
s, url, html = coord.post(dec, {"new_status": "SELECTED", "public_reason": "x", "public_next_step": "y",
                                "goal_1": "a", "goal_2": "b"})
check("second selection blocked", "already decided" in html)
s, url, html = stu.get("/my/applications/")
check("student sees public reason, not internal note", "Great match" in html and "SMOKE-PRIVATE" not in html
      and "Smoke ok" not in html)
s, url, html = stu.get("/my/placement/")
check("student sees placement goals and mentor", "Ship a report" in html and "Ravi Rep" in html)
# --- FR8: weekly check-in -> mentor feedback
s, url, html = stu.get("/my/placement/checkin/")
goal = re.search(r'<option value="(\d+)">Ship a report', html).group(1)
s, url, html = stu.post("/my/placement/checkin/", {"goal": goal, "accomplishment": "SMOKE-CHECKIN drafted report",
                                                   "blocker": "", "next_step": "Review"})
check("student submits weekly check-in", "Check-in sent to your mentor." in html)
s, url, html = stu.get("/my/placement/checkin/")
check("second check-in same week blocked", "already submitted a check-in" in html)
meera = Browser(); meera.login("meera.rep")
s, url, html = meera.get("/mentor/checkins/")
check("same-org non-mentor sees no check-in", "SMOKE-CHECKIN" not in html)
s, url, html = rep.get("/mentor/checkins/")
check("assigned mentor sees check-in", "SMOKE-CHECKIN" in html)
cid = re.findall(r"/mentor/checkins/(\d+)/feedback/", html)
s, *_ = meera.post(f"/mentor/checkins/{cid[0]}/feedback/", {"comment": "not mine"})
check("non-mentor feedback POST is 404", s == 404)
s, url, html = rep.post(f"/mentor/checkins/{cid[0]}/feedback/", {"comment": "SMOKE-FEEDBACK nice"})
check("mentor sends feedback", "Feedback sent to" in html)
s, url, html = stu.get("/my/placement/")
check("student sees mentor feedback", "SMOKE-FEEDBACK nice" in html)
s, url, html = stu.get("/notices/")
check("student notices: status change + placement + feedback", "Your application status changed." in html
      and "A placement has been created." in html and "Your mentor replied to your check-in." in html)
# --- FR9 queue/overdue + completion
s, url, html = coord.get("/coordinator/")
m = re.search(r"<strong>(\d+)</strong> overdue check-ins", html)
check("queue shows overdue check-ins (seeded)", m and int(m.group(1)) >= 1 and "Overdue check-in" in html)
s, url, html = coord.get("/coordinator/placements/?overdue=1")
check("placements list filters overdue", "Vikram Student" in html and "status--overdue" in html)
s, url, html = coord.get("/coordinator/placements/")
pids = re.findall(r'href="/coordinator/placements/(\d+)/">Priya Student</a></td>.*?/coordinator/placements/\d+/complete/', html, re.S)
s, url, html = coord.get(f"/coordinator/placements/{pids[0]}/")
check("coordinator reads check-in + mentor feedback (AC8.3)", "SMOKE-CHECKIN drafted report" in html
      and "SMOKE-FEEDBACK nice" in html and 'name="comment"' not in html)
s, *_ = rep.get(f"/coordinator/placements/{pids[0]}/")
check("mentor cannot open coordinator placement detail", s == 404)
s, url, html = coord.get("/coordinator/")
n = int(re.search(r"<strong>(\d+)</strong> applications waiting for a decision", html).group(1))
link = re.search(r'<a href="([^"]+)"><strong>\d+</strong> applications waiting', html).group(1).replace("&amp;", "&")
s, url, html = coord.get(link)
check(f"queue decision count ({n}) equals linked list count", f"{n} application{'s' if n != 1 else ''} found." in html)
s, url, html = coord.post(f"/coordinator/placements/{pids[0]}/complete/", {})
check("coordinator completes placement", "marked completed" in html)
s, url, html = stu.get("/my/placement/")
check("student placement read-only after completion", "This placement is completed." in html)
s, url, html = stu.get("/my/placement/checkin/")
check("no check-in after completion", "do not have an active placement" in html)

other = Browser()
other.login("kiran.rep")
s, *_ = other.get(f"/org/opportunities/{opp_id}/applicants/")
check("other org rep gets 404 on applicants", s == 404)
s, url, html = coord.post("/logout/", {})
check("logout returns to login", url.endswith("/login/"))
s, url, html = coord.get("/coordinator/")
check("after logout queue requires login", "/login/?next=" in url)
print("ALL SMOKE CHECKS PASSED")
