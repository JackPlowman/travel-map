from __future__ import annotations

import re
from os import environ
from typing import TYPE_CHECKING, Literal
from urllib.parse import urljoin

import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from playwright.sync_api import ConsoleMessage, Page, Response, Route

PROJECT_URL = environ["PROJECT_URL"]
BASE_URL = PROJECT_URL if PROJECT_URL.endswith("/") else f"{PROJECT_URL}/"

# ISO 3166-2 codes from website/src/travel-map.js that exist in
# jsvectormap's built-in world map. Note: MT (Malta) and SG (Singapore) are
# configured in travel-map.js but are absent from jsvectormap's world.js paths.
VISITED_COUNTRY_CODES = (
    "US",
    "CY",
    "ES",
    "FR",
    "GB",
    "GR",
    "IT",
    "NO",
    "PT",
    "TR",
    "CN",
    "AU",
)
UNVISITED_COUNTRY_CODES = ("DE", "BR", "JP", "CA")

# Browser notices emitted because security policies are intentionally duplicated
# as <meta http-equiv="..."> tags in website/index.html for static hosting.
IGNORED_CONSOLE_ERROR_SUBSTRINGS = (
    "x-frame-options",
    "frame-ancestors",
)

EXPECTED_SECURITY_META_EXACT = {
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cross-Origin-Embedder-Policy": "credentialless",
    "Cross-Origin-Opener-Policy": "same-origin",
}

SCALE_PATTERN = re.compile(r"scale\(([^)]+)\)")


def _parse_scale(transform: str | None) -> float:
    """Extract the numeric scale factor from an SVG transform attribute."""
    assert transform is not None, "Expected SVG transform attribute to be set"
    match = SCALE_PATTERN.search(transform)
    assert match is not None, f"Could not find scale() in transform: {transform!r}"
    return float(match.group(1))


def _load_map(page: Page) -> None:
    """Navigate to PROJECT_URL and wait for the jsVectorMap SVG to render."""
    page.goto(PROJECT_URL, wait_until="networkidle")
    expect(page.locator("#map svg")).to_be_visible()


def test_website_title(page: Page) -> None:
    """Test that the website title is 'Travel Map'."""
    # Act
    page.goto(PROJECT_URL)
    # Assert
    assert page.title() == "Travel Map"


def test_page_heading(page: Page) -> None:
    """Test that the page renders a single visible main heading."""
    # Act
    _load_map(page)
    heading = page.locator("h1")
    # Assert
    expect(heading).to_have_count(1)
    expect(heading).to_be_visible()
    expect(heading).to_have_text("Places I have travelled to")


def test_no_page_or_network_errors(page: Page) -> None:
    """Test that loading the page causes no unexpected errors or failed requests."""
    # Arrange
    page_errors: list[str] = []
    failed_responses: list[tuple[int, str]] = []
    console_errors: list[str] = []

    def on_console(message: ConsoleMessage) -> None:
        if message.type != "error":
            return
        lower_text = message.text.lower()
        if any(token in lower_text for token in IGNORED_CONSOLE_ERROR_SUBSTRINGS):
            return
        console_errors.append(message.text)

    def on_response(response: Response) -> None:
        if response.status >= 400:
            failed_responses.append((response.status, response.url))

    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("response", on_response)
    page.on("console", on_console)

    # Act
    _load_map(page)

    # Assert
    assert page_errors == [], f"Uncaught page errors: {page_errors}"
    assert failed_responses == [], f"Failed HTTP responses: {failed_responses}"
    assert console_errors == [], f"Unexpected console errors: {console_errors}"


def test_map_renders_svg_and_controls(page: Page) -> None:
    """Test that the map container, SVG regions, and zoom buttons render."""
    # Act
    _load_map(page)
    map_container = page.locator("#map")
    box = map_container.bounding_box()
    region_count = page.locator("#map svg path.jvm-region[data-code]").count()

    # Assert
    expect(map_container).to_be_visible()
    assert box is not None
    assert box["width"] > 0
    assert box["height"] > 0
    assert region_count > 100
    expect(page.locator(".jvm-zoom-btn.jvm-zoomin")).to_be_visible()
    expect(page.locator(".jvm-zoom-btn.jvm-zoomout")).to_be_visible()


