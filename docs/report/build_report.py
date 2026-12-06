from pathlib import Path
import base64, math
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
import pypdfium2 as pdfium

root = Path(__file__).resolve().parents[2]
assets = root / 'docs/report/assets'
for source in assets.glob('*.b64'):
    source.with_suffix('').write_bytes(base64.b64decode(source.read_text()))
out = root / 'docs/report/output'
out.mkdir(exist_ok=True)
styles = getSampleStyleSheet()
styles['BodyText'].fontSize = 10
styles['BodyText'].leading = 14
styles['BodyText'].spaceAfter = 8
styles['Title'].textColor = colors.HexColor('#162d46')
story = []
def para(text, style='BodyText'):
    story.append(Paragraph(text, styles[style]))
def heading(text):
    para(text, 'Heading1')
def table(rows, widths=None):
    data = [[Paragraph(str(v), styles['BodyText']) for v in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef5')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#bcc8d5')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7)]))
    story.append(t)
    story.append(Spacer(1,10))
def page():
    story.append(PageBreak())
def diagram(nodes, edges, caption):
    d = Drawing(480,410)
    reverse_pairs = {(a,b) for a,b,_ in edges}
    for number,(start,end,label) in enumerate(edges,1):
        x,y = nodes[start][0],nodes[start][1]
        xx,yy = nodes[end][0],nodes[end][1]
        dx,dy = xx-x,yy-y
        length = math.hypot(dx,dy)
        ux,uy = dx/length,dy/length
        offset = 6 if (end,start) in reverse_pairs else 0
        sx,sy = x+ux*38-uy*offset,y+uy*18+ux*offset
        ex,ey = xx-ux*38-uy*offset,yy-uy*18+ux*offset
        d.add(Line(sx,sy,ex,ey,strokeColor=colors.HexColor('#697889'),strokeWidth=.6))
        d.add(Polygon([ex,ey,ex-ux*6-uy*3,ey-uy*6+ux*3,ex-ux*6+uy*3,ey-uy*6-ux*3],fillColor=colors.HexColor('#697889'),strokeWidth=0))
        mx,my=(sx+ex)/2,(sy+ey)/2
        d.add(Rect(mx-7,my-2,14,12,fillColor=colors.white,strokeWidth=0))
        d.add(String(mx,my, str(number),fontSize=8,textAnchor='middle'))
    for key,(x,y,title) in nodes.items():
        d.add(Rect(x-43,y-18,86,36,rx=5,fillColor=colors.HexColor('#e8eef5'),strokeColor=colors.HexColor('#34526c'),strokeWidth=.7))
        lines=title.split('|')
        for i,line in enumerate(lines):
            d.add(String(x,y+5-i*10,line,fontSize=7,textAnchor='middle'))
    d.scale(0.9,0.9)
    d.width=432
    d.height=369
    story.append(d)
    para(caption)
    flow_rows = [['Flow','Meaning','Flow','Meaning']]
    numbered = list(enumerate(edges,1))
    for j in range(0,len(numbered),2):
        row = []
        for number,(_,_,label) in numbered[j:j+2]:
            row.extend([str(number),label])
        if len(row)==2:
            row.extend(['',''])
        flow_rows.append(row)
    table(flow_rows,[40,200,40,200])

