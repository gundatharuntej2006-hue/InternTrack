# InternTrack DFD and data dictionary draft

Prepared 29 November 2026 from main/docs/design/UA2_schema_permissions.html and UA3_architecture_contracts.html. Ownership reference supplied on KAN-9 comment 10074: proposal section 8 page 5 and WBS 2.2 page 6. Draft for team consistency review. The 27 November target has elapsed; actual submission outcome remains unconfirmed.

## Figure 1 Level 0 context

```mermaid
flowchart LR
 S[Student] -->|Credentials, application, weekly note and mark read| P((0 InternTrack))
 P -->|Open opportunities, status, placement, feedback and notices| S
 C[Coordinator] -->|Credentials, review decisions, completion decision and mark read| P
 P -->|Pending work, review records, notices and aggregate CSV export| C
 O[Organization representative and mentor] -->|Credentials, proposal, recommendation, feedback and mark read| P
 P -->|Proposal state, applicants, assigned check-ins and notices| O
```

## Figure 2 Level 1

```mermaid
flowchart TB
 S[Student]
 C[Coordinator]
 O[Organization representative and mentor]
 A((1 Authenticate and authorize))
 B((2 Manage opportunities))
 D((3 Process applications and decisions))
 E((4 Manage placements and progress))
 U[(D1 Users and organizations)]
 V[(D2 Opportunities and review history)]
 W[(D3 Applications, events and recommendations)]
 X[(D4 Placements, goals, check-ins and feedback)]
 N[(D5 Notifications)]
 S -->|Credentials| A
 C -->|Credentials| A
 O -->|Credentials| A
 U -->|Identity and role| A
 A -->|Authorized actor| B
 A -->|Authorized actor| D
 A -->|Authorized actor| E
 O -->|Proposal| B
 C -->|Review decision| B
 V -->|Proposal and visibility rules| B
 B -->|Opportunity and review event| V
 B -->|Open opportunities| S
 B -->|Proposal state| O
 B -->|Pending proposals| C
 S -->|Application| D
 O -->|Recommendation| D
 C -->|Decision, reasons and 2–3 goals| D
 V -->|Opportunity and deadline| D
 W -->|Applications and history| D
 D -->|Application, recommendation and event| W
 D -->|Status trail| S
 D -->|Applicants| O
 D -->|Pending decisions| C
 X -->|Existing active placements| D
 D -->|Selected placement and goals| X
 S -->|Weekly note| E
 O -->|Mentor feedback| E
 C -->|Completion decision| E
 X -->|Placement and progress records| E
 E -->|Check-in, feedback and completion| X
 E -->|Placement and feedback| S
 E -->|Assigned check-ins| O
 E -->|Pending progress work| C
 B -->|OPP_SUBMITTED, OPP_PUBLISHED, OPP_RETURNED| N
 D -->|APP_SUBMITTED, RECOMMENDATION_ADDED, STATUS_CHANGED, PLACEMENT_CREATED| N
 E -->|FEEDBACK_ADDED| N
 H((5 Show notices))
 A -->|Authorized actor| H
 N -->|Own recipient notices| H
 S -->|Mark read| H
 C -->|Mark read| H
 O -->|Mark read| H
 H -->|Read timestamp| N
 H -->|Notices| S
 H -->|Notices| C
 H -->|Notices| O
 Q((6 Export aggregate counts))
 A -->|Authorized coordinator| Q
 V -->|Opportunity list| Q
 W -->|Permitted aggregate data| Q
 X -->|Permitted aggregate data| Q
 Q -->|Aggregate CSV export| C
```

## Figure 3 Level 2 decomposition of process 3

```mermaid
flowchart TB
 S[Student] -->|Application| A((3.1 Validate application))
 ID[Authorized actor] --> A
 V[(D2 Opportunities)] -->|Visibility and deadline| A
 W[(D3 Applications, events and recommendations)] -->|Existing application| A
 A -->|Submitted application and event| W
 O[Organization representative] -->|Recommendation| B((3.2 Record advice))
 ID --> B
 W -->|Applicant and ownership| B
 B -->|Advisory recommendation| W
 C[Coordinator] -->|Decision, reasons and 2–3 goals| D((3.3 Validate and commit decision))
 ID --> D
 W -->|Current status and recommendation| D
 V -->|Assigned mentor| D
 X[(D4 Placements and goals)] -->|Active-placement check| D
 D -->|Status and matching event| W
 D -->|Selected placement with 2–3 goals| X
 A -->|APP_SUBMITTED| N[(D5 Notifications)]
 B -->|RECOMMENDATION_ADDED| N
 D -->|STATUS_CHANGED and PLACEMENT_CREATED| N
 ID -->|Authenticated actor and object scope| R((3.4 Present permitted records))
 W -->|Permitted public history| R
 R -->|Status trail| S
 R -->|Applicants| O
 R -->|Pending decisions| C
```

Validation failures return a relevant explanation without creating records. Coordinator decisions, audit history and selection/placement writes must commit atomically. Organization recommendations remain advisory.

