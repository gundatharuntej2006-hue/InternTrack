> **SUPERSEDED HISTORICAL WORKING RECORD.** This file preserves dated drafts and review notes. Use docs/report/build_report.py and docs/report/output/InternTrack_CCA_Review.pdf for the current reproducible review report. Historical placeholders and test counts below are not current readiness statements.

# Online Internship and Training Management System

Software Engineering CCA team report

Working draft consolidated 26 November 2026. Submission target 27 November 2026. Team review and instructor details remain pending.

| Member | Responsibility |
|---|---|
| Kunal | Requirements and analysis |
| Atul Dhull | UI/UX and system design |
| Tharun | Development and testing |
| Ritika Girish Kulkarni | Project management and documentation |

## 1 Introduction

InternTrack proposes a single-department workflow for internship opportunity approval, student applications, coordinator decisions, placement goals and weekly progress. The problem hypothesis is that disconnected announcements, forms, email and spreadsheets can obscure decision status and supervision. This has not been validated with the department. Analysis uses three explicitly synthetic role walkthroughs with zero real interview participants.

The proposed scope covers one cohort, invited accounts, student/coordinator/organization roles and text check-ins. The objectives are to make vetted opportunities available, prevent duplicate or late applications, maintain a dated decision trail, and support supervised progress. Department assumptions remain explicitly unvalidated.

## 2 Requirements

The current draft baseline is SRS v0.2 in KAN-19. It covers authentication and authorization, opportunity drafting and publication, browsing and applications, organization recommendations, coordinator-confirmed status, placements and goals, weekly notes and mentor response, and a basic pending queue. Rich notices and aggregate export remain lower-priority scope subject to team decisions. Whole-team sign-off is pending.

Detailed source requirements are maintained in KAN-19 and the repository requirements documents. They are specifications, and do not establish integrated acceptance results.

## 3 Selected Process Model

[TEAM INPUT REQUIRED: selected process model, its diagram, phases and rationale. No agreed model was established in the reviewed evidence.]

## 4 Project Plan

Ritika maintains the WBS, schedule, dependencies, risk register and action log. The recorded submission target is 27 November. The earlier 24 November compilation/integration and 25 November review/rehearsal targets have elapsed; their completion is unverified. Final file/access checks are planned for 26 November. Technical owners must confirm feasibility. The detailed planning record remains in KAN-8, with actions in KAN-9.

| Work package | Responsible member | Handover dependency |
|---|---|---|
| Scope and requirements | Kunal | Reviewed requirements and assumptions |
| Process selection | Team decision, Ritika documents | Agreed rationale and phase diagram |
| WBS, schedule and risk tracking | Ritika | Owner estimates and delivery updates |
| Design models and contracts | Atul | Requirements/state baseline |
| Build, integration and testing | Tharun with feature contributors | Schema, permissions and feature handovers |
| Report compilation | Ritika | Reviewed technical evidence |
| Review, rehearsal and submission | Ritika coordinates, all members participate | Final files, verified links and instructor instructions |

The main risks are late handovers, requirements/design inconsistencies, incomplete integrated validation, missing contribution evidence and inaccessible submission links. Ritika tracks these in Jira, requests revised dates for slipped handovers, and records known limitations in the report.

## 5 Software Design

Atul’s design workstreams cover navigation/wireframes (KAN-44), schema and permissions (KAN-45), and architecture/contracts (KAN-46). Kunal reported reviewing these and recording six findings. Final design approval is pending.

[INSERT REVIEWED FIGURES: DFD Levels 0, 1 and 2; data dictionary; sequence diagram with normal and alternative flows; architecture and deployment diagrams. Add titles, figure numbers, technology rationale and scalability explanation.]

## 6 Tools and Collaboration

Jira tracks tasks, owners, milestones, status and handovers. Repository: https://github.com/gundatharuntej2006-hue/InternTrack . Board: https://gundatharuntej2006.atlassian.net/jira/software/projects/KAN/boards/2 .