para('Online Internship and Training Management System','Title')
para('Software Engineering CCA team report','Heading2')
para('Review draft assembled 4 December 2026. The historical submission target was 27 November 2026. Actual submission outcome and revised instructor instructions remain unconfirmed.')
table([['Member','Responsibility'],['Kunal','Requirements and analysis'],['Atul Dhull','UI/UX and system design'],['Tharun','Development and testing'],['Ritika Girish Kulkarni','Planning, coordination, DFDs, data dictionary and report compilation']],[150,330])
para('Document status','Heading2')
para('Prepared from reviewed Jira handovers and repository evidence. Team baseline decisions, the selected process-model source, final personal sign-off and submission receipt require confirmation. This version is intended for final team review.')
page()
heading('1 Introduction and requirements')
para('InternTrack supports one department’s internship journey from opportunity approval to applications, human decisions, placement goals and weekly supervised progress. The local problem is a hypothesis about fragmented announcements, forms and spreadsheets. Three synthetic role walkthroughs were used; there were zero real interview or usability participants.')
para('Stakeholders are students, coordinators and organization representatives who also act as assigned mentors. The scope is one department and cohort with invited or seeded accounts and text check-ins. AI ranking, payments, SSO and multi-campus policies are outside the agreed prototype scope.')
table([['Requirement group','Purpose'],['FR1–FR3','Authenticated role/record access and vetted opportunity drafting/publication'],['FR4–FR7','Timely unique applications, advisory recommendations, confirmed public history, placement and 2–3 goals'],['FR8–FR10','Weekly notes, mentor feedback, pending queues and notices'],['FR11','Aggregate CSV export remains unimplemented, a Could priority']],[105,375])
para('Nonfunctional targets include secure record access, synthetic demo data, accessibility, measured page performance, transaction integrity and reproducible setup. The reviewed SRS/state baseline and actual test mapping are maintained in KAN-19 and docs/requirements. Whole-team baseline sign-off is a distinct approval record.')
heading('2 Selected process model')
para('Incremental development with iterative reviews is the endorsed description of the documented work pattern. Tharun explicitly accepted this model and the synthetic-prototype scope in his PR #12 handover; Kunal accepted it as a proposed/endorsed description subject to a recorded decision. This statement does not establish historical formal adoption or whole-team baseline approval.')
para('The increments cover foundation/access, opportunities/applications, placements/progress, and verification/documentation. Within each increment, clarify requirements, design, implement, test and review feedback. This supports demonstration of a working journey while corrections are incorporated and permission/transaction checks remain release gates.')
model=Drawing(480,65)
for i,label in enumerate(['Foundation','Applications','Placements','Verification']):
    x=5+i*120
    model.add(Rect(x,25,105,30,rx=4,fillColor=colors.HexColor('#e8eef5'),strokeColor=colors.HexColor('#34526c')))
    model.add(String(x+52,37,label,fontSize=8,textAnchor='middle'))
    if i<3:
        model.add(Line(x+105,40,x+118,40))
        model.add(Polygon([x+118,40,x+113,43,x+113,37],fillColor=colors.black))
