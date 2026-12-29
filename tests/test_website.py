from __future__ import annotations

from os import environ
from typing import TYPE_CHECKING, Literal
from urllib.parse import urljoin

import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from playwright.sync_api import ConsoleMessage, Page, Response, Route

PROJECT_URL = environ["PROJECT_URL"]
BASE_URL = PROJECT_URL if PROJECT_URL.endswith("/") else f"{PROJECT_URL}/"

# Visited countries from website/src/travel-data.js; all 14 exist as polygons
# via world-atlas/countries-110m.json plus supplemental Malta & Singapore shapes.
VISITED_COUNTRY_NAMES = (
    "United States of America",
    "Cyprus",
    "Spain",
    "France",
    "United Kingdom",
    "Greece",
    "Italy",
    "Malta",
    "Norway",
    "Portugal",
    "Turkey",
    "China",
    "Singapore",
    "Australia",
)
UNVISITED_COUNTRY_NAMES = ("Germany", "Brazil", "Japan", "Canada")

AUSTRALIA_COORDS = (133.7751, -25.2744)
BRAZIL_COORDS = (-51.9253, -14.235)
GERMANY_COORDS = (10.4515, 51.1657)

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


def _load_page(page: Page, query: str = "") -> None:
    """Navigate to BASE_URL with optional query string and wait for map stage."""
    page.goto(f"{BASE_URL}{query}", wait_until="load")
    expect(page.locator(".map-stage")).to_be_visible()


def _load_2d_map(page: Page) -> None:
    """Load the 2D Apache ECharts map view and wait for initialization."""
    _load_page(page, "?view=2d")
    expect(page.locator("#map-2d canvas")).to_be_visible()
    page.wait_for_function(
        "() => Boolean(document.querySelector('#map-2d')?.__echartsInstance)"
    )


def _sample_2d_pixel(page: Page, coords: tuple[float, float]) -> list[int]:
    """Return RGBA pixel values on the 2D ECharts canvas for [lng, lat]."""
    return page.evaluate(
        """([lng, lat]) => {
            const container = document.querySelector('#map-2d');
            const chart = container?.__echartsInstance;
            const canvas = container?.querySelector('canvas');
            if (!chart || !canvas) {
                throw new Error('ECharts canvas not ready');
            }
            const point = chart.convertToPixel('geo', [lng, lat]);
            const rect = canvas.getBoundingClientRect();
            const scaleX = canvas.width / rect.width;
            const scaleY = canvas.height / rect.height;
            const ctx = canvas.getContext('2d');
            if (!ctx) {
                throw new Error('2D context unavailable');
            }
            const px = Math.round(point[0] * scaleX);
            const py = Math.round(point[1] * scaleY);
            return Array.from(ctx.getImageData(px, py, 1, 1).data);
        }""",
        list(coords),
    )


def _geo_to_viewport(page: Page, coords: tuple[float, float]) -> tuple[float, float]:
    """Convert [lng, lat] on the 2D map into viewport (x, y) coordinates."""
    pos: dict[str, float] = page.evaluate(
        """([lng, lat]) => {
            const container = document.querySelector('#map-2d');
            const chart = container?.__echartsInstance;
            const canvas = container?.querySelector('canvas');
            if (!chart || !canvas) {
                throw new Error('ECharts canvas not ready');
            }
            const [cx, cy] = chart.convertToPixel('geo', [lng, lat]);
            const rect = canvas.getBoundingClientRect();
            return { x: rect.left + cx, y: rect.top + cy };
        }""",
        list(coords),
    )
    return (pos["x"], pos["y"])


def _get_2d_zoom(page: Page) -> float:
    """Return the current geo zoom factor of the 2D ECharts map."""
    return float(
        page.evaluate(
            """() => {
                const chart = document.querySelector('#map-2d')?.__echartsInstance;
                const opt = chart?.getOption();
                return opt?.geo?.[0]?.zoom ?? 1;
            }"""
        )
    )


