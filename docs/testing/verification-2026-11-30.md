# Verification evidence, 30 November 2026 (Member 4: DT-6, DT-9, DT-10, DT-16)

Run by Tharun on branch `tharun`, merged into `main` by PR #4 (810a54d). The post-merge check of `main` is in the last section. All data is synthetic. Raw outputs are summarized here; the commands below reproduce them.

## Environment ("demo hardware")
- Laptop: Intel Core i5-1334U (10 cores / 12 threads), 15.7 GB RAM, Windows 11 Home, running on battery.
- Python 3.11.9, Django 5.2.19 (`runserver`, DEBUG on), PostgreSQL 17.12 in Docker Desktop.
- Background load during the runs: the OneDrive sync client used about one full CPU core. With nothing else running, total CPU was 79% busy.

## Automated tests
`python manage.py makemigrations --check --dry-run`, `python manage.py check` and `python manage.py test`:
**182 tests, OK** (final run 129.0 s, after the KD-08 fix, now KF-05 in `known-defects.md`; an earlier run was 231.9 s). No missing migrations; system check clean.

## DT-6 dataset (NFR4 named dataset)
`python manage.py seed_bulk` creates exactly **100 students, 20 published opportunities and 300 applications**. It also creates 10 placements and puts the rest into a Submitted / Under Review / Shortlisted / Declined mix. All of it is built through the real services under `@bulk.interntrack.example`.
- A second run creates nothing; `apps/accounts/test_seed_bulk.py` tests this.
- The measured database also held the `seed_demo` data and earlier live-run records: 119 users, 307 applications, 28 opportunities.

## DT-9 / NFR4: p95 under 2 seconds
`python tools/perf_check.py <url> <rounds> <users>`.
- Signs in as a bulk student, a coordinator and an organization rep.
- Requests 16 pages per round across all three roles: lists, filters, page 2, detail, decide, placement detail, mentor check-ins and notices.
- Login is timed separately. A warm-up session is not counted.

| Run | Users × rounds | Requests | Non-200 | p50 | **p95** | Max | Result |
|---|---|---|---|---|---|---|---|
| A | 1 × 25 | 401 | 0 | 135 ms | **283 ms** | 1921 ms (login) | PASS |
| B | 5 × 10 | 805 | 0 | 383 ms | **857 ms** | 4260 ms (login) | PASS |
| E (repeat A) | 1 × 25 | 401 | 0 | 114 ms | **201 ms** | 1710 ms (login) | PASS |
| F (repeat B) | 5 × 10 | 805 | 0 | 312 ms | **1238 ms** | 14356 ms | PASS overall, see note |
| G (repeat B) | 5 × 10 | 805 | 0 | 259 ms | **598 ms** | 2534 ms | PASS |

- **Overall p95 meets the target in every run.**
- **Per-page p95:** every page is under 2 s in runs A, E and G.
- **Login is slower:** 1.7–2.5 s, and up to 4.3 s with 5 concurrent users. This is deliberate password hashing (PBKDF2) running on the single-process dev server.
- **Run F** had multi-second tails on `/coordinator/`, `decide` and the student filter while OneDrive was busy. That defect is recorded as KD-02.
- **Query counts** on the bulk data are 4–8 per page, so there are no N+1 query problems.
- **Tried and reverted:** persistent DB connections (`CONN_MAX_AGE=60`) made `runserver` *worse*: p95 rose to 2659 ms and connections leaked, because the dev server uses one thread per request. See KD-03.

## DT-10 / NFR5: backup and restore drill
| Step | Command | Result |
|---|---|---|
| Source counts | per-table `count(*)` over all 21 public tables | Recorded: 119 users, 307 applications, 697 status events, 13 placements, 3 check-ins, 1209 notices, and so on |
| Backup | `pg_dump -Fc` at 2026-11-30 22:18:25 IST → `C:\InternTrack-backups\interntrack_drill_20261130_221825.dump` | 2.7 s, 123,605 bytes, SHA-256 `538b7ef9…9aa0`, 21 table-data entries |
| Restore | Host file copied into the container (checksum matches) → `createdb interntrack_restore_drill` → `pg_restore --exit-on-error` | 3.3 s, no errors |
| Compare | Same per-table counts on the restored DB | **Identical for all 21 tables** |
| Use | App pointed at the restored DB (`POSTGRES_DB=interntrack_restore_drill`) | 0 unapplied migrations. Demo coordinator login → 302 to `/`, queue page 200. Queue counts {1, 222, 1} and 3 check-ins, the same as the source |

