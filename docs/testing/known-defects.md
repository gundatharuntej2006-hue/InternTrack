# Known defects and limitations (DT-11)

Triage of 30 November 2026 by Tharun (Member 4), for Ritika's report (KAN-10). Updated on 1 December 2026, after PRs #4 and #5 were merged into `main` (56ff15a), with the final dispositions of KD-13 and KD-14 (see "Final disposition of KD-13 and KD-14" below) and the new KD-15. Updated again later on 1 December 2026, for Kunal's KD-05, KD-06 and KD-07 prototype interpretations (PR #7) and his retrospective review of daf2a3a (KD-15). Updated on 6 December 2026: KD-10 is accepted as prototype behaviour and moved to the resolved table. Updated on 9 December 2026: KD-11 is resolved in PR #11 (`requirements-dev.txt`, plus the preview path fix), leaving 10 open and 10 resolved. Sources: test runs, the live journey, the DT-9 performance runs, the DT-10 drill and a post-merge review of PRs #1–#3. Severity: High = blocks the demo or breaks data integrity; Medium = visible in the demo or a deployment risk; Low = cosmetic or a process issue.

## Open

| ID | Area | Defect / limitation | Severity | Owner | Proposed action |
|---|---|---|---|---|---|
| KD-01 | NFR4 | Login takes 1.7–2.5 s (up to 4.3 s with 5 concurrent users) on the dev server, because PBKDF2 password hashing is deliberately slow. All other pages meet p95 < 2 s. | Low | Tharun | Accept for the demo. Do not weaken hashing. A multi-process WSGI server (DT-8) removes the queueing. |
| KD-02 | NFR4 | Latency tails depend on host load. One 5-user run had p95 of 11.8 s on `/coordinator/` while OneDrive sync used about one CPU core on battery. | Medium (demo) | Tharun | For the demo: mains power, pause OneDrive, close other apps. Re-run `tools/perf_check.py` before presenting. |
| KD-03 | Deployment | `CONN_MAX_AGE` (persistent DB connections) makes `runserver` slower and leaks connections. It was tried and reverted. | Info | Tharun (DT-8) | Enable only with a real WSGI server in a deployment config. |
| KD-04 | Security | The login rate limit uses Django's per-process memory cache, so several server processes each count separately. | Medium (deployment) | Tharun (DT-8) | Use a shared cache (database or Redis) if more than one process is deployed. |
| KD-05 | FR8 rule | "Completion needs a final check-in" is implemented as at least one check-in. `state-rules.md` v0.2 (20 Nov) left this for sponsor review; that earlier wording is superseded for the synthetic demo. | Low | Kunal (prototype decision made); department to validate | **Prototype interpretation, 1 Dec 2026** (Kunal; `docs/requirements/state-rules.md`, section "Prototype decisions — 1 December 2026", merged in PR #7; KAN-18 comment 10131): at least one goal-linked check-in before completion, with the latest note treated as final; no separate final flag or mentor acknowledgement. **Not department-validated policy or whole-team baseline approval.** Disclose as a limitation. |
| KD-06 | FR8 rule | Check-ins are not limited to the placement's start/end dates. The specification does not say. | Low | Kunal (prototype decision made); department to validate | **Prototype interpretation, 1 Dec 2026** (Kunal; `state-rules.md`, section "Prototype decisions — 1 December 2026", PR #7; KAN-18 comment 10131): check-ins are accepted while the placement is Active, even outside its start/end dates. The server works out the IST week, so users can't backdate, and Completed placements reject new notes. These records don't show attendance within the planned dates. Date limits wait for department policy. **Not department-validated policy or whole-team baseline approval.** |
| KD-07 | FR9 rule | If a student is selected after the placement start date, the earlier weeks immediately count as overdue. | Low | Kunal (prototype decision made); department to validate | **Prototype interpretation, 1 Dec 2026** (Kunal; `state-rules.md`, section "Prototype decisions — 1 December 2026", PR #7; KAN-18 comment 10131): keep counting from the Monday of the planned start, each missing week due 14 days after its Monday. A late selection can therefore be flagged overdue at once; this isn't evidence of student fault. Counting from the later of selection and start would need a change request and boundary tests. **Not department-validated policy or whole-team baseline approval.** |
| KD-09 | FR11 | The anonymous CSV export is not built; `/coordinator/export.csv` answers 501. FR11 is a "Could". | Low | Unassigned | Build only if time allows. |
| KD-12 | Seed | `seed_bulk` opportunities close 30–49 days after the first run. Applications missing after that cannot be re-created. | Low | Tharun | Re-create the database before re-seeding after that date. |
| KD-15 | Process (DT-7/DT-17) | Branch protection on `main` keeps an approval when new commits are pushed afterwards ("dismiss stale approvals" is off). Atul approved PR #4 at bc25072. Three later commits were then merged without a new approval: a87f942, 423bb9a and daf2a3a. daf2a3a changes notice logic. Kunal reviewed all three after the merge (see the action column). The required CI check passed on all three commits. Found while closing KD-13. | Medium (process) | Repository admin (setting). Kunal's review is done | **Team recommendation, 1 Dec:** turn on "Dismiss stale approvals" for `main`. This has not been done yet and needs separate authorization; protection is unchanged. **Retrospective review done, 1 Dec:** Kunal reviewed daf2a3a, a87f942 and 423bb9a ([review 6135039353 on PR #4](https://github.com/gundatharuntej2006-hue/InternTrack/pull/4#pullrequestreview-6135039353), requested in [this PR #4 comment](https://github.com/gundatharuntej2006-hue/InternTrack/pull/4#issuecomment-7301458010)) and found no blocking issues. It is a comment review, not an approval, and it doesn't make the original merge approved on its final commit. **Still open:** the setting itself; stale approvals are still not dismissed. |

## Fixed or resolved (merged to `main`)

| ID | Defect | Fix |
|---|---|---|
| KF-01 | Coordinator could not read check-ins or mentor feedback (AC8.3). | New C6 placement detail page `/coordinator/placements/<id>/`, linked from the placements list and the overdue queue items. |
| KF-02 | The queue's "applications waiting for a decision" count included Submitted and Shortlisted, but its link filtered Under Review only (AC9.2). | New "Waiting for a decision" filter (`?status=OPEN`) and a result count on the list. A regression test checks that every counter equals its destination. |
| KF-03 | Date inputs did not prefill when editing a draft (Atul's form widgets had no ISO formats). | ISO widget formats in `apps/core/forms.py`. |
| KF-04 | The decision page still showed the form after a final decision. | The form is hidden and the placement and goals are shown instead. |
| KF-05 (was KD-08) | Overdue queue items were dated by placement creation time, not by when the check-in became overdue. | Dated from the oldest missing week + 14 days (IST midnight). Test checks the exact time. |
| KF-06 | Notices did not match the agreed contract (UA-3 section 7), found while reviewing PR #5: wrong codes (`APP_STATUS_CHANGED`, `PLACEMENT_ASSIGNED`), the student was not told when a placement was created, students were not told about publication (AC10.1), and two notices outside the contract (check-in submitted, completion). | Codes, recipients and texts now follow UA-3 section 7 exactly; the two extra notices were removed. Tests check each recipient set. |
| KD-13 | `main` had no branch protection. PR #1 was merged by its author without review, and PR #3 had only a Copilot review. | **Resolved 30 Nov 2026, with one gap left (KD-15).** `main` now requires a pull request, 1 approval and the CI check. This also applies to admins, and force-pushes and deletion are blocked. Both PRs merged since then had an approval. Details below. |
| KD-14 | The "under 15 minutes from clone to running" setup target had not been timed on a clean setup. | **Resolved 30 Nov 2026: target met.** A fresh clone of `main` at 56ff15a reached a migrated database in **2 min 8 s**. Measured on Tharun's laptop, not a teammate's; see below. |
| KD-10 | DT-3 "invited login": there is no invitation email or self-registration. Accounts are created by an admin or the seed commands. | **Accepted 6 Dec 2026 as prototype behaviour (team decision, recorded by Tharun).** There is no sign-up page, so only people whose account an admin (Django admin) or the seed commands created can sign in. The team accepts this as meeting "invited login" for the prototype. Invitation emails would be new scope and are not planned. No code change. Disclose it in the report as a prototype limitation. |
| KD-11 | Tooling: `tools/a11y_check.py` needs `beautifulsoup4`, which was not in `requirements.txt`, so it failed on a clean setup. | **Resolved (Atul, PR #11).** Added `requirements-dev.txt` (includes `requirements.txt` plus `beautifulsoup4==4.15.0`); the script's docstring gives the install command. The app's runtime requirements are unchanged. |

**Why there is no KD-08 row.** KD-08 was found during the 30 Nov triage and fixed in the same commit (bc25072), before this file was first committed. It moved to this table as KF-05 and lost its old ID. The 30 Nov test result in `verification-2026-11-30.md` and the comment in `apps/placements/test_flow.py` still call it KD-08; both mean KF-05.

## Final disposition of KD-13 and KD-14

### KD-13 (branch protection and review): Resolved, with the gap recorded as KD-15
Evidence:
- **Current setting.** The GitHub API (`repos/.../branches/main/protection`) was read on 1 Dec 2026. It reports:
  - Required approving reviews: 1.
  - Required status check: `Django tests (Python 3.11, PostgreSQL 17)`.
  - `enforce_admins`: true.
  - Force-pushes and deletions: not allowed.
  - `dismiss_stale_reviews`: false.
  - Branch must be up to date before merging (`strict`): false.
- **PRs merged under protection.**
  - PR #4 (merged as 810a54d): approved by Atul (atuldhull).
  - PR #5 (author Atul, merged as 56ff15a): approved by Tharun after checking it against the code.
  - CI passed on `main` for both merge commits; see `evidence/fresh-clone-main-56ff15a-log.txt`.
- **What cannot be changed.** PR #1 (merged by its author with no review) and PR #3 (Copilot comment only) stay as they are in the history. The post-merge review of PRs #1–#3 listed under "Sources" above covered them instead.
- **Remaining gap (KD-15).** Approvals are not dismissed when new commits arrive, and that already happened on PR #4. The team recommends turning on "Dismiss stale approvals"; that change needs separate authorization and has not been made. Kunal reviewed daf2a3a after the merge on 1 Dec ([review 6135039353](https://github.com/gundatharuntej2006-hue/InternTrack/pull/4#pullrequestreview-6135039353)) and found no blocking issues.

### KD-14 (clone-to-running time): Resolved; target met
Evidence: `evidence/fresh-clone-main-56ff15a-log.txt` (the console output of the timed run), with the smoke result and server log beside it.

| Run | Clone → migrated database | Tests | Other checks |
|---|---|---|---|
| `main` at 56ff15a, 30 Nov 23:39 IST | **128.2 s (2 min 8 s)** | 183, OK | `makemigrations --check`: no changes. `check`: no issues. `/health/` ok. Live smoke 36/36, 0 server errors |
| Branch `tharun`, before the merge, 30 Nov 22:41 IST | 229.3 s (3 min 49 s) | 182, OK | Not run in that pass |

Limits of this evidence:
- **Same laptop.** Both runs were on Tharun's laptop, not on a teammate's laptop as first proposed.
- **What was fresh:** the clone, the `.env`, the virtual environment, the database volume and the package downloads (no pip cache).
- **What was already installed:** Python 3.11, Docker Desktop and the `postgres:17-alpine` image. Installing these the first time is not included.
- **Where the timer stopped:** after `migrate`. Starting `runserver` was not timed, but the same clone then served `/health/` → `{"status": "ok", "database": "ok"}`.

With about 13 minutes of margin, the target is met. **Team to confirm:** whether a timing on a teammate's laptop is still wanted. If it is, it is optional confirmation, not a blocker.
