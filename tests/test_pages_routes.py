from html.parser import HTMLParser
from pathlib import Path
import posixpath
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.extend(value for key, value in attrs if key == "href" and value)


class PagesRouteTests(unittest.TestCase):
    def test_landing_pages_link_to_rendered_html_routes(self):
        landing_pages = ("index.html", "docs/index.html", "docs/test.html")
        for relative_page in landing_pages:
            with self.subTest(page=relative_page):
                page = ROOT / relative_page
                parser = LinkParser()
                parser.feed(page.read_text(encoding="utf-8"))
                for href in parser.hrefs:
                    if href.startswith(("https://", "http://", "#", "mailto:")):
                        continue
                    self.assertFalse(href.split("#", 1)[0].endswith(".md"), f"raw Markdown link in {relative_page}: {href}")
                    route = posixpath.normpath(posixpath.join(posixpath.dirname(relative_page), href.split("#", 1)[0]))
                    if route.endswith(".html"):
                        source_markdown = ROOT / route[:-5]
                        source_markdown = source_markdown.with_suffix(".md")
                        self.assertTrue(source_markdown.exists(), f"rendered route {href} has no Markdown source")

    def test_pages_build_renders_markdown_and_uploads_site_output(self):
        config = (ROOT / "_config.yml").read_text(encoding="utf-8")
        workflow = (ROOT / ".github/workflows/static.yml").read_text(encoding="utf-8")
        self.assertIn("markdown: kramdown", config)
        self.assertIn("relative_links:", config)
        self.assertIn("actions/jekyll-build-pages@v1", workflow)
        self.assertIn("path: ./_site", workflow)
        self.assertNotIn("path: '.'", workflow)


if __name__ == "__main__":
    unittest.main()