def test_website_title(page: Page) -> None:
    """Test that the website title is 'Travel Map'."""
    # Act
    page.goto(PROJECT_URL, wait_until="domcontentloaded")
    # Assert
    assert page.title() == "Travel Map"


def test_page_heading(page: Page) -> None:
    """Test that the page renders a single main heading and visited summary."""
    # Act
    _load_2d_map(page)
    heading = page.locator("h1")
    summary = page.locator("#travel-summary")

    # Assert
    expect(heading).to_have_count(1)
    expect(heading).to_be_visible()
    expect(heading).to_have_text("Places I have travelled to")
    expect(summary).to_be_visible()
    expect(summary).to_have_text("14 countries & territories visited")


def test_no_page_or_network_errors(page: Page) -> None:
    """Test that loading and switching views causes no unexpected errors."""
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

    # Act - load default 3D view, switch to 2D, and switch back to 3D
    _load_page(page)
    expect(page.locator("#map-3d canvas, #map-3d .map-fallback").first).to_be_visible()
    page.locator("#btn-view-2d").click()
    expect(page.locator("#map-2d canvas")).to_be_visible()
    page.locator("#btn-view-3d").click()
    expect(page.locator("#map-3d")).to_be_visible()

    # Assert
    assert page_errors == [], f"Uncaught page errors: {page_errors}"
    assert failed_responses == [], f"Failed HTTP responses: {failed_responses}"
    assert console_errors == [], f"Unexpected console errors: {console_errors}"


def test_view_selector_switches_between_3d_and_2d(page: Page) -> None:
    """Test switching between 3D Globe and 2D Map tabs updates UI and URL."""
    # Act - initial default view is 3D Globe
    _load_page(page)
    btn_3d = page.locator("#btn-view-3d")
    btn_2d = page.locator("#btn-view-2d")
    panel_3d = page.locator("#map-3d")
    panel_2d = page.locator("#map-2d")
    hint = page.locator("#map-hint")

    # Assert - 3D view active
    expect(btn_3d).to_have_attribute("aria-selected", "true")
    expect(btn_2d).to_have_attribute("aria-selected", "false")
    expect(panel_3d).to_be_visible()
    expect(panel_2d).to_be_hidden()
    expect(panel_3d.locator("canvas, .map-fallback").first).to_be_visible()
    expect(hint).to_contain_text("Drag to rotate")

    # Act - switch to 2D Map
    btn_2d.click()
    canvas_2d = panel_2d.locator("canvas")
    expect(canvas_2d).to_be_visible()
    canvas_box = canvas_2d.bounding_box()

    # Assert - 2D view active
    assert "view=2d" in page.url
    expect(btn_2d).to_have_attribute("aria-selected", "true")
    expect(btn_3d).to_have_attribute("aria-selected", "false")
    expect(panel_2d).to_be_visible()
    expect(panel_3d).to_be_hidden()
    assert canvas_box is not None
    assert canvas_box["width"] > 0
    assert canvas_box["height"] > 0
    expect(hint).to_contain_text("Scroll to zoom")

    # Act - switch back to 3D Globe
    btn_3d.click()

    # Assert - 3D view active again
    assert "view=3d" in page.url
    expect(btn_3d).to_have_attribute("aria-selected", "true")
    expect(btn_2d).to_have_attribute("aria-selected", "false")
    expect(panel_3d).to_be_visible()
    expect(panel_2d).to_be_hidden()


def test_query_param_loads_2d_view_directly(page: Page) -> None:
    """Test that ?view=2d opens the Apache ECharts 2D map directly."""
    # Act
    _load_2d_map(page)

    # Assert
    expect(page.locator("#btn-view-2d")).to_have_attribute("aria-selected", "true")
    expect(page.locator("#btn-view-3d")).to_have_attribute("aria-selected", "false")
    expect(page.locator("#map-2d")).to_be_visible()
    expect(page.locator("#map-3d")).to_be_hidden()