Ritika prepared the planning tracker, WBS, risk register, action log, report structure and submission review procedure. Kunal’s contribution includes requirements, synthetic walkthroughs, workflow services and tests in PR #1. Tharun reported DT-1 repository/setup delivery. Atul’s design review material is referenced above. Final commit and contribution evidence for each member must be checked before submission.

## 7 Ethical and Professional Considerations

Use synthetic demonstration data and minimize personal information. Validate role and record access with technical owners. Review accessibility and clear status wording, attribute external material, and disclose assumptions and validation limits. These are proposed mitigations requiring team validation. The following mitigations require team validation.

| Risk | Potential impact | Proposed mitigation and evidence |
|---|---|---|
| Personal information exposure | Disclosure of student or organization records | Use synthetic demo data, minimize fields and inspect screenshots before publication. |
| Excessive permissions | Unauthorized record access or decisions | Technical owners verify role and ownership checks and retain negative-test evidence. |
| Accessibility barriers | Users cannot navigate or understand forms | Retain preview checks and complete runtime keyboard, screen-reader and zoom reviews. |
| Uncredited reuse | Misrepresentation or licence conflict | Cite external sources and verify licences for reused assets and code. |
| Unsupported findings | Readers mistake synthetic analysis for field research | State zero real participants and preserve Unknown department assumptions. |
| Unclear accountability | Decisions and defects lack owners | Maintain dated Jira actions, reviewer decisions and contribution evidence. |

## 8 Conclusion and References

The team has produced planning records and reviewable requirements/design contributions. Integrated application readiness and final acceptance remain open. The final conclusion must be updated from verified demonstration evidence.

### Source register

