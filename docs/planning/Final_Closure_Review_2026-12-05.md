# Final closure review 5 December 2026

## Completed evidence checks
- Tharun approved PR #9 at 47bc435. Ritika separately re-reviewed and approved latest head 1e97f3a (review 6204402307); CI run 47541097888 passed. PR #9 merged at e6284dd60cf658ef86e0ea88254edb7795341422. These approve the documentation wording; sponsor and final whole-team baseline records remain separate.
- PR #10 figures reviewed and approved; figures used in report pages 9–12.
- Report PDF at fd34ed8 downloaded and verified byte for byte, all 17 pages rendered. Atul confirmed pages 9–12 and the corrected dash.
- PR #11 corrections reviewed and approved at 098997a. Post-submission timing was stated by Atul in the message forwarded by Ritika; a separate formal timing decision remains to be confirmed.
- PR #12 received Kunal’s and Atul’s approvals. It is being marked ready for review after the requested minor wording cleanup. Rehearsal, sponsor/baseline and submission-record gates remain separate.

## Proposed process model for team decision
Status: Atul and Tharun have explicitly accepted Incremental development with iterative reviews and the synthetic-prototype scope. Kunal endorsed the description subject to a recorded decision; remaining personal/team baseline entries remain open.

Use an Incremental process model with iterative review within each increment. The proposed increments are foundation/authentication, opportunity/application workflows, placement/check-in/feedback, and verification/report consolidation. Each increment passes through requirements clarification, design, implementation, testing and review. Jira feedback and recorded revisions support repeated review, while transaction/permission checks remain release gates. This describes a proposed organization of the documented work; it does not establish a historical team decision.

```mermaid
flowchart LR
 P[Scope and baseline review] --> I1[Foundation and access]
 I1 --> I2[Opportunity and applications]
 I2 --> I3[Placement and progress]
 I3 --> I4[Integration and documentation]
 I4 --> R[Team review and submission checks]
 I1 --> F[Feedback and corrections]
 I2 --> F
 I3 --> F
 F --> I2
 F --> I3
 R --> D[Record final decisions and receipt]
```

Suggested justification: the team can demonstrate a coherent workflow in increments, discover design/state mismatches through review, and retain working tested components while completing later features. The compressed schedule requires scope prioritization and explicit verification. This is a proposal for endorsement, not a claim that a formal Agile/Scrum process was used.

## Personal scope/schedule decision
Prepared for Ritika’s explicit decision. Review scope: single-department synthetic prototype, FR1–FR10 implementation handover, FR11 absent, NVDA and real-user evaluation pending, prototype policies qualified. Historical 27 Nov target elapsed; actual submission/revised instruction is unconfirmed.
Decision: Pending Ritika.
Conditions and owner/date: Pending.
Record an explicit acceptance or requested change on KAN-19.

## Jira closure criteria
| Issue | Evidence ready | Remaining gate |
|---|---|---|
| KAN-8 | WBS, milestones, owners, dependencies, risk log | Final schedule/scope decision and actual delivery dates |
| KAN-9 | Dated handovers, reviews and open-action tracking | Disposition of remaining actions and final handover |
| KAN-10 | Rendered review PDF, diagrams, screenshots, source | Process-model selection, final team approval and report integration |
| KAN-11 | Review checklist and PDF validation evidence | Actual rehearsal, cutoff/channel/file instructions and receipt |

## Rehearsal checklist
Open the agreed build and PDF. Each member explains their contribution. Demonstrate one complete business scenario and state transition, DFD decomposition, Jira milestones, repository history and limitations. Record actual attendees/time, issues and follow-up owners. No rehearsal has been recorded as completed.

## Submission record
Cutoff: Unconfirmed.
Channel and naming: Unconfirmed.
Presentation slot: Unconfirmed.
Uploaded file/build revision: Unconfirmed.
Receipt/reference: Unconfirmed.
Final submission status: Unconfirmed.

## Limitations to retain
Manual NVDA pending; zero real interview/usability participants; FR11 absent; department validation and whole-team baseline decision remain distinct; KD-15 stale-approval setting remains open. Latest defect/build status must be checked at final export.


## PR 12 review correction record
Tharun accepted Incremental development with iterative reviews and the synthetic-prototype scope, with FR11 deferred and limitations retained. The PDF section 2 now reflects an endorsed description without claiming historical formal adoption. Tharun’s role includes most backend implementation and its tests, integration and verification. His approximately 82% Python estimate is explicitly contributor-reported.

Referenced build e6284dd60cf658ef86e0ea88254edb7795341422 was compared with 56ff15a: apps/ code is unchanged; templates/base.html gains the IST note. CI run 47542942585 passed. Recorded 183-test/36-check evidence retains its original run attribution.

PR #9 review provenance: Tharun approved 47bc435 (review 6204158142); Ritika approved 1e97f3a after recheck (review 6204402307), with CI run 47541097888 passing.

PR #11 post-submission merge timing was stated by Atul in a team message forwarded by Ritika on 5 December. A separately minuted GitHub/Jira decision has not been verified. Request explicit team confirmation on PR #11; no report statement should imply a baseline approval or an actual submission from that message.
