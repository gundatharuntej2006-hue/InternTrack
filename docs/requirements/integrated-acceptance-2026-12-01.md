# Member 1 integrated acceptance — 1 December 2026

Reviewed main `56ff15af16cf7b778f7dc7d067a4014e92c06910` after PRs 4/5.
All records are synthetic; no interviews or participant sessions were conducted.
The local kiunal branch was fast-forwarded to main before verification.

## Independent execution

Windows, Python 3.14, Django 5.2.19, PostgreSQL 17.12; isolated database
interntrack_kunal_verify and loopback HTTP server with DEBUG off. Local Python
differs from the team's 3.11 CI environment.

- System check clean; migration consistency check reports no changes.
- Full PostgreSQL suite: **183 tests pass**, 31.316 seconds.
- Migrations and seed_demo completed in the isolated local database.
- `tools/live_smoke.py`: **36/36 live HTTP checks pass**.
- Main CI: [successful run 46481148904](https://github.com/gundatharuntej2006-hue/InternTrack/actions/runs/46481148904).

Local raw logs: workspace review/2026-12-01/postgres-test-results.txt,
live-http-results.txt and http-server.log. Credentials are excluded from evidence.
This verifies 183 tests on the reviewed version; the owner's older 182-test
verification document remains historical evidence for its earlier branch run.

## Milestone acceptance

| Milestone | Evidence evaluated | Disposition |
| --- | --- | --- |
| M2 publication | Real models/services, partial draft, return/resubmit, approval, student listing, exact deadline and permissions tests; live submit/approve/list | Pass for synthetic prototype |
| M3 decisions | Live apply/recommend/Under Review/select/goals; duplicate/concurrent apply/select, recommendation gate and transaction rollback tests | Pass for synthetic prototype |
| M4 progress | Live weekly check-in, assigned feedback, coordinator reading and completion, Completed read-only history; concurrency and overdue tests | Pass under explicit KD-05/06/07 prototype interpretations |
| M5 evaluation/release | Independent checks above; inspected owner performance, restore and accessibility records | Qualified: FR11 absent; participant study and full screen-reader validation pending |

## Wording and data isolation

Model display labels agree with requirements and UA2: opportunity
Draft/Pending Review/Published/Returned/Closed; application
Submitted/Under Review/Shortlisted/Selected/Declined; placement Active/Completed.
Recommendation is advisory, separate from coordinator-confirmed public status.

The student history queryset defers internal_note. Its template renders public
reason, actor role, timestamp and next step. Integrated privacy/journey tests
exclude private-note and recommendation-rationale sentinels from student output
and notices. The live journey independently checks public reason visibility,
private-note exclusion, mentor feedback and retained Completed placement records.

Found one wording gap: timeline timestamps were converted by
DisplayTimeZoneMiddleware but did not identify the timezone. This branch adds a
shared visible IST (UTC+05:30) note. That presentation fix awaits teammate review.
The full suite was rerun after the note change: 183 pass in 29.023 seconds,
with clean system/migration checks. Log: review/2026-12-01/after-wording/.

## DFD recheck

Ritika revision a79198b includes the incoming D4 active-placement flow at Level 1,
actor/object scope at process 3.4, output restrictions, selection/decline guards and
server-derived week wording. DFD-01/02 and wording findings are closed at source
level. No rendered-diagram legibility verification is claimed. FR11 remains a
proposed design flow; its endpoint returns 501 in the built application.

## Limits

KD-05/06/07 decisions are in state-rules.md and apply only to the prototype.
Whole-team baseline approval and department policy validation remain pending.
FR11 is unimplemented Could scope. Admin-created accounts are demonstrated,
not invitation email delivery. Owner load/restore evidence was inspected rather
than independently repeated. Accessibility-tree inspection is not a manual NVDA
pass. KAN-13 guide review, KAN-18/19 agreement and KAN-27 five-user evaluation
still need real people. Actual submission outcome/receipt remains unconfirmed.
