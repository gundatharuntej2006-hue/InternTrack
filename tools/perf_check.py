"""DT-9 / NFR4: p95 page latency on the seed_bulk dataset (100 students / 20 opportunities / 300 applications).

Usage (dev server running, after `python manage.py seed_bulk`):
    python tools/perf_check.py http://127.0.0.1:8000 25 1    # 1 user, 25 rounds
    python tools/perf_check.py http://127.0.0.1:8000 10 5    # 5 concurrent users, 10 rounds each
Signs in as bulk accounts, discovers real record IDs from the pages, then requests a fixed
route mix ROUNDS times per virtual user. Prints per-route and overall p50/p95/max.
"""
import http.cookiejar
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE, ROUNDS, USERS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
PW, D = "demo-InternTrack-2026", "@bulk.interntrack.example"


class Browser:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, path, data=None):
        if data is not None:
            data = urllib.parse.urlencode(dict(data, csrfmiddlewaretoken=next(
                c.value for c in self.jar if c.name == "csrftoken"))).encode()
        r = urllib.request.Request(BASE + path, data, headers={"Referer": BASE + path})
        t = time.perf_counter()
        try:
            resp = self.op.open(r)
            body, code = resp.read().decode(), resp.status
        except urllib.error.HTTPError as e:
            body, code = e.read().decode(), e.code
        return code, (time.perf_counter() - t) * 1000, body

    def login(self, who):
        self.req("/login/")
        return self.req("/login/", {"username": who + D, "password": PW})


def ids(pattern, html):
    return sorted(set(re.findall(pattern, html)))


def session(u):
    rnd = random.Random(u)
    stu, coord, rep = Browser(), Browser(), Browser()
    timings = []
    code, ms, _ = stu.login(f"bulk.student{rnd.randint(11, 100):03d}")
    timings.append(("POST /login/ (+redirect)", code, ms))
    coord.login("bulk.coordinator")
    rep.login("bulk.rep11")
    opp_ids = ids(r'href="/opportunities/(\d+)/"', stu.req("/opportunities/")[2])
    app_ids = ids(r"/coordinator/applications/(\d+)/decide/", coord.req("/coordinator/applications/?status=OPEN")[2])
    pl_ids = ids(r'href="/coordinator/placements/(\d+)/"', coord.req("/coordinator/placements/")[2])
    org_opp_ids = ids(r"/org/opportunities/(\d+)/applicants/", rep.req("/org/opportunities/")[2])
    assert opp_ids and app_ids and pl_ids and org_opp_ids, "discovery failed: run seed_bulk first"
    for _ in range(ROUNDS):
        routes = [
            (stu, "/opportunities/"), (stu, "/opportunities/?mode=REMOTE&q=data"),
            (stu, f"/opportunities/{rnd.choice(opp_ids)}/"), (stu, "/my/applications/"), (stu, "/my/placement/"),
            (coord, "/coordinator/"), (coord, "/coordinator/applications/"),
            (coord, "/coordinator/applications/?status=OPEN&page=2"),
            (coord, f"/coordinator/applications/{rnd.choice(app_ids)}/decide/"),
            (coord, "/coordinator/opportunities/"), (coord, "/coordinator/placements/"),
            (coord, f"/coordinator/placements/{rnd.choice(pl_ids)}/"),
            (rep, "/org/opportunities/"), (rep, f"/org/opportunities/{rnd.choice(org_opp_ids)}/applicants/"),
            (rep, "/mentor/checkins/"), (rep, "/notices/"),
        ]
        for browser, path in routes:
            code, ms, _ = browser.req(path)
            route = re.sub(r"/\d+/", "/<id>/", path.split("?")[0]) + ("?" + path.split("?")[1] if "?" in path else "")
            timings.append((route, code, ms))
    return timings


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, max(0, int(round(p / 100 * len(values) + 0.5)) - 1))]


if __name__ == "__main__":
    session(999)  # warm-up (not counted)
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=USERS) as pool:
        results = [t for chunk in pool.map(session, range(USERS)) for t in chunk]
    wall = time.perf_counter() - start
    errors = [r for r in results if r[1] != 200]
    by_route = {}
    for route, _, ms in results:
        by_route.setdefault(route, []).append(ms)
    print(f"virtual users={USERS} rounds/user={ROUNDS} requests={len(results)} wall={wall:.1f}s "
          f"non-200={len(errors)}")
    print(f"{'route':<52}{'n':>5}{'p50 ms':>9}{'p95 ms':>9}{'max ms':>9}")
    for route, v in sorted(by_route.items(), key=lambda kv: -pct(kv[1], 95)):
        print(f"{route:<52}{len(v):>5}{statistics.median(v):>9.0f}{pct(v, 95):>9.0f}{max(v):>9.0f}")
    allv = [ms for _, _, ms in results]
    print(f"{'OVERALL':<52}{len(allv):>5}{statistics.median(allv):>9.0f}{pct(allv, 95):>9.0f}{max(allv):>9.0f}")
    print("NFR4 target p95 < 2000 ms:", "PASS" if pct(allv, 95) < 2000 and not errors else "FAIL")