model.add(String(240,8,'Each increment includes tests, review and corrections.',fontSize=8,textAnchor='middle'))
story.append(model)
page()
heading('3 Project plan')
table([['Work package','Owner','Dependency'],['Requirements and assumptions','Kunal','Review and baseline decisions'],['Design models and contracts','Atul','Requirements/state rules'],['WBS, DFDs and coordination','Ritika','Reviewed requirements/design'],['Backend implementation, tests and integration','Tharun and contributors','Schema, forms, services and views'],['Report and final checks','Ritika coordinates','Technical evidence and team review']],[170,130,180])
para('KAN-8 holds the milestone tracker and risk register; KAN-9 holds handovers and open actions. The earlier 24–27 November targets are historical and must not be presented as evidence of on-time submission. Revised requirements were handed over on 20 November, repository setup on 23 November, and final build evidence was supplied after integration. PR #6 merged testing evidence and PR #7 merged acceptance/traceability updates.')
table([['Risk','Response'],['Late or incomplete handovers','Record revised delivery and use available partial evidence'],['Design/requirements mismatch','Track findings, owner decisions and DFD balancing review'],['Misleading test or policy claims','Retain test scope and prototype-policy limitations'],['Inaccessible evidence or missing receipt','Verify final links and record the actual submission outcome']],[180,300])
heading('4 Software design')
para('The design uses browser-rendered Django pages, service/permission checks and PostgreSQL. UA-3 documents architecture, deployment and four sequence scenarios. Kunal accepted the corrected DFDs at source level on 1 December. The following diagrams present the same logical actors and stores; read the detailed event/guard dictionary with them.')
page()
heading('4.1 Context DFD')
diagram({'s':(65,320,'Student'),'p':(240,200,'0 InternTrack'),'c':(415,320,'Coordinator'),'o':(240,50,'Org rep / mentor')},[('s','p','Apply, notes, mark read'),('p','s','Status, feedback, notices'),('c','p','Decisions, mark read'),('p','c','Queue, notices, CSV*'),('o','p','Proposal, advice, feedback'),('p','o','Applicants, notes, notices')],'Figure 1. Context inputs include authenticated user requests. CSV* is a proposed FR11 flow and remains unimplemented. Credentials and authorization apply to all actors; coordinator completion and notice mark-read actions are included in the detailed source DFD.')
page()
heading('4.2 Level 1 DFD')
diagram({'a':(75,365,'1 Authenticate|and authorize'),'b':(240,365,'2 Opportunities'),'d':(405,365,'3 Applications|and decisions'),'u':(75,265,'D1 Identity'),'v':(240,265,'D2 Opportunities'),'w':(405,265,'D3 Applications'),'e':(75,155,'4 Placement|and progress'),'x':(240,155,'D4 Progress'),'n':(405,155,'D5 Notices'),'h':(75,45,'5 Show / read|notices'),'q':(405,45,'6 Aggregate|CSV export*')},[('u','a','Identity/role'),('a','b','Authorized actor'),('b','v','Proposal + event'),('v','d','Opportunity/deadline'),('d','w','Application + event'),('x','d','Active placement'),('d','x','Placement + goals'),('e','x','Note/feedback/state'),('b','n','Opportunity events'),('d','n','Application events'),('e','n','Feedback event'),('n','h','Own notices'),('h','n','Read timestamp'),('v','q','Opportunity list'),('w','q','Application counts'),('x','q','Placement counts')],'Figure 2. Internal process/store view. Actor requests and responses follow Figure 1 and the detailed source DFD. Each action receives authenticated actor and object scope. Process 5 accepts mark-read requests. Process 6 is coordinator-only and proposed.')
para('Notification events are OPP_SUBMITTED, OPP_PUBLISHED and OPP_RETURNED from process 2; APP_SUBMITTED, RECOMMENDATION_ADDED, STATUS_CHANGED and PLACEMENT_CREATED from process 3; FEEDBACK_ADDED from process 4.')
page()
heading('4.3 Level 2 application processing')
diagram({'a':(75,350,'3.1 Validate|application'),'b':(240,350,'3.2 Record|recommendation'),'d':(405,350,'3.3 Commit|decision'),'v':(75,220,'D2 Opportunities'),'w':(240,220,'D3 Applications'),'x':(405,220,'D4 Placements'),'r':(240,85,'3.4 Present|permitted records'),'n':(405,85,'D5 Notices'),'id':(75,85,'Actor and|object scope')},[('v','a','Visibility/deadline'),('a','w','Application + event'),('b','w','Advisory advice'),('w','d','State + advice'),('x','d','Active-placement guard'),('d','x','Placement + goals'),('d','w','Status + event'),('w','r','Permitted history'),('id','r','Actor/object scope'),('a','n','APP_SUBMITTED'),('b','n','RECOMMENDATION_ADDED'),('d','n','Status + placement events')],'Figure 3. Process 3 decomposition. Student application, organization advice and coordinator decision requests map to 3.1, 3.2 and 3.3. These processes also enforce authenticated actor scope. Process 3.4 returns student-own, coordinator-all and own-organization views, excluding private notes from student and representative output.')
para('Selection requires recorded advice, valid mentor, 2–3 goals and the one-active-placement guard; decision/event/placement writes are atomic. Decline from Under Review or Shortlisted does not require advice. Completion uses the prototype’s latest goal-linked check-in interpretation. This is not department-validated policy.')
page()
heading('4.4 Data and flow dictionary')
table([['Store','Domain tables'],['D1','User, Organization'],['D2','Opportunity, OpportunityEvent'],['D3','Application, StatusEvent, Recommendation'],['D4','Placement, LearningGoal, CheckIn, Feedback'],['D5','Notification']],[65,415])
para('The 12 domain tables are distinct from the 21 total restored database tables, which include Django/framework tables. UA-2 supplies field types, enums and constraints. Important rules include unique student/opportunity applications, one active placement per student, 2–3 goals, one note per placement/week and one assigned-mentor reply per note.')
table([['Flow','Contents'],['Application','Statement, year of study, optional skills; actor from session'],['Decision','Status, public reason/next step, optional private note, 2–3 selection goals'],['Weekly note','Own goal, accomplishment, blocker, next step; IST week is server-derived'],['Notices','Own recipient message, object link, timestamp and read state'],['CSV*','Proposed non-identifying coordinator counts']],[100,380])
heading('5 Tools and contribution evidence')
para('Jira records scope, assignments, handovers and review decisions. GitHub contains requirements, design, implementation, verification and version history. Ritika’s contributions include WBS, schedule/risk/action logs, DFD/data dictionary, report preparation and PR #6 evidence review. Kunal supplied requirements, workflow-service contributions and integrated acceptance evidence; Atul supplied design, templates and accessibility evidence. Tharun implemented most of the backend and its tests as well as integration and verification. His estimate of approximately 82% of Python under apps/ is a contributor-reported size estimate, not an independently measured contribution score.')
para('Final referenced build: e6284dd. Repository comparison with verified build 56ff15a shows unchanged apps/ code and one added visible IST note in templates/base.html, plus documentation/assets. The 183-test and 36-check results remain attributed to their recorded runs at 56ff15a; e6284dd is a separately identified successor build, not a claim of a new local run. The PR #11 redesign is excluded from that build.')
page()
heading('6 Verification and limitations')
table([['Evidence','Recorded outcome'],['Main 56ff15a post-merge run','183 tests passed, clean system/migration checks'],['Live HTTP journey','36/36 checks, zero server errors'],['Clone to migrated database','128.2 seconds on Tharun’s laptop; prerequisites already installed'],['Backup/restore','Identical counts across all 21 tables'],['Performance','Overall p95 under 2 seconds in recorded runs; login and host-load tails disclosed'],['Runtime accessibility','Atul reports 23/23 page checks and 25/25 size/reflow/zoom checks; NVDA pending']],[160,320])
para('Evidence comes from reviewed repository records and independent teammate runs. No new test execution is claimed for this report build. FR11 CSV export is absent. Department assumptions and KD-05/06/07 remain prototype interpretations. Zero real participants and pending NVDA prevent claims of field evaluation or complete accessibility conformance. KD-15’s stale-approval setting remains open after Kunal’s retrospective review found no blocking issues.')
heading('7 Ethical and professional responsibilities')
para('Use synthetic demo data, minimize personal fields, enforce role and object permissions, and cite external material. Review accessibility on the running app and disclose untested criteria. Retain assumptions, defect ownership and versioned review evidence. A pre-start check-in shown in the screenshots illustrates the prototype’s accepted date interpretation; it does not establish attendance during planned placement dates.')
heading('8 Conclusion and references')
para('The project has reviewable planning/design records and a working integrated prototype supported by recorded automated and live checks. The remaining work is final team approval, final document review, presentation/rehearsal evidence and confirmation of submission. The receipt and actual submission status remain pending.')
for label,url in [('Repository','https://github.com/gundatharuntej2006-hue/InternTrack'),('Project board','https://gundatharuntej2006.atlassian.net/jira/software/projects/KAN/boards/2'),('Requirements baseline','https://gundatharuntej2006.atlassian.net/browse/KAN-19'),('Testing handover','https://github.com/gundatharuntej2006-hue/InternTrack/pull/6'),('Acceptance update','https://github.com/gundatharuntej2006-hue/InternTrack/pull/7')]:
    para(f'{label}: <link href="{url}">{url}</link>')
