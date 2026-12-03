"""PWA shell tests: install metadata, safe navigation fallback and cache boundaries."""
import json

from itoms import create_app


class TestConfig:
    SECRET_KEY = "testing-key"
    TESTING = True
    DB_HOST = "127.0.0.1"
    DB_PORT = 3306
    DB_NAME = "test"
    DB_USER = "test"
    DB_PASSWORD = ""
    DB_CONNECT_TIMEOUT = 1
    LOG_LEVEL = "CRITICAL"

    @classmethod
    def validate(cls, config):
        return None


def test_manifest_exposes_installable_application_metadata():
    app = create_app(TestConfig)
    response = app.test_client().get("/static/manifest.webmanifest")

    assert response.status_code == 200
    manifest = json.loads(response.get_data(as_text=True))
    assert manifest["name"]
    assert manifest["short_name"] == "ITOMS"
    assert manifest["display"] == "standalone"
    assert manifest["start_url"] == "/"
    assert manifest["scope"] == "/"
    assert manifest["theme_color"]
    assert manifest["icons"]
    assert {icon["sizes"] for icon in manifest["icons"]} == {"192x192", "512x512"}
    assert all(icon["src"].startswith("/static/") for icon in manifest["icons"])
    for icon in manifest["icons"]:
        icon_response = app.test_client().get(icon["src"])
        assert icon_response.status_code == 200
        assert icon_response.mimetype == "image/png"


def test_root_service_worker_is_scoped_and_not_cached():
    app = create_app(TestConfig)
    response = app.test_client().get("/service-worker.js")

    assert response.status_code == 200
    assert response.headers["Service-Worker-Allowed"] == "/"
    assert response.headers["Cache-Control"] == "no-cache"
    assert "application/javascript" in response.mimetype


def test_service_worker_uses_network_first_navigation_and_static_only_cache():
    app = create_app(TestConfig)
    response = app.test_client().get("/static/sw.js")
    source = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'request.mode === "navigate"' in source
    assert "fetch(request).catch" in source
    assert '"/static/offline.html"' in source
    assert "if (!SHELL_ASSETS.includes(url.pathname)) return;" in source
    assert "cache.put(request, response.clone())" in source
    assert "caches.open(CACHE_NAME)" in source
    # Protected route HTML, API responses and operational records are not cache entries.
    assert '"/auth/home"' not in source
    assert '"/admin/audit/"' not in source


def test_offline_fallback_contains_no_protected_data_or_inline_script():
    app = create_app(TestConfig)
    response = app.test_client().get("/static/offline.html")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "You're offline" in page
    assert "protected workspaces" in page
    assert "<script" not in page
    assert "onclick=" not in page

def test_mobile_navigation_uses_bootstrap_focus_and_accessible_state_hooks():
    app = create_app(TestConfig)
    client = app.test_client()
    script = client.get("/static/js/app.js").get_data(as_text=True)
    stylesheet = client.get("/static/css/app.css").get_data(as_text=True)

    assert 'show.bs.offcanvas' in script
    assert 'hidden.bs.offcanvas' in script
    assert 'navigationToggle.focus()' in script
    assert 'navigation.querySelectorAll("a[href]")' in script
    assert ".mobile-nav-toggle{display:none}" in stylesheet
    assert ".mobile-nav-toggle{display:inline-flex}" in stylesheet
    assert "html.no-js .mobile-nav-toggle{display:none}" in stylesheet
    assert "html.no-js .app-body{flex-direction:column}" in stylesheet
    assert "html.no-js .app-sidebar{display:block" in stylesheet
    assert "background:var(--surface)" in stylesheet

def test_every_precached_shell_asset_is_available():
    app = create_app(TestConfig)
    client = app.test_client()
    assets = (
        "/static/vendor/bootstrap/css/bootstrap.min.css",
        "/static/css/app.css",
        "/static/vendor/bootstrap/js/bootstrap.bundle.min.js",
        "/static/js/app.js",
        "/static/manifest.webmanifest",
        "/static/images/itoms-icon.svg",
        "/static/images/itoms-icon-192.png",
        "/static/images/itoms-icon-512.png",
        "/static/offline.html",
    )

    for asset in assets:
        response = client.get(asset)
        assert response.status_code == 200, asset