## Data dictionary

All tables use a primary-key id. Dates/times follow UA-2, with timezone-aware storage and IST presentation. Full field definitions and enums remain in UA-2.

| Store | Tables | Data and principal rules |
|---|---|---|
| D1 | User, Organization | Identity, role, organization and account status. ORG_REP also acts as assigned mentor and belongs to one organization. |
| D2 | Opportunity, OpportunityEvent | Proposal, deadline, mentor and review state; append-only review history. Student visibility requires Published and an unexpired deadline. |
| D3 | Application, StatusEvent, Recommendation | Unique student/opportunity pair; public status history with protected internal notes; organization advice remains separate from the final coordinator decision. |
| D4 | Placement, LearningGoal, CheckIn, Feedback | One placement per selected application, at most one active placement per student, 2–3 goals, one note per placement/week and one mentor reply per note. |
| D5 | Notification | Recipient, event type, object reference and read timestamp; permission-safe text. |

## Review checks
- Level 0 actors match Level 1 actors and principal input/output groups.
- Level 2 keeps process 3’s application, recommendation and decision inputs and status/applicant/pending outputs.
- Level 2 retains D2/D3/D4/D5 boundaries from process 3.
- Technical owners must verify field mapping, authorization paths and boundary details against the implementation.
- Proposed notification flows require implementation evidence; diagram coverage does not establish feature completion.

## References
- KAN-9 comment 10074 and KAN-20 context handoff.
- main/docs/design/UA2_schema_permissions.html.
- main/docs/design/UA3_architecture_contracts.html section 8.

## Flow dictionary and review revision

Revised from Atul’s review. Atul accepted the twelve-table mapping and process 3 decomposition. Kunal’s review remains pending.

| Flow | Contents and rules |
|---|---|
| Application | Statement, year of study and optional skills; identity from session and opportunity from route. |
| Decision | New status, public reason, next step, optional internal note and 2–3 goals on selection. Mentor inherited from opportunity. |
| Proposal | Title, description, eligibility, mode/location, dates, IST deadline and mentor; draft and submit validation differ. |
| Recommendation | Suggested outcome and rationale; representative from session. |
| Weekly note | Goal, accomplishment, optional blocker and next step for own placement; week is derived by the server from the current project-timezone week. |
| Feedback | Assigned mentor’s comment on a check-in. |
| Notices | Own recipient message, timestamp, link and read state. |
| CSV export | Coordinator-authorized non-identifying counts; final columns and grouping require implementation confirmation. |

Process 2 emits OPP_SUBMITTED, OPP_PUBLISHED and OPP_RETURNED; publication recipients include owning representatives and eligible students. Process 3 emits APP_SUBMITTED, RECOMMENDATION_ADDED, STATUS_CHANGED and PLACEMENT_CREATED. Process 4 emits FEEDBACK_ADDED. Process 5 reads D5 for all three actor groups. These are design contracts pending runtime evidence.

### Atul final follow-up
Atul accepted the event allocation, notice retrieval, CSV export and flow dictionary in c22e8ad. This revision adds actor mark-read requests, the process 5 read timestamp write to D5, and D2 opportunity input to process 6. Context inputs also include mark-read requests to preserve balancing. Kunal reviewed this revision on KAN-10 comment 10109; final recheck of the corrections below remains open.

## Kunal review corrections applied 30 November
Added incoming D4 active-placement data at Level 1 and authenticated actor/object scope at Level 2 process 3.4. Output filtering must enforce student-own, coordinator-all and own-organization applicant access, excluding internal notes from student and representative responses. Selection requires a recorded recommendation, valid mentor, 2–3 goals and no existing active placement. Coordinator decline from Under Review/Shortlisted can proceed without recommendation. Completion requires a final check-in; the policy definition remains unvalidated. Weekly note week is server-derived. CSV export is a proposed FR11 design flow: Tharun reports it is unimplemented.


## Independent handover reconciliation 1 December 2026

GitHub run jobs 46580920801 and 46580976237 were checked directly: both Django tests (Python 3.11, PostgreSQL 17) jobs completed successfully, including system, missing-migration and test steps.

Kunal’s KAN-10 comment 10138 closes DFD-01/02 and guard/server-derived-week wording findings at source level. Diagram export legibility remains to be checked. He independently reports 183 passing PostgreSQL tests and 36/36 HTTP checks on main 56ff15a, with clean system/migration checks. Current integrated acceptance and traceability are supplied in PR #7, including a visible IST timezone correction. PR #7 review/merge remains a dependency until checked.

KD-05/06/07 are accepted prototype interpretations with explicit limitations, not department-validated policy. KAN-22/23/25 are reported Done. Retained limitations: zero interview/usability participants, NVDA pending, FR11 absent, submission outcome unconfirmed.

PR #6 screenshot inventory is available, but image rendering through the file connector failed during this review. Visual inspection is still outstanding; successful CI and source inspection do not close that check.
