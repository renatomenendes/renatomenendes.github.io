"""Validate the static portfolio in a real browser."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted(ROOT.rglob("index.html"))
SCREENSHOTS = Path("/tmp/portfolio-screenshots")
VISUAL_ROUTES = {
    ".", "portfolio", "portfolio/retencao", "credentials", "publicacoes"
}


def run() -> None:
    """Check navigation, layout, browser errors, and catalogue filtering."""
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}/"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                for width in (1280, 390):
                    page = browser.new_page(
                        viewport={"width": width, "height": 900}
                    )
                    errors = []
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    for path in PAGES:
                        route = path.relative_to(ROOT).parent.as_posix()
                        url = urljoin(base, "" if route == "." else route + "/")
                        response = page.goto(url)
                        assert response and response.ok, url
                        assert page.locator("h1").count() == 1, url
                        assert page.locator("main").count() == 1, url
                        assert page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth + 1"
                        ), f"Horizontal overflow: {url} ({width}px)"
                        if route in VISUAL_ROUTES:
                            name = route.replace("/", "-")
                            name = "home" if name == "." else name
                            page.screenshot(
                                path=SCREENSHOTS / f"{name}-{width}.png",
                                full_page=True,
                                animations="disabled",
                            )
                        ids = page.locator("[id]").evaluate_all(
                            "(elements) => elements.map(e => e.id)"
                        )
                        assert len(ids) == len(set(ids)), url
                        for href in page.locator("a[href]").evaluate_all(
                            "(elements) => elements.map(e => e.href)"
                        ):
                            target = urlparse(href)
                            if target.netloc != urlparse(base).netloc:
                                continue
                            local = ROOT / target.path.lstrip("/")
                            if local.is_dir():
                                local = local / "index.html"
                            assert local.is_file(), href
                            if target.fragment:
                                source = local.read_text(encoding="utf-8")
                                assert f'id="{target.fragment}"' in source, href
                    page.goto(urljoin(base, "publicacoes/"))
                    episodes = page.locator(
                        '#podcast a[href*="open.spotify.com/episode/"]'
                    ).evaluate_all("(elements) => elements.map(e => e.href)")
                    assert len(episodes) == 12
                    assert len(set(episodes)) == 12
                    assert page.locator(
                        '#podcast a[href="https://open.spotify.com/show/0qUGIXUIqhvw3IEtZJveV4"]'
                    ).count() == 1
                    page.goto(urljoin(base, "credentials/catalogo/"))
                    assert page.locator("tbody tr").count() == 257
                    page.locator("#catalog-search").fill("Databricks")
                    assert page.locator("tbody tr:visible").count() > 0
                    page.locator("#catalog-search").fill("semresultadoxyz")
                    assert page.locator("#catalog-count").inner_text() == (
                        "0 registros encontrados"
                    )
                    page.locator("#catalog-search").fill("")
                    page.locator("#catalog-platform").select_option("dio")
                    assert page.locator("tbody tr:visible").count() == 197
                    page.locator("#catalog-platform").select_option("coursera")
                    assert page.locator("tbody tr:visible").count() == 60
                    assert not errors, errors
                    page.close()
                browser.close()
        finally:
            server.shutdown()
            worker.join()
    print(f"Validated {len(PAGES)} pages at desktop and mobile widths.")


if __name__ == "__main__":
    run()