| Source | Use in this report |
|---|---|
| CCA Team Project Guidelines for UG Students, supplied course document | Required structure, models, submission evidence and participation |
| [KAN-8](https://gundatharuntej2006.atlassian.net/browse/KAN-8) | Planning baseline, WBS and risks |
| [KAN-9](https://gundatharuntej2006.atlassian.net/browse/KAN-9) | Dated teammate handovers and verification updates |
| [KAN-19](https://gundatharuntej2006.atlassian.net/browse/KAN-19) | SRS v0.2 and pending baseline decisions |
| [PR #1](https://github.com/gundatharuntej2006-hue/InternTrack/pull/1) | Requirements and workflow contribution |
| [PR #3](https://github.com/gundatharuntej2006-hue/InternTrack/pull/3) | Design and template delivery |
| [Accessibility source at inspected commit](https://github.com/gundatharuntej2006-hue/InternTrack/blob/cec841975d6e12b2c2cf84e9cca088f65843fe8a/docs/design/UA6_accessibility.html) | Author-reported preview results and pending runtime checks |

Add asset, library and diagram references when final technical material is inserted.


## Design and verification evidence

Atul’s PR #3 delivered 20 templates, shared CSS, forms and design contracts. Its source documents are under docs/design on the atul branch. At the last check PR #3 remained open. The updated 27 November accessibility report v2 targets WCAG 2.2 AA. Atul reports 20/20 template previews passing page, target-size, reflow and zoom checks and 11/11 contrast pairs passing. Running-app retesting and NVDA remain pending.

Kunal’s 24 November update reports PR #1 merged into main and 30 local tests with passing push/PR CI for follow-up commit 02050cfd6441305098f77d63ed283a3c0d00d3d0. PR #2 was open at that check. Integrated acceptance remains unverified in the reviewed evidence.

## Final editorial gate

Before export, insert the agreed process-model justification and final design figures, confirm technical evidence and citations, update the conclusion, and remove all unresolved editorial placeholders. Keep assumptions and known limitations visible. Submission cutoff, channel, required file naming and presentation time require instructor confirmation.


## Accessibility and design clarification received 28 November 2026

Atul’s updated UA6 report v2 is dated 27 November and targets WCAG 2.2 AA, correcting the v1 label. It reports 20/20 template pages passing automated checks, target-size checks, 320px reflow and 200% zoom checks, plus 11/11 contrast pairs. Three undersized controls were fixed. Running-app checks, NVDA apply/check-in flows and dynamic message announcements remain pending. These are author-reported preview results, inspected as documentary evidence.

Source: https://github.com/gundatharuntej2006-hue/InternTrack/blob/atul/docs/design/UA6_accessibility.html

Atul reports all six design findings and the completed-placement view fixed on atul/PR #3. Kunal’s re-check remains pending. Architecture/deployment are in UA3 sections 1–2; Atul reports four sequence diagrams in section 8. His schema document supplies 12-table data dictionary source material.

Atul states DFD 0/1/2 belong to Member 2 under the role plan. This ownership is unverified: KAN-7 has no description and the user's established scope is project management/documentation. Obtain the role-plan reference before allocating diagram authoring. KAN-20 is the reported Level 0 draft source.

## Current evidence reconciliation 30 November 2026

Kunal completed source-level DFD review on KAN-10 comment 10109. His D4 boundary, actor/object-scope and derived-week corrections are incorporated in the separate DFD draft for final recheck. PR #2 and PR #3 are merged.

Atul’s KAN-49 comment 10122 reports report v3 runtime testing on Tharun PR #4 build a87f942 with seeded PostgreSQL data: 23/23 live-page checks, 25/25 target-size/reflow/zoom checks, keyboard and form-error checks, and the live journey passed. The specified runtime accessibility checks can be recorded complete as teammate-provided evidence. NVDA remains pending. This supersedes earlier statements that all running-app accessibility checks are pending.

Tharun’s KAN-10 comment 10117 reports FR1–FR10 on tharun/PR #4, 182 passing automated tests and 36/36 live HTTP checks. He reports measured p95 of 201–1238 ms against 2000 ms, plus backup/restore with matching counts across 21 tables. Sources: docs/testing/verification-2026-11-30.md and docs/testing/known-defects.md in PR #4. These are handover claims pending final evidence review. He reports 13 open and five fixed defects, none High, with KD-05/06/07 rule decisions awaiting Kunal. FR11 CSV export remains unimplemented. The 12-table design dictionary is the reviewed design baseline; reconcile it with the reported 21-table implementation inventory before final export.

Historical 27 November submission target has elapsed. Actual submission outcome, receipt or revised instructor instructions remain unconfirmed.


## Final build handover received 1 December 2026

Tharun identifies verified main commit 56ff15a, with PR #4 merged at 810a54d and PR #5 merged at 56ff15a. His final handover reports a fresh-clone run with 183/183 tests, 36/36 live checks, zero server errors, 2 minutes 8 seconds to migrated database, clean system/migration/health checks and successful restore.

Evidence inspected at 56ff15a: docs/testing/verification-2026-11-30.md still records 182 tests and the earlier branch run. Preserve the dated distinction and request the final 183-test/fresh-clone log before describing those results as repository-verified. The known-defects file still lists KD-13 branch protection and KD-14 clean setup timing as open, while Tharun reports both addressed. Their final disposition requires the updated evidence record.

The 12 reviewed application-domain tables map to D1–D5. The restore count of 21 includes framework-managed tables. The earlier apparent table-count discrepancy is resolved by scope.

Measured overall p95 meets 2 seconds in the five documented runs, with slower login and host-load-dependent per-page tails disclosed in KD-01/KD-02. All 21 restored table counts matched. These qualifications remain in the report.

Tharun reports KAN-45/46 implementation feasibility confirmed and Done; screenshots of the main journey are still to follow. FR11 export, NVDA and outstanding policy decisions must retain their current limitations until separate evidence closes them.


## PR 6 documentation handover review 1 December 2026

Reviewed PR #6 at a32ad635b9ce90b32efe20cbceadb0461bd328b4. Its changed paths are confined to docs/testing. The updated verification record and copied run output now substantiate the reported 183-test post-merge run, 36/36 smoke checks and 128.2-second clone-to-migrated-database timing at main 56ff15a. Python, Docker and the PostgreSQL image were already installed; timing excludes starting the server. These are inspected recorded results, without independent test execution.

KD-13 and KD-14 have explicit resolved dispositions. KD-15 remains open for stale-approval handling and retrospective notice-code review. Policy decisions KD-05/06/07, FR11 export and NVDA remain separately tracked.

The inventory contains 18 journey screenshots with provenance and a capture server log. The README explicitly discloses pre-start-date check-in behaviour (KD-06) and the unimplemented CSV control (KD-09). Images were inventoried; visual verification remains pending. The screenshot sequence ends at coordinator placement detail; completion evidence comes from the smoke test.

Source: https://github.com/gundatharuntej2006-hue/InternTrack/pull/6 . Evidence is on the PR head while PR #6 remains open. Final report image selection, visual inspection and merge status must be checked before export.


## Independent handover reconciliation 1 December 2026

GitHub run jobs 46580920801 and 46580976237 were checked directly: both Django tests (Python 3.11, PostgreSQL 17) jobs completed successfully, including system, missing-migration and test steps.

Kunal’s KAN-10 comment 10138 closes DFD-01/02 and guard/server-derived-week wording findings at source level. Diagram export legibility remains to be checked. He independently reports 183 passing PostgreSQL tests and 36/36 HTTP checks on main 56ff15a, with clean system/migration checks. Current integrated acceptance and traceability are supplied in PR #7, including a visible IST timezone correction. PR #7 review/merge remains a dependency until checked.

KD-05/06/07 are accepted prototype interpretations with explicit limitations, not department-validated policy. KAN-22/23/25 are reported Done. Retained limitations: zero interview/usability participants, NVDA pending, FR11 absent, submission outcome unconfirmed.

PR #6 screenshot inventory is available, but image rendering through the file connector failed during this review. Visual inspection is still outstanding; successful CI and source inspection do not close that check.


## PR 6 visual review completed 1 December 2026
All 18 supplied journey PNGs were opened and visually inspected. Text, forms, state transitions, three placement goals, check-in and mentor feedback are legible, with no blocking clipping or overlap observed. The synthetic-data labels are visible. The pre-start check-in and CSV limitations remain disclosed in the evidence README. Screenshots end at active placement detail; completion is supported separately by the smoke record. Very tall decision-form captures should be cropped or placed across report pages to retain text legibility. Screenshot review is complete for the inspected evidence; final PDF layout review remains pending.


## Closure reconciliation 2 December 2026
Verified PR #6 merged at db333c0b32fb080a6f3ccb38c3bfc11a3b6bed0e and PR #7 at c57d4b840516de4dbcae1a029832f4fe1a00a0f6. Final testing evidence and screenshots from PR #6 are now on main. The completed 18-image visual review stands.

Kunal’s PR #4 retrospective COMMENT review covers daf2a3a, a87f942 and 423bb9a with no blocking findings. It closes that review action, while KD-15’s stale-approval setting remains open. Preserve NVDA, FR11, zero real participants, prototype-policy and deployment/performance limitations.

PR #8 is open and documents those dispositions. Its wording was inspected; source policy references require reconciliation because the inspected merged state-rules.md still contains pending sponsor/one-feedback wording. Treat prototype decisions as qualified Jira handovers until the canonical document is reconciled.

Submission cutoff, channel and receipt have not been supplied or confirmed. The historical 27 November target is elapsed; submission status remains unconfirmed.


## PR 12 review correction record
Tharun accepted Incremental development with iterative reviews and the synthetic-prototype scope, with FR11 deferred and limitations retained. The PDF section 2 now reflects an endorsed description without claiming historical formal adoption. Tharun’s role includes most backend implementation and its tests, integration and verification. His approximately 82% Python estimate is explicitly contributor-reported.

Referenced build e6284dd60cf658ef86e0ea88254edb7795341422 was compared with 56ff15a: apps/ code is unchanged; templates/base.html gains the IST note. CI run 47542942585 passed. Recorded 183-test/36-check evidence retains its original run attribution.

PR #9 review provenance: Tharun approved 47bc435 (review 6204158142); Ritika approved 1e97f3a after recheck (review 6204402307), with CI run 47541097888 passing.

PR #11 post-submission merge timing was stated by Atul in a team message forwarded by Ritika on 5 December. The report assistant repeated it as the team plan. A separately minuted GitHub/Jira decision has not been verified. Request explicit team confirmation on PR #11; no report statement should imply a baseline approval or an actual submission from that message.
