"""Global search route."""
from flask import Blueprint, abort, current_app, g, render_template, request
from itoms.security.decorators import login_required
from itoms.services.global_search import GlobalSearchError, search_all

search_bp = Blueprint("global_search", __name__, url_prefix="/search")


@search_bp.get("/")
@login_required
def index():
    query = request.args.get("q", "")
    if not query.strip():
        return render_template("search/index.html", query="", results={}, total=0,
                               has_more_possible=False, error=None)
    try:
        from itoms.services.system_settings import list_enabled_module_keys
        data = search_all(actor_employee_id=g.employee_id, query=query,
                          enabled_modules=set(list_enabled_module_keys()))
    except GlobalSearchError as exc:
        return render_template("search/index.html", query=query[:80], results={},
                               total=0, has_more_possible=False, error=str(exc)), 400
    except Exception:
        current_app.logger.exception("Global search failed.")
        abort(503, description="Search is temporarily unavailable.")
    return render_template("search/index.html", **data, error=None)
