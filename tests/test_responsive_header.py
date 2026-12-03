"""Regression guard: the Phase C header search box must not overflow a 390px
mobile viewport (WCAG 1.4.10 reflow, found in the 2026-12-03 browser acceptance).

Browser acceptance measured .header-actions at ~402px min-content inside the
390px viewport because .app-header was a single non-wrapping flex row. The fix
lives in the max-width:600px media block of app.css; this test keeps those
rules present so a future stylesheet edit cannot silently reintroduce the
overflow.
"""
from pathlib import Path

import pytest

APP_CSS = Path(__file__).resolve().parents[1] / "itoms" / "static" / "css" / "app.css"


@pytest.fixture(scope="module")
def mobile_block() -> str:
    css = APP_CSS.read_text(encoding="utf-8")
    marker = "@media(max-width:600px){"
    blocks = []
    for start in (i for i in range(len(css)) if css.startswith(marker, i)):
        depth = 0
        for i in range(start + len(marker) - 1, len(css)):
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
                if depth == 0:
                    blocks.append(css[start:i + 1])
                    break
    assert blocks, "no max-width:600px media block found"
    mobile = [b for b in blocks if ".mobile-nav-toggle" in b]
    assert mobile, "no max-width:600px media block containing the mobile nav rules"
    return mobile[0]


def test_header_wraps_on_mobile(mobile_block: str) -> None:
    assert ".app-header{height:auto;flex-wrap:wrap" in mobile_block


def test_header_actions_can_shrink(mobile_block: str) -> None:
    assert ".header-actions{flex-wrap:wrap" in mobile_block
    assert "min-width:0" in mobile_block


def test_header_search_input_can_shrink(mobile_block: str) -> None:
    assert "#header-global-search{min-width:0" in mobile_block