def test_visited_countries_are_selected(page: Page) -> None:
    """Test that all rendered visited countries are marked and painted green."""
    # Act
    _load_2d_map(page)
    series_values: dict[str, int] = page.evaluate(
        """() => {
            const chart = document.querySelector('#map-2d')?.__echartsInstance;
            const data = chart?.getOption()?.series?.[0]?.data ?? [];
            return Object.fromEntries(data.map((item) => [item.name, item.value]));
        }"""
    )
    red, green, blue, alpha = _sample_2d_pixel(page, AUSTRALIA_COORDS)

    # Assert - dataset values
    for country in VISITED_COUNTRY_NAMES:
        assert series_values.get(country) == 1, (
            f"Expected {country!r} to be marked visited (1), "
            f"got {series_values.get(country)!r}"
        )

    # Assert - rendered pixel inside Australia is visibly green
    assert alpha == 255
    assert green > red, f"Expected green > red for Australia, got {(red, green, blue)}"
    assert green > blue, (
        f"Expected green > blue for Australia, got {(red, green, blue)}"
    )


def test_unvisited_countries_are_not_selected(page: Page) -> None:
    """Test that representative unvisited countries are not highlighted green."""
    # Act
    _load_2d_map(page)
    series_values: dict[str, int] = page.evaluate(
        """() => {
            const chart = document.querySelector('#map-2d')?.__echartsInstance;
            const data = chart?.getOption()?.series?.[0]?.data ?? [];
            return Object.fromEntries(data.map((item) => [item.name, item.value]));
        }"""
    )
    red, green, blue, alpha = _sample_2d_pixel(page, BRAZIL_COORDS)

    # Assert - dataset values
    for country in UNVISITED_COUNTRY_NAMES:
        assert series_values.get(country) == 0, (
            f"Expected {country!r} to be marked unvisited (0), "
            f"got {series_values.get(country)!r}"
        )

    # Assert - rendered pixel inside Brazil is not vibrant green
    assert alpha == 255
    assert green <= red + 25, (
        f"Expected Brazil not to be highlighted green, got {(red, green, blue)}"
    )


def test_country_hover_shows_and_hides_tooltip(page: Page) -> None:
    """Test that hovering countries shows accurate tooltips and leaving hides them."""
    # Arrange
    _load_2d_map(page)
    au_x, au_y = _geo_to_viewport(page, AUSTRALIA_COORDS)
    de_x, de_y = _geo_to_viewport(page, GERMANY_COORDS)
    au_tooltip = page.locator("#map-2d").get_by_text("Australia")
    de_tooltip = page.locator("#map-2d").get_by_text("Germany")

    # Act & Assert - visited country tooltip
    page.mouse.move(au_x, au_y)
    expect(au_tooltip).to_be_visible()
    expect(page.locator("#map-2d")).to_contain_text("Visited")

    # Act & Assert - unvisited country tooltip
    page.mouse.move(de_x, de_y)
    expect(de_tooltip).to_be_visible()
    expect(page.locator("#map-2d")).to_contain_text("Not visited")

    # Act & Assert - hide tooltip when leaving map
    page.mouse.move(0, 0)
    expect(de_tooltip).to_be_hidden()


def test_2d_map_zoom_interaction(page: Page) -> None:
    """Test that scrolling over the 2D map zooms in and back out."""
    # Arrange
    _load_2d_map(page)
    canvas = page.locator("#map-2d canvas")
    box = canvas.bounding_box()
    assert box is not None
    initial_zoom = _get_2d_zoom(page)

    # Act - zoom in with wheel
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.wheel(0, -300)
    page.wait_for_function(
        """(minZoom) => {
            const chart = document.querySelector('#map-2d')?.__echartsInstance;
            return (chart?.getOption()?.geo?.[0]?.zoom ?? 0) > minZoom;
        }""",
        arg=initial_zoom,
    )
    zoomed_in = _get_2d_zoom(page)

    # Assert - zoomed in
    assert zoomed_in > initial_zoom

    # Act - zoom back out with wheel
    page.mouse.wheel(0, 300)
    page.wait_for_function(
        """(maxZoom) => {
            const chart = document.querySelector('#map-2d')?.__echartsInstance;
            return (chart?.getOption()?.geo?.[0]?.zoom ?? Infinity) < maxZoom;
        }""",
        arg=zoomed_in,
    )
    zoomed_out = _get_2d_zoom(page)

    # Assert - zoomed back out
    assert zoomed_out < zoomed_in


