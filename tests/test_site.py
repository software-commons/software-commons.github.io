"""Offline checks of the shipped pages. No sibling repositories are needed."""

from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

from tools import directory


SITE = Path(__file__).resolve().parents[1] / "site"
HOST = "https://software-commons.github.io"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.links = []
        self.labels = []
        self.ids = []
        self.projects = {}
        self.project = None
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if "aria-labelledby" in attrs:
            self.labels.extend(attrs["aria-labelledby"].split())
        if tag == "li" and "id" in attrs:
            self.project = attrs["id"]
            self.projects[self.project] = []
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])
                if self.project:
                    self.projects[self.project].append(attrs[key])

    def handle_endtag(self, tag):
        if tag == "li":
            self.project = None

    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {"/": Page(SITE / "index.html"), "/directory/": Page(directory.OUTPUT)}

    def test_navigation_and_accessibility(self):
        for path, page in self.pages.items():
            with self.subTest(path=path):
                self.assertEqual(len(page.ids), len(set(page.ids)))
                self.assertTrue(set(page.labels).issubset(page.ids))
                self.assertEqual(page.elements("html")[0]["lang"], "en")
                self.assertEqual(len(page.elements("h1")), 1)
                self.assertEqual(page.elements("a")[0]["href"], "#main")
                self.assertEqual(page.elements("main")[0]["id"], "main")
                self.assertEqual(page.elements("main")[0]["tabindex"], "-1")
                self.assertTrue(all("alt" in a for a in page.elements("img")))
                self.assertFalse(page.elements("script"))
                self.assertTrue(any("script-src 'none'" in m.get("content", "") for m in page.elements("meta")))
                self.assertIn("/directory/", [a["href"] for a in page.elements("a")])

    def test_sitemap_and_canonical_urls(self):
        sitemap = ElementTree.parse(SITE / "sitemap.xml")
        self.assertCountEqual([e.text for e in sitemap.findall(".//{*}loc")], [HOST + p for p in self.pages])
        self.assertIn(HOST + "/sitemap.xml", (SITE / "robots.txt").read_text(encoding="utf-8"))
        for path, page in self.pages.items():
            canonical = [a["href"] for a in page.elements("link") if a.get("rel") == "canonical"]
            self.assertEqual(canonical, [HOST + path])

    def test_relative_links_and_fragments(self):
        for path, page in self.pages.items():
            for link in page.links:
                with self.subTest(path=path, link=link):
                    parsed = urlsplit(urljoin(HOST + path, link))
                    if parsed.netloc == "github.com":
                        self.assertRegex(link, r"^https://github\.com/software-commons(?:/|$)")
                    elif parsed.path in self.pages:
                        self.assertEqual(parsed.netloc, urlsplit(HOST).netloc)
                        if parsed.fragment:
                            self.assertIn(parsed.fragment, self.pages[parsed.path].ids)
                    else:
                        self.assertEqual(parsed.netloc, urlsplit(HOST).netloc)
                        self.assertTrue((SITE / parsed.path.lstrip("/")).is_file())

    def test_project_destinations(self):
        page = self.pages["/directory/"]
        self.assertEqual(len(page.elements("details")), 34)
        self.assertEqual(len(page.elements("summary")), 34)
        self.assertEqual(len(page.projects), 34)
        self.assertEqual(sum(key.endswith("-index") for key in page.projects), 29)
        for key, links in page.projects.items():
            with self.subTest(project=key):
                repo = ".github" if key == "standards" else key
                base = f"{directory.ORG}/{repo}"
                self.assertIn(base, links)
                self.assertIn(base + "/blob/main/README.md", links)
                self.assertIn(base + ("/tags" if key == "standards" else "/releases"), links)
                reviewed = re.escape(base) + r"/blob/[0-9a-f]{40}/README\.md"
                self.assertEqual(sum(bool(re.fullmatch(reviewed, link)) for link in links), 1)

    def test_dependency_navigation(self):
        page = self.pages["/directory/"]
        peers = {key: [a[1:] for a in urls if a.startswith("#")] for key, urls in page.projects.items()}
        self.assertCountEqual(peers["software-atlas"], [key for key in peers if key.endswith("-index")])
        self.assertCountEqual(peers["license-tools"], ["commons-engine", "license-index"])
        self.assertEqual(peers["license-index"], ["commons-engine"])
        self.assertEqual(sum(map(len, peers.values())), 102 + 3)
        for key, inputs in peers.items():
            self.assertEqual(len(inputs), len(set(inputs)))
            self.assertNotIn(key, inputs)


if __name__ == "__main__":
    unittest.main()
