# Known defects and limitations (DT-11)

Triage of 30 November 2026 by Tharun (Member 4), for Ritika's report (KAN-10). Sources: test runs, the live journey, the DT-9 performance runs, the DT-10 drill and a post-merge review of PRs #1–#3. Severity: High = blocks the demo or breaks data integrity; Medium = visible in the demo or a deployment risk; Low = cosmetic or a process issue.

## Open

| ID | Area | Defect / limitation | Severity | Owner | Proposed action |
|---|---|---|---|---|---|
| KD-01 | NFR4 | Login takes 1.7–2.5 s (up to 4.3 s with 5 concurrent users) on the dev server, because PBKDF2 password hashing is deliberately slow. All other pages meet p95 < 2 s. | Low | Tharun | Accept for the demo. Do not weaken hashing. A multi-process WSGI server (DT-8) removes the queueing. |
| KD-02 | NFR4 | Latency tails depend on host load. One 5-user run had p95 of 11.8 s on `/coordinator/` while OneDrive sync used about one CPU core on battery. | Medium (demo) | Tharun | For the demo: mains power, pause OneDrive, close other apps. Re-run `tools/perf_check.py` before presenting. |
| KD-03 | Deployment | `CONN_MAX_AGE` (persistent DB connections) makes `runserver` slower and leaks connections. It was tried and reverted. | Info | Tharun (DT-8) | Enable only with a real WSGI server in a deployment config. |
| KD-04 | Security | The login rate limit uses Django's per-process memory cache, so several server processes each count separately. | Medium (deployment) | Tharun (DT-8) | Use a shared cache (database or Redis) if more than one process is deployed. |
| KD-05 | FR8 rule | "Completion needs a final check-in" is implemented as at least one check-in. `state-rules.md` says this needs sponsor review. | Low | Kunal to confirm | Confirm or give the exact rule. |
| KD-06 | FR8 rule | Check-ins are not limited to the placement's start/end dates. The specification does not say. | Low | Kunal to confirm | Confirm whether to restrict. |
| KD-07 | FR9 rule | If a student is selected after the placement start date, the earlier weeks immediately count as overdue. | Low | Kunal to confirm | Option: count weeks from the selection date. |
| KD-09 | FR11 | The anonymous CSV export is not built; `/coordinator/export.csv` answers 501. FR11 is a "Could". | Low | Unassigned | Build only if time allows. |
| KD-10 | DT-3 | There is no invitation email or self-registration. Accounts are created by an admin or the seed commands. | Low | Team decision | Confirm this meets "invited login", or schedule it. |
| KD-11 | Tooling | `tools/a11y_check.py` needs `beautifulsoup4`, which is not in `requirements.txt`, so it fails on a clean setup. | Low | Atul | Add a `requirements-dev.txt` or document the install. |
| KD-12 | Seed | `seed_bulk` opportunities close 30–49 days after the first run. Applications missing after that cannot be re-created. | Low | Tharun | Re-create the database before re-seeding after that date. |
| KD-13 | Process (DT-7/DT-17) | `main` has no branch protection. PR #1 was merged by its author without review, and PR #3 has only a Copilot review. | Medium | Tharun + team | Require a PR, 1 approval and green CI on `main`; review every new PR. |
| KD-14 | DT-1 | The "under 15 minutes from clone to running" setup target has not been timed on a clean machine. | Low | Tharun | Time it once on a teammate's laptop. |

## Fixed during this triage (on branch `tharun`)

| ID | Defect | Fix |
|---|---|---|
| KF-01 | Coordinator could not read check-ins or mentor feedback (AC8.3). | New C6 placement detail page `/coordinator/placements/<id>/`, linked from the placements list and the overdue queue items. |
| KF-02 | The queue's "applications waiting for a decision" count included Submitted and Shortlisted, but its link filtered Under Review only (AC9.2). | New "Waiting for a decision" filter (`?status=OPEN`) and a result count on the list. A regression test checks that every counter equals its destination. |
| KF-03 | Date inputs did not prefill when editing a draft (Atul's form widgets had no ISO formats). | ISO widget formats in `apps/core/forms.py`. |
| KF-04 | The decision page still showed the form after a final decision. | The form is hidden and the placement and goals are shown instead. |
| KF-05 | Overdue queue items were dated by placement creation time, not by when the check-in became overdue. | Dated from the oldest missing week + 14 days (IST midnight). Test checks the exact time. |
| KF-06 | Notices did not match the agreed contract (UA-3 section 7), found while reviewing PR #5: wrong codes (`APP_STATUS_CHANGED`, `PLACEMENT_ASSIGNED`), the student was not told when a placement was created, students were not told about publication (AC10.1), and two notices outside the contract (check-in submitted, completion). | Codes, recipients and texts now follow UA-3 section 7 exactly; the two extra notices were removed. Tests check each recipient set. |