Recovery time (backup + restore) was about 6 s at this data size. The drill database was kept for inspection; it can be dropped with `dropdb interntrack_restore_drill`.

## DT-16: end-to-end journey
- **Automated:** `apps/core/test_journey.py` runs the whole journey through the real pages:
  - Opportunity → Application → Recommendation → Decision → Placement + goals → Check-in → Feedback → Completion.
  - It checks the notices each role receives, and that private text never reaches students or notices.
- **Live:** `python tools/live_smoke.py <url>` passed **36 of 36 checks** against the dev server with demo and bulk data, with 0 server errors. It also checks:
  - The coordinator check-in view (AC8.3).
  - The queue decision count matching its linked list (222 = 222).
  - Role and organization denials.

## Post-merge verification of `main` (56ff15a)
After PR #4 and PR #5 were merged, a fresh clone of `main` followed the README Quick start, run in an isolated Docker project. It ran on 30 Nov 2026, 23:39–23:45 IST.

**Evidence files** (in `docs/testing/evidence/`):
- `fresh-clone-main-56ff15a-log.txt`: the script, and its console output copied exactly. Also includes the health and smoke results, the CI run IDs, and the earlier 3 min 49 s run on branch `tharun` for comparison.
- `fresh-clone-main-56ff15a-live-smoke.txt`: the `tools/live_smoke.py` output, as written by that run.
- `fresh-clone-main-56ff15a-server-log.txt`: the server request log during the smoke run.

| Step | Result |
|---|---|
| git clone, `.env`, `docker compose up -d --wait` | 2.4 s, 0.2 s, 8.6 s |
| `python -m venv`, `pip install -r requirements.txt` (no pip cache) | 40.4 s, 66.1 s |
| `manage.py migrate` | 9.2 s, all migrations applied. **Clone to migrated database: 128.2 s = 2 min 8 s** |
| `makemigrations --check --dry-run` | "No changes detected" |
| `manage.py check` | "System check identified no issues (0 silenced)." |
| `manage.py seed_demo` | Completed (17.2 s) |
| `manage.py test` | **183 tests, OK** (111.0 s). The extra test, compared with the 182 above, proves the IST conversion on the placement detail page |
| `/health/` | `{"status": "ok", "database": "ok"}` |
| `tools/live_smoke.py` | **36/36 checks pass**, 0 HTTP 5xx responses or tracebacks in the server log |

- **CI:** GitHub Actions passed on `main` for both merge commits: run 46481019839 for 810a54d, and run 46481148904 for 56ff15a.
- **Setup conditions:** Python, Docker Desktop and the `postgres:17-alpine` image were already installed on this laptop, so their download time is not included. KD-14 in `known-defects.md` explains this.

### Repeat test run, 1 December 2026
`python manage.py test --noinput` on branch `tharun`, whose tree is identical to `main` 56ff15a: **Found 183 test(s); System check identified no issues; Ran 183 tests in 164.695s; OK.** The run took longer than on 30 Nov (run times vary on this laptop), but the result is the same.

### Main-journey screenshots, 1 December 2026
There are 18 screenshots of the running application in `docs/testing/screenshots/`. `screenshots/README.md` lists each file, the role, the page and how they were captured. The capture used a separate database seeded with `seed_demo`, and its server log shows 0 server errors.

The journey covers these steps:
1. The student's opportunity list.
2. The application.
3. The coordinator's review and selection.
4. A placement created with 3 learning goals.
5. The weekly check-in.
6. Mentor feedback.
7. The coordinator's queue, the placements list and the C6 placement detail.
