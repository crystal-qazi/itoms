"""Permission-filtered global search over existing module read services."""
from itoms.services.authorization import has_permission
from itoms.services.change_management import list_changes
from itoms.services.documents import list_documents
from itoms.services.directory_admin import DirectoryAdministrationError, list_directory
from itoms.services.incidents import list_incidents
from itoms.services.problems import list_problems
from itoms.services.release_management import list_releases
from itoms.services.service_requests import list_requests


class GlobalSearchError(ValueError):
    pass


def _matches(term, *values):
    needle = term.casefold()
    return any(needle in str(value or "").casefold() for value in values)


def search_all(*, actor_employee_id: int, query: str, per_type_limit: int = 8,
              enabled_modules: set[str] | None = None) -> dict:
    """Search metadata returned by module read services, which enforce record scope."""
    term = (query or "").strip()
    if len(term) < 2:
        raise GlobalSearchError("Enter at least 2 characters to search.")
    if len(term) > 80:
        raise GlobalSearchError("Search text must be 80 characters or fewer.")
    if type(per_type_limit) is not int or not 1 <= per_type_limit <= 10:
        raise GlobalSearchError("Invalid search result limit.")
    enabled = set(enabled_modules) if enabled_modules is not None else {
        'service_requests','incidents','changes','releases','problems','documents'
    }
    results = {key: [] for key in (
        "service_requests","incidents","changes","releases","problems","documents","employees"
    )}

    def add(group, kind, title, subtitle, endpoint, **params):
        results[group].append({"kind":kind,"title":str(title),"subtitle":str(subtitle),
                               "endpoint":endpoint,"params":params})

    for row in (list_requests(actor_employee_id=actor_employee_id, search=term,
                            search_metadata_only=True, limit=200) if 'service_requests' in enabled else []):
        if _matches(term, row.get("request_number"), row.get("title")):
            add("service_requests","Service request",row["title"],row["request_number"],
                "service_requests.detail",request_id=row["request_id"])
    for row in (list_incidents(actor_employee_id=actor_employee_id, search=term, limit=100) if 'incidents' in enabled else []):
        if _matches(term,row.get("ticket_number"),row.get("title")):
            add("incidents","Incident",row["title"],row["ticket_number"],
                "incidents.detail",ticket_id=row["ticket_id"])
    for row in (list_changes(actor_employee_id=actor_employee_id, search=term, limit=200) if 'changes' in enabled else []):
        if _matches(term,row.get("change_number"),row.get("title")):
            add("changes","Change",row["title"],row["change_number"],
                "changes.detail",change_id=row["change_id"])
    for row in (list_releases(actor_employee_id=actor_employee_id, search=term) if 'releases' in enabled else []):
        if _matches(term,row.get("release_key"),row.get("version_label")):
            add("releases","Software release",row["release_key"],row["version_label"],
                "releases.index")
    for row in (list_problems(actor_employee_id=actor_employee_id, search=term) if 'problems' in enabled else []):
        if _matches(term,row.get("problem_key"),row.get("title")):
            add("problems","Problem",row["title"],row["problem_key"],
                "problems.detail",problem_id=row["problem_id"])
    for row in (list_documents(employee_id=actor_employee_id, search=term) if 'documents' in enabled else []):
        if row.get("can_download") and _matches(term,row.get("original_filename")):
            add("documents","Document",row["original_filename"],
                row.get("folder_name") or "Document library","documents.download",
                file_id=row["file_id"])
    if has_permission(actor_employee_id,"identity.directory.manage"):
        try:
            directory=list_directory(actor_employee_id=actor_employee_id)
        except DirectoryAdministrationError:
            directory={}
        for row in directory.get("employees",[]):
            if _matches(term,row.get("employee_code"),row.get("full_name"),row.get("email")):
                add("employees","Employee",row["full_name"],row["employee_code"],
                    "directory_admin.index")
    for key, rows in results.items():
        results[key]=rows[:per_type_limit]
    return {"query":term,"results":results,
            "total":sum(len(rows) for rows in results.values()),
            "has_more_possible":any(len(rows)==per_type_limit for rows in results.values())}