def test_security_meta_tags_present(page: Page) -> None:
    """Test that expected security meta tags are configured on the page."""
    # Act
    page.goto(PROJECT_URL, wait_until="domcontentloaded")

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
    # Check HTTP response headers directly to avoid Firefox deadlocks when
    # inspecting responses/DOM of blocked iframes.
    response = page.request.get(BASE_URL)
    headers = {key.lower(): value for key, value in response.headers.items()}
    x_frame_options = headers.get("x-frame-options", "").lower()
    csp_header = headers.get("content-security-policy", "").lower()
    blocked_by_headers = (
        "deny" in x_frame_options
        or "sameorigin" in x_frame_options
        or "frame-ancestors 'none'" in csp_header
    )

    wrapper_url = urljoin(BASE_URL, "__frame_test__.html")

    def handle_wrapper(route: Route) -> None:
        html = (
            "<!doctype html><html><body>"
            f'<iframe id="embed" src="{BASE_URL}"></iframe>'
            "</body></html>"
        )
        route.fulfill(status=200, content_type="text/html", body=html)

    page.route(wrapper_url, handle_wrapper)

    if blocked_by_headers:
        page.goto(wrapper_url, wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        loaded_frames = [
            frame
            for frame in page.frames
            if frame != page.main_frame
            and frame.url.rstrip("/") == BASE_URL.rstrip("/")
        ]
        assert loaded_frames == [], (
            "Expected iframe to be blocked by headers, "
            f"but loaded: {[frame.url for frame in loaded_frames]}"
        )
    else:
        page.goto(wrapper_url, wait_until="commit")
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
    """Test that header, view selector, and map render on desktop and mobile."""
    # Arrange
    page.set_viewport_size({"width": width, "height": height})

    # Act
    _load_2d_map(page)
    heading_box = page.locator("h1").bounding_box()
    selector_box = page.locator(".view-selector").bounding_box()
    stage_box = page.locator(".map-stage").bounding_box()
    canvas_box = page.locator("#map-2d canvas").bounding_box()

    # Assert
    for label, box in (
        ("h1", heading_box),
        (".view-selector", selector_box),
        (".map-stage", stage_box),
        ("#map-2d canvas", canvas_box),
    ):
        assert box is not None, f"Missing bounding box for {label}"
        assert box["width"] > 0, f"Zero width for {label}"
        assert box["height"] > 0, f"Zero height for {label}"


@pytest.mark.parametrize(
    ("color_scheme", "expected_background"),
    [
        ("light", "rgb(248, 250, 252)"),
        ("dark", "rgb(22, 25, 32)"),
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
    _load_2d_map(page)
    background_color = page.evaluate(
        "() => getComputedStyle(document.documentElement).backgroundColor"
    )

    # Assert
    assert background_color == expected_background


def test_basic_accessibility(page: Page) -> None:
    """Test essential document metadata, landmarks, and tablist structure."""
    # Act
    _load_2d_map(page)
    icon_href = page.locator('link[rel="icon"]').get_attribute("href")

    # Assert
    expect(page.locator("html")).to_have_attribute("lang", "en")
    assert page.title().strip() != ""
    assert icon_href is not None
    assert icon_href.endswith("earth-globe.ico")
    expect(page.locator("h1")).to_have_count(1)
    expect(page.locator("main.map-stage")).to_have_count(1)
    expect(page.locator('[role="tablist"]')).to_have_count(1)
    expect(page.locator('[role="tab"]')).to_have_count(2)
    expect(page.locator('[role="tabpanel"]')).to_have_count(2)