para('Course source: CCA Team Project Guidelines for UG Students, supplied by the user. Design sources: docs/design/UA2_schema_permissions.html and UA3_architecture_contracts.html. Verification sources: docs/testing/verification-2026-11-30.md, known-defects.md and screenshots/README.md.')
captions=[('01-student-opportunity-list.png','Figure 4. Published opportunities with IST deadlines.'),('04b-coordinator-placement-created.png','Figure 5. Coordinator selection creates the placement and three goals. This coordinator-only screen contains an internal note.'),('05c-student-checkin-submitted.png','Figure 6. Student check-in receipt. The pre-start note follows the disclosed prototype date interpretation.'),('06c-student-sees-mentor-feedback.png','Figure 7. Student reads assigned-mentor feedback.'),('07c-coordinator-placement-detail-c6.png','Figure 8. Coordinator’s read-only progress and feedback detail. Completion is supported separately by the live test record.')]
page()
heading('Appendix B Architecture and deployment')
def design_figure(name, caption, maxheight=565):
    figure=Image(str(assets/name))
    scale=min(480/figure.imageWidth,maxheight/figure.imageHeight)
    figure.drawWidth=figure.imageWidth*scale
    figure.drawHeight=figure.imageHeight*scale
    story.append(figure)
    para(caption)
    para('Source: Atul, UA-3 v0.3 figure export, PR #10. Design evidence; deployment execution is separately scoped.')