def test_visited_countries_are_selected(page: Page) -> None:
    """Test that all rendered visited countries are highlighted in green."""
    # Act
    _load_map(page)

    # Assert
    for code in VISITED_COUNTRY_CODES:
        region = page.locator(f'#map svg path.jvm-region[data-code="{code}"]')
        expect(region).to_have_count(1)
        expect(region).to_have_attribute("fill", "green")
        computed_fill = region.evaluate("el => getComputedStyle(el).fill")
        assert computed_fill == "rgb(0, 128, 0)", (
            f"Expected green fill for {code}, got {computed_fill}"
        )


def test_unvisited_countries_are_not_selected(page: Page) -> None:
    """Test that representative unvisited countries are not highlighted green."""
    # Act
    _load_map(page)

    # Assert
    for code in UNVISITED_COUNTRY_CODES:
        region = page.locator(f'#map svg path.jvm-region[data-code="{code}"]')
        expect(region).to_have_count(1)
        assert region.get_attribute("fill") != "green"


def test_selected_country_hover_style(page: Page) -> None:
    """Test that hovering a visited country changes its fill to gray."""
    # Arrange
    _load_map(page)
    region = page.locator('#map svg path.jvm-region[data-code="AU"]')

    # Act
    region.hover()

    # Assert
    expect(region).to_have_attribute("fill", "gray")


def test_country_hover_shows_and_hides_tooltip(page: Page) -> None:
    """Test that hovering a country shows its tooltip and leaving hides it."""
    # Arrange
    _load_map(page)
    region = page.locator('#map svg path.jvm-region[data-code="AU"]')
    tooltip = page.locator(".jvm-tooltip")

    # Act & Assert - show on hover
    region.hover()
    expect(tooltip).to_be_visible()
    expect(tooltip).to_contain_text("Australia")

    # Act & Assert - hide when pointer leaves
    page.mouse.move(0, 0)
    expect(tooltip).to_be_hidden()


def test_zoom_controls_change_map_scale(page: Page) -> None:
    """Test that zoom-in and zoom-out buttons update the SVG group scale."""
    # Arrange
    _load_map(page)
    regions_group = page.locator("#map svg g#jvm-regions-group")
    initial_scale = _parse_scale(regions_group.get_attribute("transform"))

    # Act - zoom in and wait for jsVectorMap animation to settle (~1.5x)
    page.locator(".jvm-zoom-btn.jvm-zoomin").click()
    page.wait_for_function(
        """(minScale) => {
            const g = document.querySelector('#map svg g#jvm-regions-group');
            const t = g ? (g.getAttribute('transform') || '') : '';
            const m = t.match(/scale\\(([^)]+)\\)/);
            return Boolean(m && parseFloat(m[1]) >= minScale);
        }""",
        arg=initial_scale * 1.45,
    )
    zoomed_in_scale = _parse_scale(regions_group.get_attribute("transform"))

    # Assert - zoomed in
    assert zoomed_in_scale > initial_scale

    # Act - zoom out and wait for scale to return close to initial_scale
    page.locator(".jvm-zoom-btn.jvm-zoomout").click()
    page.wait_for_function(
        """(targetScale) => {
            const g = document.querySelector('#map svg g#jvm-regions-group');
            const t = g ? (g.getAttribute('transform') || '') : '';
            const m = t.match(/scale\\(([^)]+)\\)/);
            return Boolean(m && Math.abs(parseFloat(m[1]) - targetScale) < 0.01);
        }""",
        arg=initial_scale,
    )
    zoomed_out_scale = _parse_scale(regions_group.get_attribute("transform"))

    # Assert - zoomed back out
    assert zoomed_out_scale < zoomed_in_scale
    assert zoomed_out_scale == pytest.approx(initial_scale, rel=1e-2)


def test_security_meta_tags_present(page: Page) -> None:
    """Test that expected security meta tags are configured on the page."""
    # Act
    page.goto(PROJECT_URL)

    # Assert exact meta values
    for http_equiv, expected_content in EXPECTED_SECURITY_META_EXACT.items():
        meta = page.locator(f'meta[http-equiv="{http_equiv}"]')
        expect(meta).to_have_count(1)
        expect(meta).to_have_attribute("content", expected_content)

    # Assert CSP directives
    csp_meta = page.locator('meta[http-equiv="Content-Security-Policy"]')
    expect(csp_meta).to_have_count(1)
    csp_content = csp_meta.get_attribute("content") or ""
    assert "default-src 'self'" in csp_content
    assert "object-src 'none'" in csp_content

    # Assert Permissions-Policy directive
    permissions_meta = page.locator('meta[http-equiv="Permissions-Policy"]')
    expect(permissions_meta).to_have_count(1)
    permissions_content = permissions_meta.get_attribute("content") or ""
    assert "camera=()" in permissions_content


