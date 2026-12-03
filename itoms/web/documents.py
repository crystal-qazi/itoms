"""Secure document upload and download routes."""
from __future__ import annotations

import hmac
from io import BytesIO
from flask import Blueprint, abort, flash, g, make_response, redirect, render_template, request, send_file, session, url_for

from itoms.security.decorators import login_required
from itoms.services.authorization import has_permission
from itoms.services.documents import (
    DocumentError, antivirus_scan_enabled, list_allowed_file_types, list_documents,
    list_document_shares,
    set_file_type_allowlist, upload_document, upload_document_version,
    create_document_share, revoke_document_share, download_document,
    list_document_versions, download_document_version, restore_document_version,
    archive_document, permanently_delete_document, list_document_folders,
    create_document_folder, set_document_folder_access,
    attach_document_to_ticket, detach_document_from_ticket, list_ticket_document_links,
)

documents_bp = Blueprint("documents", __name__, url_prefix="/documents")


def _valid_csrf() -> bool:
    token = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    return bool(token and hmac.compare_digest(str(token), str(supplied)))


@documents_bp.get("/")
@login_required
def index():
    items = list_documents(employee_id=g.employee_id)
    folders = list_document_folders(employee_id=g.employee_id)
    can_manage_types = has_permission(g.employee_id, "document.allowlist.manage")
    allowed_types = []
    if can_manage_types:
        try:
            allowed_types = list_allowed_file_types(actor_employee_id=g.employee_id)
        except DocumentError:
            allowed_types = []
    return render_template(
        "documents/index.html", documents=items, shares=list_document_shares(employee_id=g.employee_id),
        scan_bypass_active=not antivirus_scan_enabled(),
        versions={item["file_id"]: list_document_versions(employee_id=g.employee_id, file_id=item["file_id"])
                  for item in items},
        can_upload=(
            has_permission(g.employee_id, "document.upload")
            or any(folder["can_upload"] for folder in folders)
        ),
        can_manage_types=can_manage_types, allowed_types=allowed_types,
        folders=folders,
        can_create_root_folder=has_permission(g.employee_id, "document.folder.create"),
        csrf_token_value=session.get("csrf_token", ""),
    )