design_figure('UA3_fig1_architecture.png','Figure 9. InternTrack architecture including middleware, permissions, services and PostgreSQL.')
page()
heading('Appendix B Deployment')
design_figure('UA3_fig2_deployment.png','Figure 10. Developer laptop, approved demo server or local fallback, and GitHub CI.')
page()
heading('Appendix C Selection scenario sequence')
design_figure('UA3_fig5_seq_decision_placement.png','Figure 11. Recommendation, decision and placement (FR6, FR7), UA-3 section 8.3.')
page()
heading('Appendix C Sequence explanation')
para('Rendered from the reviewed UA-3 contract and state rules. Steps below describe the normal flow and required error behaviour; the evidence register identifies the executed tests.')
table([['Step','Sender to receiver','Message or response'],['1','Organization representative to application service','Record advisory Select recommendation and rationale; notify coordinators with RECOMMENDATION_ADDED.'],['2','Coordinator to decision view','Open application and review recommendation, mentor and history.'],['3','Coordinator to decision service','Submit Selected with public reason, next step and 2–3 goals.'],['4','Decision service to PostgreSQL','Lock/check application and active placement, validate recommendation and mentor.'],['5','Decision service to PostgreSQL','Atomically save Selected, StatusEvent, placement and goals.'],['6','Service to notice recipients','Inside the same transaction before COMMIT, write STATUS_CHANGED and PLACEMENT_CREATED for the student, and PLACEMENT_CREATED for the mentor.'],['7','Student to placement view','Read own placement, goals and public status trail.']],[42,165,273])
para('Alternative/error flow: invalid actor, stale state, missing advice/mentor/goals or existing active placement rejects the request without partial status/event/placement writes. The representative cannot make the final decision. The final Selected state is terminal in the reviewed prototype.')
para('Check-in sequence: student submits goal/accomplishment/blocker/next step; server derives the IST week and validates own Active placement and uniqueness; assigned mentor responds; student and coordinator read permitted feedback. Completed placements reject new notes. Prototype date-boundary interpretations remain disclosed.')
for name,caption in captions:
    page()
    heading('Appendix A Journey evidence')
    image_path=assets/name
    if name=='04b-coordinator-placement-created.png':
        from PIL import Image as PILImage
        original=PILImage.open(image_path)
        original.crop((80,610,1200,original.height)).save(assets/'selection-crop.png')
        image_path=assets/'selection-crop.png'
    img=Image(str(image_path))
    scale=min(480/img.imageWidth,600/img.imageHeight)
    img.drawWidth=img.imageWidth*scale
    img.drawHeight=img.imageHeight*scale
    story.append(img)
    para(caption)
    para('Source: Tharun’s PR #6 screenshot capture, 1 December 2026, synthetic seed_demo records. All 18 supplied captures were visually reviewed; five are selected here.')
def footer(canvas,doc):
    canvas.setFont('Helvetica',8)
    canvas.drawString(42,25,'InternTrack | Team review draft | 4 December 2026')
    canvas.drawRightString(553,25,str(doc.page))
doc=SimpleDocTemplate(str(out/'InternTrack_CCA_Review.pdf'),pagesize=(595,842),rightMargin=55,leftMargin=55,topMargin=42,bottomMargin=45)
doc.build(story,onFirstPage=footer,onLaterPages=footer)
from io import BytesIO
from reportlab.pdfgen import canvas as pdfcanvas
from pypdf import PdfReader, PdfWriter
reader=PdfReader(str(out/'InternTrack_CCA_Review.pdf'))
sequence_index=next(i for i,p in enumerate(reader.pages) if 'Appendix C Selection scenario sequence' in (p.extract_text() or ''))
buffer=BytesIO()
foldout=pdfcanvas.Canvas(buffer,pagesize=(842,595))
foldout.setFont('Helvetica-Bold',15)
foldout.drawString(35,560,'Appendix C Selection scenario sequence')
from PIL import Image as PILImage
figure_path=assets/'UA3_fig5_seq_decision_placement.png'
with PILImage.open(figure_path) as picture:
    width,height=picture.size
scale=min(772/width,440/height)
foldout.drawImage(str(figure_path),35,100,width=width*scale,height=height*scale)
foldout.setFont('Helvetica',9)
foldout.drawString(35,75,'Figure 11. Recommendation, decision and placement (FR6, FR7). Source: Atul, UA-3 section 8.3, PR #10.')
foldout.drawString(35,25,'InternTrack | Team review draft | 4 December 2026')
foldout.drawRightString(805,25,str(sequence_index+1))
foldout.save()
replacement=PdfReader(buffer)
writer=PdfWriter()
for index,p in enumerate(reader.pages):
    writer.add_page(replacement.pages[0] if index==sequence_index else p)
with (out/'InternTrack_CCA_Review.pdf').open('wb') as target:
    writer.write(target)
pdf=pdfium.PdfDocument(str(out/'InternTrack_CCA_Review.pdf'))
thumbs=[]
for i,p in enumerate(pdf):
    image=p.render(scale=0.8).to_pil()
    image.save(out/f'review-page-{i+1:02}.png')
    image.thumbnail((238,337))
    thumbs.append(image.copy())
from PIL import Image as PILImage,ImageDraw
sheet=PILImage.new('RGB',(238*4,360*math.ceil(len(thumbs)/4)),'#cccccc')
draw=ImageDraw.Draw(sheet)
for i,img in enumerate(thumbs):
    x=(i%4)*238;y=(i//4)*360
    sheet.paste(img,(x,y));draw.text((x+5,y+338),str(i+1),fill='black')
sheet.save(out/'review-contact-sheet.png')
print(f'Created {len(pdf)} pages')