def test_clickjacking_protection_blocks_embedding(page: Page) -> None:
    """Test that framing is blocked by HTTP headers or security.js frame-busting."""
    # Arrange
    wrapper_url = urljoin(BASE_URL, "__frame_test__.html")
    embedded_headers: dict[str, str] = {}

    def handle_wrapper(route: Route) -> None:
        html = (
            "<!doctype html><html><body>"
            f'<iframe id="embed" src="{BASE_URL}"></iframe>'
            "</body></html>"
        )
        route.fulfill(status=200, content_type="text/html", body=html)

    def on_response(response: Response) -> None:
        if response.url.rstrip("/") == BASE_URL.rstrip("/"):
            embedded_headers.update(
                {key.lower(): value for key, value in response.headers.items()}
            )

    page.route(wrapper_url, handle_wrapper)
    page.on("response", on_response)

    # Act
    page.goto(wrapper_url, wait_until="load")

    x_frame_options = embedded_headers.get("x-frame-options", "").lower()
    csp_header = embedded_headers.get("content-security-policy", "").lower()
    blocked_by_headers = (
        "deny" in x_frame_options
        or "sameorigin" in x_frame_options
        or "frame-ancestors 'none'" in csp_header
    )

    # Assert
    if blocked_by_headers:
        child_frames = [frame for frame in page.frames if frame != page.main_frame]
        for frame in child_frames:
            assert frame.locator("#map svg").count() == 0
    else:
        page.wait_for_url(
            lambda url: url.rstrip("/") == BASE_URL.rstrip("/"),
            timeout=5000,
        )


@pytest.mark.parametrize(
    ("asset_path", "expected_substrings"),
    [
        ("earth-globe.ico", ()),
        ("robots.txt", ("User-agent: *", "Sitemap:")),
        ("sitemap.xml", ("<urlset", "https://jackplowman.github.io/travel-map/")),
    ],
)
def test_static_assets_accessible(
    page: Page,
    asset_path: str,
    expected_substrings: tuple[str, ...],
) -> None:
    """Test that static public assets are served with HTTP 200 under base path."""
    # Act
    response = page.request.get(urljoin(BASE_URL, asset_path))

    # Assert
    assert response.status == 200
    assert len(response.body()) > 0
    if expected_substrings:
        body_text = response.text()
        for expected in expected_substrings:
            assert expected in body_text


@pytest.mark.parametrize(
    ("width", "height"),
    [
        (1280, 720),
        (375, 667),
    ],
)
def test_responsive_viewports(page: Page, width: int, height: int) -> None:
    """Test that heading and map render visibly on desktop and mobile viewports."""
    # Arrange
    page.set_viewport_size({"width": width, "height": height})

    # Act
    _load_map(page)
    heading_box = page.locator("h1").bounding_box()
    svg_box = page.locator("#map svg").bounding_box()

    # Assert
    assert heading_box is not None
    assert heading_box["width"] > 0
    assert heading_box["height"] > 0
    assert svg_box is not None
    assert svg_box["width"] > 0
    assert svg_box["height"] > 0


@pytest.mark.parametrize(
    ("color_scheme", "expected_background"),
    [
        ("light", "rgb(255, 255, 255)"),
        ("dark", "rgb(36, 36, 36)"),
    ],
)
def test_color_schemes(
    page: Page,
    color_scheme: Literal["light", "dark"],
    expected_background: str,
) -> None:
    """Test that root background color responds to light and dark color schemes."""
    # Arrange
    page.emulate_media(color_scheme=color_scheme)

    # Act
    _load_map(page)
    background_color = page.evaluate(
        "() => getComputedStyle(document.documentElement).backgroundColor"
    )

    # Assert
    assert background_color == expected_background


def test_basic_accessibility(page: Page) -> None:
    """Test essential document metadata and landmark structure."""
    # Act
    _load_map(page)
    icon_href = page.locator('link[rel="icon"]').get_attribute("href")

    # Assert
    expect(page.locator("html")).to_have_attribute("lang", "en")
    assert page.title().strip() != ""
    assert icon_href is not None
    assert icon_href.endswith("earth-globe.ico")
    expect(page.locator("h1")).to_have_count(1)
    expect(page.locator("#map")).to_have_count(1)
