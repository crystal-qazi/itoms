"""Helpdesk complaint cases; technical work remains in linked Incident/Service Request records."""
from __future__ import annotations
from datetime import datetime,timezone
import secrets
from itoms.db.connection import get_connection
from itoms.services.authorization import ResourceContext,has_permission,has_permission_in_transaction

class ComplaintError(ValueError): pass
TRANSITIONS={"SUBMITTED":{"TRIAGED","CANCELLED"},"TRIAGED":{"IN_PROGRESS","WAITING_FOR_REQUESTER","RESOLVED","CANCELLED"},"IN_PROGRESS":{"WAITING_FOR_REQUESTER","RESOLVED"},"WAITING_FOR_REQUESTER":{"IN_PROGRESS","RESOLVED","CANCELLED"},"RESOLVED":{"CLOSED","IN_PROGRESS"},"CLOSED":set(),"CANCELLED":set()}
def _context(cur,cid):
 cur.execute("""SELECT c.requester_employee_id,c.assigned_team_id,COALESCE(t.department_id,e.department_id)
 FROM complaint_cases c JOIN employees e ON e.employee_id=c.requester_employee_id
 LEFT JOIN teams t ON t.team_id=c.assigned_team_id LEFT JOIN employees a ON a.employee_id=c.assigned_employee_id WHERE c.complaint_id=%s""",(cid,))
 r=cur.fetchone()
 return ResourceContext(owner_employee_id=r[0],team_id=r[1],department_id=r[2]) if r else None