@documents_bp.post("/")
@login_required
def upload():
    if not _valid_csrf():
        return "Invalid request token", 400
    uploaded = request.files.get("document")
    if not uploaded:
        flash("Choose a document to upload.", "danger")
        return redirect(url_for("documents.index"))
    try:
        result = upload_document(
            actor_employee_id=g.employee_id, filename=uploaded.filename or "",
            content=uploaded.read(10 * 1024 * 1024 + 1),
            classification=request.form.get("classification", "INTERNAL").upper(),
            folder_id=int(request.form["folder_id"]) if request.form.get("folder_id", "").strip() else None,
        )
        if result["scan_status"] == "CLEAN":
            flash("Document uploaded and cleared by Trend Micro.", "success")
        elif result["scan_status"] == "UNSCANNED":
            flash("Development scan bypass active: document stored as UNSCANNED without antivirus scanning.", "warning")
        else:
            flash("Document is quarantined because the antivirus scan did not confirm CLEAN.", "warning")
    except (DocumentError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid document upload details.", "danger")
    return redirect(url_for("documents.index"))




@documents_bp.post("/folders")
@login_required
def folder_create():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        parent_value = request.form.get("parent_folder_id", "").strip()
        parent_folder_id = int(parent_value) if parent_value else None
        create_document_folder(
            actor_employee_id=g.employee_id,
            folder_name=request.form.get("folder_name", ""),
            parent_folder_id=parent_folder_id,
        )
        flash("Document folder created.", "success")
    except (DocumentError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid folder details.", "danger")
    return redirect(url_for("documents.index"))


@documents_bp.post("/folders/<int:folder_id>/access")
@login_required
def folder_access(folder_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        target_employee_id = int(request.form.get("employee_id", ""))
        requested_level = request.form.get("access_level", "").upper()
        access_level = None if requested_level == "REVOKE" else requested_level
        set_document_folder_access(
            actor_employee_id=g.employee_id, folder_id=folder_id,
            employee_id=target_employee_id, access_level=access_level,
        )
        flash("Folder access updated.", "success")
    except (DocumentError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid folder access details.", "danger")
    return redirect(url_for("documents.index"))


@documents_bp.post("/allowlist")
@login_required
def allowlist():
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        set_file_type_allowlist(
            actor_employee_id=g.employee_id,
            extension=request.form.get("extension", ""),
            mime_type=request.form.get("mime_type", ""),
            description=request.form.get("description", ""),
            is_active=request.form.get("is_active") == "1",
        )
        flash("Document file type allowlist updated.", "success")
    except DocumentError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("documents.index"))



@documents_bp.post("/<int:file_id>/versions")
@login_required
def version_upload(file_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    uploaded = request.files.get("document")
    if not uploaded:
        flash("Choose a new document version.", "danger")
        return redirect(url_for("documents.index"))
    try:
        result = upload_document_version(
            actor_employee_id=g.employee_id, file_id=file_id,
            filename=uploaded.filename or "", content=uploaded.read(10 * 1024 * 1024 + 1),
        )
        if result["scan_status"] == "CLEAN":
            flash(f"Version {result['version_number']} uploaded and cleared by Trend Micro.", "success")
        elif result["scan_status"] == "UNSCANNED":
            flash(f"Version {result['version_number']} stored as UNSCANNED: development scan bypass active.", "warning")
        else:
            flash("New version is quarantined until a clean antivirus scan is confirmed.", "warning")
    except DocumentError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("documents.index"))


@documents_bp.post("/<int:file_id>/shares")
@login_required
def share(file_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        create_document_share(
            actor_employee_id=g.employee_id, file_id=file_id,
            recipient_employee_id=int(request.form.get("recipient_employee_id", "")),
            permission="DOWNLOAD", expires_at=request.form.get("expires_at", ""),
            approval_request_id=int(request.form["approval_request_id"])
            if request.form.get("approval_request_id", "").strip() else None,
        )
        flash("Document download share created.", "success")
    except (DocumentError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid document share.", "danger")
    return redirect(url_for("documents.index"))


@documents_bp.post("/shares/<int:share_id>/revoke")
@login_required
def share_revoke(share_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        revoke_document_share(actor_employee_id=g.employee_id, share_id=share_id)
        flash("Document share revoked.", "success")
    except DocumentError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("documents.index"))



@documents_bp.post("/<int:file_id>/archive")
@login_required
def archive(file_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        archive_document(actor_employee_id=g.employee_id, file_id=file_id)
        flash("Document archived and active shares revoked.", "success")
    except DocumentError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("documents.index"))


@documents_bp.post("/<int:file_id>/delete")
@login_required
def permanent_delete(file_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        permanently_delete_document(
            actor_employee_id=g.employee_id, file_id=file_id,
            approval_request_id=int(request.form.get("approval_request_id", "")),
        )
        flash("Document permanently deleted after approval.", "success")
    except (DocumentError, ValueError, TypeError) as exc:
        flash(str(exc) or "Invalid deletion approval.", "danger")
    return redirect(url_for("documents.index"))




@documents_bp.post("/<int:file_id>/versions/<int:version_id>/restore")
@login_required
def version_restore(file_id: int, version_id: int):
    if not _valid_csrf():
        return "Invalid request token", 400
    try:
        result = restore_document_version(
            actor_employee_id=g.employee_id, file_id=file_id, version_id=version_id,
        )
        if result["scan_status"] == "CLEAN":
            flash(f"Version {result['version_number']} restored as a new current version.", "success")
        elif result["scan_status"] == "UNSCANNED":
            flash(f"Version {result['version_number']} restored as UNSCANNED: development scan bypass active.", "warning")
        else:
            flash("Restored version is quarantined until a clean antivirus scan is confirmed.", "warning")
    except DocumentError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("documents.index"))


@documents_bp.get("/<int:file_id>/versions/<int:version_id>/download")
@login_required
def version_download(file_id: int, version_id: int):
    try:
        content, filename, mime_type = download_document_version(
            employee_id=g.employee_id, file_id=file_id, version_id=version_id,
        )
    except DocumentError:
        abort(404)
    response = make_response(send_file(
        BytesIO(content), mimetype=mime_type, as_attachment=True,
        download_name=filename, conditional=False,
    ))
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@documents_bp.get("/<int:file_id>/download")
@login_required
def download(file_id: int):
    try:
        content, filename, mime_type = download_document(employee_id=g.employee_id, file_id=file_id)
    except DocumentError:
        abort(404)
    response = make_response(send_file(
        BytesIO(content), mimetype=mime_type, as_attachment=True,
        download_name=filename, conditional=False,
    ))
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@documents_bp.post("/ticket/<ticket_type>/<int:ticket_id>/attach")
@login_required
def ticket_attach(ticket_type: str, ticket_id: int):
    """Attach an existing managed document to an incident, service request or change."""
    if not _valid_csrf():
        return "Invalid request token", 400
    file_id_raw = request.form.get("file_id", "")
    try:
        file_id = int(file_id_raw)
    except (ValueError, TypeError):
        flash("A valid document reference is required.", "danger")
        return redirect(url_for("documents.index"))
    try:
        attach_document_to_ticket(
            actor_employee_id=g.employee_id,
            ticket_type=ticket_type,
            ticket_id=ticket_id,
            file_id=file_id,
        )
        flash("Document attached to ticket.", "success")
    except (DocumentError, ValueError) as exc:
        flash(str(exc) or "Could not attach document to ticket.", "danger")
    return redirect(url_for("documents.index"))


@documents_bp.post("/ticket/<ticket_type>/<int:ticket_id>/detach")
@login_required
def ticket_detach(ticket_type: str, ticket_id: int):
    """Detach a managed document from a ticket without deleting it."""
    if not _valid_csrf():
        return "Invalid request token", 400
    file_id_raw = request.form.get("file_id", "")
    try:
        file_id = int(file_id_raw)
    except (ValueError, TypeError):
        flash("A valid document reference is required.", "danger")
        return redirect(url_for("documents.index"))
    try:
        detach_document_from_ticket(
            actor_employee_id=g.employee_id,
            ticket_type=ticket_type,
            ticket_id=ticket_id,
            file_id=file_id,
        )
        flash("Document detached from ticket.", "success")
    except (DocumentError, ValueError) as exc:
        flash(str(exc) or "Could not detach document from ticket.", "danger")
    return redirect(url_for("documents.index"))


@documents_bp.get("/ticket/<ticket_type>/<int:ticket_id>/attachments")
@login_required
def ticket_attachments(ticket_type: str, ticket_id: int):
    """List documents attached to a ticket (read-only rollup)."""
    from itoms.services.documents import list_ticket_document_links
    try:
        links = list_ticket_document_links(ticket_type=ticket_type, ticket_id=ticket_id)
    except DocumentError:
        abort(404)
    return render_template(
        "documents/ticket_attachments.html",
        links=links,
        ticket_type=ticket_type,
        ticket_id=ticket_id,
        csrf_token_value=session.get("csrf_token", ""),
    )

