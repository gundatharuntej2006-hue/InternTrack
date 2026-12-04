# Main-journey screenshots (DT-16)

Captured by Tharun (Member 4) on 1 December 2026, 10:22–10:26 IST, from the running application.

## How they were made
- **Code:** branch `tharun` at 56ff15a. Its tree is identical to `main` 56ff15a.
- **Server:** `manage.py runserver` (DEBUG on) on 127.0.0.1:8777.
- **Database:** a separate database, `interntrack_screens`, in the developer PostgreSQL container. It was created with `migrate` and then `seed_demo`, so it starts with only the synthetic demo data. The developer database was not used.
- **Browser:** Microsoft Edge, driven by Playwright, at 1280 px wide. Each picture is a full-page capture.
- **What happened:** every step was a real form submission through the UI. The script checked each step's success message before taking the next picture.
- **Server errors:** `capture-server-log.txt` is the server's request log for the whole run. It has 0 HTTP 5xx responses and 0 tracebacks. The only 404s are the browser asking for `/favicon.ico`.
- **Privacy:** login pages were not captured, so no password appears. All people and organizations are synthetic: `seed_demo` accounts under `demo.interntrack.example`, with organizations labelled "(synthetic)".

## The journey
One student, Priya Student, applies to "Robotics Software Intern" at Lumen Robotics (synthetic). Kiran Rep is the organization representative and the assigned mentor. Asha Coordinator is the coordinator.

| # | File | Role | Page | What it shows |
|---|---|---|---|---|
| 1 | `01-student-opportunity-list.png` | Student | `/opportunities/` | The student's landing page: published, open opportunities with deadlines in IST |
| 2 | `02a-student-opportunity-detail.png` | Student | `/opportunities/3/` | Opportunity detail and the Apply button |
| 2 | `02b-student-application-form.png` | Student | `/opportunities/3/apply/` | The completed application form (statement and eligibility) |
| 2 | `02c-student-application-submitted.png` | Student | `/my/applications/` | The receipt: status Submitted, with history and next step |
| — | `03a-org-rep-recommendation-sent.png` | Org rep | `/org/opportunities/3/applicants/` | The organization recommends Select. A coordinator cannot select without a recommendation, so this step is included |
| 3 | `03b-coordinator-application-review-list.png` | Coordinator | `/coordinator/applications/?opportunity=3` | Applications for the opportunity, with the organization's recommendations |
| 3 | `03c-coordinator-moved-to-under-review.png` | Coordinator | `/coordinator/applications/5/decide/` | The application moved to Under Review; the decision page with mentor, statement, recommendation and history |
| 4 | `04a-coordinator-select-with-learning-goals.png` | Coordinator | same | The Selected decision with a public reason, a next step, an internal note and **3 learning goals** |
| 4 | `04b-coordinator-placement-created.png` | Coordinator | same | "Placement and learning goals created": the dates, the mentor and the 3 goals; the decision is final |
| 5 | `05a-student-placement-with-goals.png` | Student | `/my/placement/` | The new placement, its goals and its mentor, as the student sees them |
| 5 | `05b-student-weekly-checkin-form.png` | Student | `/my/placement/checkin/` | The completed weekly check-in form: goal, what was done, blocker and next step |
| 5 | `05c-student-checkin-submitted.png` | Student | `/my/placement/` | "Check-in sent to your mentor." |
| 6 | `06a-mentor-feedback-form.png` | Mentor | `/mentor/checkins/` | The mentor sees only their own interns' check-ins and writes feedback |
| 6 | `06b-mentor-feedback-sent.png` | Mentor | `/mentor/checkins/` | Feedback sent |
| 6 | `06c-student-sees-mentor-feedback.png` | Student | `/my/placement/` | The student sees the mentor's feedback next to the check-in |
| 7 | `07a-coordinator-needs-action-queue.png` | Coordinator | `/coordinator/` | The Needs action queue: counts and the oldest items first, including the seeded overdue check-in |
| 7 | `07b-coordinator-placements-progress.png` | Coordinator | `/coordinator/placements/` | Placement progress: Priya is On track; the seeded Vikram placement is Overdue |
| 7 | `07c-coordinator-placement-detail-c6.png` | Coordinator | `/coordinator/placements/2/` | **C6 placement detail**: status, mentor, dates, goals, and a read-only view of the check-in with the mentor's feedback (AC8.3) |

## What to know before using these in the report
- **The check-in comes before the placement start date.** The placement runs from 18 Dec 2026, but the check-in is for the week of 30 Nov 2026 (pictures 05–07). The app allows this. On 1 Dec 2026 Kunal recorded it as a **prototype interpretation** (**KD-06** in `../known-defects.md`; `docs/requirements/state-rules.md`, section "Prototype decisions — 1 December 2026", PR #7; KAN-18 comment 10131): check-ins are accepted while a placement is Active, even outside its dates. This is not department-validated policy or whole-team baseline approval, and such check-ins don't show attendance within the planned dates. The pictures show the app's real behaviour, not a staged state.
- **The CSV button in 07a is not built.** "Download summary counts (CSV, no names)" goes to the FR11 export, which answers 501 (**KD-09**). It was not clicked.
- **Seeded data:** Vikram's overdue placement and the other students' applications come from `seed_demo`, so the queue and placements list are not empty. Everything Priya does in the journey was entered live during the capture.
- **To reproduce:** create an empty database, run `migrate` and then `seed_demo` against it, start `runserver`, and repeat the steps above in a browser. The capture script was a local helper and is not part of the repository.