def create_complaint(*,actor_employee_id,title,description,priority="MEDIUM",severity="MEDIUM",affected_users=1,category_id=None):
 title=(title or "").strip(); description=(description or "").strip()
 if not title or len(title)>240: raise ComplaintError("Complaint title is required (maximum 240 characters).")
 if not description or len(description)>20000: raise ComplaintError("Complaint description is required (maximum 20,000 characters).")
 if priority not in {"LOW","MEDIUM","HIGH","CRITICAL"}: raise ComplaintError("Invalid complaint priority.")
 if severity not in {"LOW","MEDIUM","HIGH","CRITICAL"}: raise ComplaintError("Invalid complaint severity.")
 if isinstance(affected_users,bool) or not isinstance(affected_users,int) or not 1<=affected_users<=1000000: raise ComplaintError("Affected users must be a positive whole number.")
 conn=get_connection(); cur=conn.cursor()
 try:
  cur.execute("SELECT department_id FROM employees WHERE employee_id=%s AND is_active=TRUE",(actor_employee_id,)); emp=cur.fetchone()
  if not emp: raise ComplaintError("Only active registered employees can submit complaints.")
  if not has_permission_in_transaction(cur,actor_employee_id,"complaint.create",ResourceContext(owner_employee_id=actor_employee_id,department_id=emp[0])): raise ComplaintError("You are not authorized to submit complaints. Contact your administrator.")
  if category_id is not None:
   cur.execute("SELECT 1 FROM system_categories WHERE category_id=%s AND module_key='complaints' AND is_active=TRUE",(category_id,))
   if not cur.fetchone(): raise ComplaintError("Select an active complaint category.")
  cur.execute("SELECT first_response_minutes,resolution_minutes FROM incident_sla_policies WHERE priority=%s AND is_active=TRUE AND is_paused=FALSE",(priority,))
  sla=cur.fetchone(); rd=sd=None
  if sla:
   cur.execute("SELECT DATE_ADD(UTC_TIMESTAMP(),INTERVAL %s MINUTE),DATE_ADD(UTC_TIMESTAMP(),INTERVAL %s MINUTE)",(sla[0],sla[1])); rd,sd=cur.fetchone()
  number="CMP-"+datetime.now(timezone.utc).strftime("%Y%m%d")+"-"+secrets.token_hex(3).upper()
  cur.execute("""INSERT INTO complaint_cases (complaint_number,title,description,category_id,requester_employee_id,priority,severity,affected_users,first_response_due_at,resolution_due_at)
  VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(number,title,description,category_id,actor_employee_id,priority,severity,affected_users,rd,sd))
  cid=int(cur.lastrowid)
  cur.execute("INSERT INTO complaint_activity (complaint_id,actor_employee_id,activity_key,new_value) VALUES (%s,%s,'COMPLAINT_SUBMITTED',%s)",(cid,actor_employee_id,number))
  cur.execute("INSERT INTO audit_events (actor_employee_id,event_key,target_type,target_id,outcome) VALUES (%s,'COMPLAINT_CREATED','complaint',%s,'SUCCESS')",(actor_employee_id,str(cid)))
  conn.commit(); return cid
 except Exception: conn.rollback(); raise
 finally: cur.close(); conn.close()
def list_complaints(*,actor_employee_id,search="",status=""):
 search=(search or "").strip()
 if len(search)>100: raise ComplaintError("Search text must be 100 characters or fewer.")
 if status and status not in TRANSITIONS: raise ComplaintError("Invalid complaint status.")
 conn=get_connection(); cur=conn.cursor(dictionary=True)
 try:
  cur.execute("""SELECT c.complaint_id,c.complaint_number,c.title,c.status,c.priority,c.requester_employee_id,c.assigned_team_id,c.created_at,
  COALESCE(t.team_name,'Unassigned') team_name,e.full_name requester_name,COALESCE(t.department_id,e.department_id) department_id
  FROM complaint_cases c JOIN employees e ON e.employee_id=c.requester_employee_id LEFT JOIN teams t ON t.team_id=c.assigned_team_id
  WHERE (%s='' OR c.status=%s) AND (%s='' OR c.complaint_number LIKE %s OR c.title LIKE %s)
  ORDER BY c.created_at DESC,c.complaint_id DESC LIMIT 250""",(status,status,search,"%"+search+"%","%"+search+"%"))
  rows=cur.fetchall()
  return [x for x in rows if has_permission(actor_employee_id,"complaint.read",ResourceContext(owner_employee_id=x["requester_employee_id"],team_id=x["assigned_team_id"],department_id=x["department_id"]))]
 finally: cur.close(); conn.close()
def get_complaint_detail(*,actor_employee_id,complaint_id):
 conn=get_connection(); cur=conn.cursor(dictionary=True)
 try:
  cur.execute("""SELECT c.*,e.full_name requester_name,COALESCE(t.team_name,'Unassigned') team_name,COALESCE(a.full_name,'Unassigned') assignee_name,
  COALESCE(t.department_id,e.department_id) department_id,
  (c.first_response_due_at IS NOT NULL AND c.first_responded_at IS NULL AND c.first_response_due_at<UTC_TIMESTAMP()) first_response_breached,
  (c.resolution_due_at IS NOT NULL AND c.resolved_at IS NULL AND c.status NOT IN ('CLOSED','CANCELLED') AND c.resolution_due_at<UTC_TIMESTAMP()) resolution_breached
  FROM complaint_cases c JOIN employees e ON e.employee_id=c.requester_employee_id LEFT JOIN teams t ON t.team_id=c.assigned_team_id LEFT JOIN employees a ON a.employee_id=c.assigned_employee_id WHERE c.complaint_id=%s""",(complaint_id,))
  item=cur.fetchone()
  if not item: raise ComplaintError("Complaint not found.")
  ctx=ResourceContext(owner_employee_id=item["requester_employee_id"],team_id=item["assigned_team_id"],department_id=item["department_id"])
  if not has_permission(actor_employee_id,"complaint.read",ctx): raise ComplaintError("Complaint not found.")
  internal=has_permission(actor_employee_id,"complaint.comment.internal",ctx)
  cur.execute("""SELECT c.body,c.is_internal,c.created_at,COALESCE(e.full_name,'Former employee') author_name
  FROM complaint_comments c LEFT JOIN employees e ON e.employee_id=c.author_employee_id
  WHERE c.complaint_id=%s AND (%s=TRUE OR c.is_internal=FALSE) ORDER BY c.created_at,c.comment_id""",(complaint_id,internal)); item["comments"]=cur.fetchall()
  cur.execute("""SELECT activity_key,old_value,new_value,created_at FROM complaint_activity
  WHERE complaint_id=%s AND (is_requester_visible=TRUE OR %s=TRUE) ORDER BY created_at,activity_id""",(complaint_id,internal)); item["timeline"]=cur.fetchall()
  item["can_internal"]=internal; item["incidents"]=[]; item["service_requests"]=[]
  cur.execute("""SELECT i.ticket_id,i.ticket_number,i.title,i.status,i.priority,i.requester_employee_id,i.assigned_team_id,COALESCE(t.department_id,e.department_id) department_id
  FROM complaint_incident_links l JOIN incident_tickets i ON i.ticket_id=l.ticket_id JOIN employees e ON e.employee_id=i.requester_employee_id LEFT JOIN teams t ON t.team_id=i.assigned_team_id WHERE l.complaint_id=%s""",(complaint_id,))
  for x in cur.fetchall():
   if has_permission(actor_employee_id,"incident.read",ResourceContext(owner_employee_id=x["requester_employee_id"],team_id=x["assigned_team_id"],department_id=x["department_id"])): item["incidents"].append(x)
  cur.execute("""SELECT r.request_id,r.request_number,r.title,r.status,r.priority,r.requester_employee_id,r.assigned_team_id,COALESCE(t.department_id,e.department_id) department_id
  FROM complaint_service_request_links l JOIN service_requests r ON r.request_id=l.request_id JOIN employees e ON e.employee_id=r.requester_employee_id LEFT JOIN teams t ON t.team_id=r.assigned_team_id WHERE l.complaint_id=%s""",(complaint_id,))
  for x in cur.fetchall():
   if has_permission(actor_employee_id,"service_request.read",ResourceContext(owner_employee_id=x["requester_employee_id"],team_id=x["assigned_team_id"],department_id=x["department_id"])): item["service_requests"].append(x)
  return item
 finally: cur.close(); conn.close()
def add_comment(*,actor_employee_id,complaint_id,body,internal=False):
 body=(body or "").strip()
 if not body or len(body)>20000: raise ComplaintError("Comment is required (maximum 20,000 characters).")
 conn=get_connection(); cur=conn.cursor()
 try:
  ctx=_context(cur,complaint_id)
  if not ctx: raise ComplaintError("Complaint not found.")
  perm="complaint.comment.internal" if internal else "complaint.comment"
  if not has_permission_in_transaction(cur,actor_employee_id,perm,ctx,lock_employee_ids=[ctx.owner_employee_id]): raise ComplaintError("Not authorized to add this complaint comment.")
  cur.execute("SELECT requester_employee_id,assigned_team_id FROM complaint_cases WHERE complaint_id=%s FOR UPDATE",(complaint_id,)); row=cur.fetchone()
  if not row or row[0]!=ctx.owner_employee_id or row[1]!=ctx.team_id: raise ComplaintError("Complaint changed; reload and retry.")
  cur.execute("INSERT INTO complaint_comments (complaint_id,author_employee_id,body,is_internal) VALUES (%s,%s,%s,%s)",(complaint_id,actor_employee_id,body,internal))
  if not internal: cur.execute("UPDATE complaint_cases SET first_responded_at=UTC_TIMESTAMP() WHERE complaint_id=%s AND requester_employee_id<>%s AND first_responded_at IS NULL",(complaint_id,actor_employee_id))
  cur.execute("INSERT INTO complaint_activity (complaint_id,actor_employee_id,activity_key,new_value,is_requester_visible) VALUES (%s,%s,%s,%s,%s)",(complaint_id,actor_employee_id,"INTERNAL_NOTE_ADDED" if internal else "PUBLIC_REPLY_ADDED","Staff note" if internal else "Public reply",not internal))
  cur.execute("INSERT INTO audit_events (actor_employee_id,event_key,target_type,target_id,outcome) VALUES (%s,'COMPLAINT_COMMENT_ADDED','complaint',%s,'SUCCESS')",(actor_employee_id,str(complaint_id)))
  conn.commit()
 except Exception: conn.rollback(); raise
 finally: cur.close(); conn.close()
def transition_complaint(*,actor_employee_id,complaint_id,new_status,resolution_summary=""):
 summary=(resolution_summary or "").strip()
 if new_status not in TRANSITIONS: raise ComplaintError("Invalid complaint status.")
 if new_status=="RESOLVED" and not summary: raise ComplaintError("Resolution summary is required before resolving.")
 if len(summary)>20000: raise ComplaintError("Resolution summary is too long.")
 conn=get_connection(); cur=conn.cursor()
 try:
  ctx=_context(cur,complaint_id)
  if not ctx or not has_permission_in_transaction(cur,actor_employee_id,"complaint.update",ctx,lock_employee_ids=[ctx.owner_employee_id]): raise ComplaintError("Not authorized to update this complaint.")
  cur.execute("SELECT status,requester_employee_id,assigned_team_id FROM complaint_cases WHERE complaint_id=%s FOR UPDATE",(complaint_id,)); row=cur.fetchone()
  if not row or row[1]!=ctx.owner_employee_id or row[2]!=ctx.team_id: raise ComplaintError("Complaint changed; reload and retry.")
  old=row[0]
  if new_status not in TRANSITIONS[old]: raise ComplaintError("This complaint status transition is not allowed.")
  cur.execute("""UPDATE complaint_cases SET status=%s,resolution_summary=CASE WHEN %s='RESOLVED' THEN %s WHEN %s='IN_PROGRESS' THEN NULL ELSE resolution_summary END,
  resolved_at=CASE WHEN %s='RESOLVED' THEN UTC_TIMESTAMP() WHEN %s='IN_PROGRESS' THEN NULL ELSE resolved_at END,
  closed_at=CASE WHEN %s='CLOSED' THEN UTC_TIMESTAMP() ELSE closed_at END WHERE complaint_id=%s""",(new_status,new_status,summary,new_status,new_status,new_status,new_status,complaint_id))
  cur.execute("INSERT INTO complaint_activity (complaint_id,actor_employee_id,activity_key,old_value,new_value,is_requester_visible) VALUES (%s,%s,'STATUS_CHANGED',%s,%s,%s)",(complaint_id,actor_employee_id,old,new_status,new_status!="TRIAGED"))
  cur.execute("INSERT INTO audit_events (actor_employee_id,event_key,target_type,target_id,outcome) VALUES (%s,'COMPLAINT_STATUS_CHANGED','complaint',%s,'SUCCESS')",(actor_employee_id,str(complaint_id)))
  conn.commit()
 except Exception: conn.rollback(); raise
 finally: cur.close(); conn.close()
def link_record(*,actor_employee_id,complaint_id,record_type,record_id):
 if record_type not in {"incident","service_request"} or isinstance(record_id,bool) or not isinstance(record_id,int) or record_id<=0: raise ComplaintError("Select a valid Incident or Service Request.")
 conn=get_connection(); cur=conn.cursor()
 try:
  ctx=_context(cur,complaint_id)
  if not ctx or not has_permission_in_transaction(cur,actor_employee_id,"complaint.link",ctx,lock_employee_ids=[ctx.owner_employee_id]): raise ComplaintError("Not authorized to link work to this complaint.")
  if record_type=="incident":
   cur.execute("SELECT i.requester_employee_id,i.assigned_team_id,COALESCE(t.department_id,e.department_id) FROM incident_tickets i JOIN employees e ON e.employee_id=i.requester_employee_id LEFT JOIN teams t ON t.team_id=i.assigned_team_id WHERE i.ticket_id=%s",(record_id,)); perm="incident.read"; table="complaint_incident_links"; col="ticket_id"
  else:
   cur.execute("SELECT r.requester_employee_id,r.assigned_team_id,COALESCE(t.department_id,e.department_id) FROM service_requests r JOIN employees e ON e.employee_id=r.requester_employee_id LEFT JOIN teams t ON t.team_id=r.assigned_team_id WHERE r.request_id=%s",(record_id,)); perm="service_request.read"; table="complaint_service_request_links"; col="request_id"
  target=cur.fetchone()
  if not target: raise ComplaintError("Linked record not found.")
  tctx=ResourceContext(owner_employee_id=target[0],team_id=target[1],department_id=target[2])
  if not has_permission_in_transaction(cur,actor_employee_id,perm,tctx): raise ComplaintError("You cannot access that linked record.")
  if record_type=="incident": cur.execute("SELECT requester_employee_id,assigned_team_id FROM incident_tickets WHERE ticket_id=%s FOR UPDATE",(record_id,))
  else: cur.execute("SELECT requester_employee_id,assigned_team_id FROM service_requests WHERE request_id=%s FOR UPDATE",(record_id,))
  locked=cur.fetchone()
  if not locked or locked[0]!=target[0] or locked[1]!=target[1]: raise ComplaintError("Linked record changed; reload and retry.")
  cur.execute(f"INSERT INTO {table} (complaint_id,{col},linked_by) VALUES (%s,%s,%s)",(complaint_id,record_id,actor_employee_id))
  cur.execute("INSERT INTO complaint_activity (complaint_id,actor_employee_id,activity_key,new_value,is_requester_visible) VALUES (%s,%s,'RELATED_RECORD_LINKED',%s,TRUE)",(complaint_id,actor_employee_id,f"{record_type}:{record_id}"))
  cur.execute("INSERT INTO audit_events (actor_employee_id,event_key,target_type,target_id,outcome,details) VALUES (%s,'COMPLAINT_RECORD_LINKED','complaint',%s,'SUCCESS',JSON_OBJECT('record_type',%s,'record_id',%s))",(actor_employee_id,str(complaint_id),record_type,record_id))
  conn.commit()
 except Exception as exc:
  conn.rollback()
  if getattr(exc,"errno",None)==1062: raise ComplaintError("That record is already linked.") from None
  raise
 finally: cur.close(); conn.close()

def list_assignable_teams(*,actor_employee_id):
 conn=get_connection(); cur=conn.cursor(dictionary=True)
 try:
  cur.execute("SELECT t.team_id,t.team_name,t.department_id FROM teams t JOIN departments d ON d.department_id=t.department_id AND d.is_active=TRUE WHERE t.is_active=TRUE ORDER BY t.team_name")
  return [x for x in cur.fetchall() if has_permission(actor_employee_id,"complaint.assign",ResourceContext(team_id=x["team_id"],department_id=x["department_id"]))]
 finally: cur.close(); conn.close()

def assign_complaint(*,actor_employee_id,complaint_id,assigned_team_id,assigned_employee_id=None):
 if isinstance(assigned_team_id,bool) or not isinstance(assigned_team_id,int) or assigned_team_id<=0: raise ComplaintError("Select a valid team.")
 if assigned_employee_id is not None and (isinstance(assigned_employee_id,bool) or not isinstance(assigned_employee_id,int) or assigned_employee_id<=0): raise ComplaintError("Select a valid team member.")
 conn=get_connection(); cur=conn.cursor()
 try:
  old=_context(cur,complaint_id)
  if not old: raise ComplaintError("Complaint not found.")
  cur.execute("SELECT department_id FROM teams WHERE team_id=%s AND is_active=TRUE",(assigned_team_id,)); team=cur.fetchone()
  if not team: raise ComplaintError("Selected team is inactive or unavailable.")
  new=ResourceContext(owner_employee_id=old.owner_employee_id,team_id=assigned_team_id,department_id=team[0])
  if not has_permission_in_transaction(cur,actor_employee_id,"complaint.update",old,lock_employee_ids=[old.owner_employee_id]) or not has_permission_in_transaction(cur,actor_employee_id,"complaint.assign",new,lock_employee_ids=[old.owner_employee_id]):
   raise ComplaintError("Not authorized to update this complaint or assign it to the selected team.")
  cur.execute("SELECT department_id,is_active FROM teams WHERE team_id=%s FOR UPDATE",(assigned_team_id,)); locked_team=cur.fetchone()
  if not locked_team or not locked_team[1] or locked_team[0]!=team[0]: raise ComplaintError("Selected team changed; retry assignment.")
  if assigned_employee_id is not None:
   cur.execute("""SELECT 1 FROM employee_team_memberships m JOIN employees e ON e.employee_id=m.employee_id AND e.is_active=TRUE
    WHERE m.employee_id=%s AND m.team_id=%s""",(assigned_employee_id,assigned_team_id))
   if not cur.fetchone(): raise ComplaintError("Selected employee is not an active member of that team.")
  cur.execute("SELECT requester_employee_id,assigned_team_id,assigned_employee_id FROM complaint_cases WHERE complaint_id=%s FOR UPDATE",(complaint_id,)); row=cur.fetchone()
  if not row or row[0]!=old.owner_employee_id or row[1]!=old.team_id: raise ComplaintError("Complaint assignment changed; reload and retry.")
  cur.execute("UPDATE complaint_cases SET assigned_team_id=%s,assigned_employee_id=%s WHERE complaint_id=%s",(assigned_team_id,assigned_employee_id,complaint_id))
  cur.execute("INSERT INTO complaint_activity (complaint_id,actor_employee_id,activity_key,old_value,new_value,is_requester_visible) VALUES (%s,%s,'ASSIGNMENT_CHANGED',%s,%s,TRUE)",(complaint_id,actor_employee_id,str(row[1] or "Unassigned"),str(assigned_team_id)))
  cur.execute("INSERT INTO audit_events (actor_employee_id,event_key,target_type,target_id,outcome) VALUES (%s,'COMPLAINT_ASSIGNED','complaint',%s,'SUCCESS')",(actor_employee_id,str(complaint_id)))
  conn.commit()
 except Exception: conn.rollback(); raise
 finally: cur.close(); conn.close()
