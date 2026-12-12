"""Authenticated employee-facing Helpdesk complaint routes."""
from __future__ import annotations
import hmac
from flask import Blueprint,flash,g,redirect,render_template,request,session,url_for
from itoms.security.decorators import login_required
from itoms.services.authorization import ResourceContext,has_permission
from itoms.services.complaints import ComplaintError,add_comment,assign_complaint,create_complaint,get_complaint_detail,link_record,list_assignable_teams,list_complaints,transition_complaint
from itoms.db.connection import get_connection
complaints_bp=Blueprint("complaints",__name__,url_prefix="/complaints")
def _csrf():
 t=session.get("csrf_token",""); return bool(t and hmac.compare_digest(str(t),str(request.form.get("csrf_token",""))))
def _categories():
 c=get_connection(); q=c.cursor(dictionary=True)
 try: q.execute("SELECT category_id,category_name FROM system_categories WHERE module_key='complaints' AND is_active=TRUE ORDER BY category_name"); return q.fetchall()
 finally: q.close(); c.close()
@complaints_bp.get("/")
@login_required
def index():
 try: rows=list_complaints(actor_employee_id=g.employee_id,search=request.args.get("search",""),status=request.args.get("status",""))
 except ComplaintError: rows=[]
 return render_template("complaints/index.html",complaints=rows,can_create=has_permission(g.employee_id,"complaint.create"),categories=_categories(),csrf_token_value=session.get("csrf_token",""),search=request.args.get("search",""),selected_status=request.args.get("status",""))
@complaints_bp.post("/")
@login_required
def create():
 if not _csrf(): return "Invalid request token",400
 try:
  raw=request.form.get("category_id","").strip()
  cid=create_complaint(actor_employee_id=g.employee_id,title=request.form.get("title",""),description=request.form.get("description",""),priority=request.form.get("priority","MEDIUM"),severity=request.form.get("severity","MEDIUM"),affected_users=int(request.form.get("affected_users","1")),category_id=int(raw) if raw else None)
 except (ComplaintError,ValueError,TypeError) as exc:
  flash(str(exc) or "Invalid complaint details.","danger"); return redirect(url_for("complaints.index"))
 flash("Complaint submitted successfully.","success"); return redirect(url_for("complaints.detail",complaint_id=cid))
@complaints_bp.get("/<int:complaint_id>")
@login_required
def detail(complaint_id):
 try: item=get_complaint_detail(actor_employee_id=g.employee_id,complaint_id=complaint_id)
 except ComplaintError: return "Complaint not found.",404
 ctx=ResourceContext(owner_employee_id=item["requester_employee_id"],team_id=item["assigned_team_id"],department_id=item["department_id"])
 return render_template("complaints/detail.html",item=item,teams=list_assignable_teams(actor_employee_id=g.employee_id),can_assign=has_permission(g.employee_id,"complaint.assign",ctx),can_update=has_permission(g.employee_id,"complaint.update",ctx),can_link=has_permission(g.employee_id,"complaint.link",ctx),can_comment=has_permission(g.employee_id,"complaint.comment",ctx),csrf_token_value=session.get("csrf_token",""))
@complaints_bp.post("/<int:complaint_id>/comments")
@login_required
def comment(complaint_id):
 if not _csrf(): return "Invalid request token",400
 try:
  internal=request.form.get("visibility")=="internal"
  add_comment(actor_employee_id=g.employee_id,complaint_id=complaint_id,body=request.form.get("body",""),internal=internal); flash("Note saved.","success")
 except ComplaintError as exc: flash(str(exc),"danger")
 return redirect(url_for("complaints.detail",complaint_id=complaint_id))
@complaints_bp.post("/<int:complaint_id>/status")
@login_required
def status(complaint_id):
 if not _csrf(): return "Invalid request token",400
 try: transition_complaint(actor_employee_id=g.employee_id,complaint_id=complaint_id,new_status=request.form.get("status",""),resolution_summary=request.form.get("resolution_summary","")); flash("Complaint updated.","success")
 except ComplaintError as exc: flash(str(exc),"danger")
 return redirect(url_for("complaints.detail",complaint_id=complaint_id))
@complaints_bp.post("/<int:complaint_id>/links")
@login_required
def link(complaint_id):
 if not _csrf(): return "Invalid request token",400
 try: link_record(actor_employee_id=g.employee_id,complaint_id=complaint_id,record_type=request.form.get("record_type",""),record_id=int(request.form.get("record_id",""))); flash("Related work linked.","success")
 except (ComplaintError,ValueError,TypeError) as exc: flash(str(exc) or "Invalid record reference.","danger")
 return redirect(url_for("complaints.detail",complaint_id=complaint_id))

@complaints_bp.post("/<int:complaint_id>/assignment")
@login_required
def assignment(complaint_id):
 if not _csrf(): return "Invalid request token",400
 try:
  team=int(request.form.get("assigned_team_id",""))
  raw=request.form.get("assigned_employee_id","").strip()
  assign_complaint(actor_employee_id=g.employee_id,complaint_id=complaint_id,assigned_team_id=team,assigned_employee_id=int(raw) if raw else None)
  flash("Complaint assignment updated.","success")
 except (ComplaintError,ValueError,TypeError) as exc: flash(str(exc) or "Select a valid team.","danger")
 return redirect(url_for("complaints.detail",complaint_id=complaint_id))
