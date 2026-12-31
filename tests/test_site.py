"""Offline checks of the shipped pages. No sibling repositories are needed."""

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shlex
import unittest
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

from tools import directory


SITE = Path(__file__).resolve().parents[1] / "site"
HOST = "https://software-commons.github.io"
ENGINE = "b355a05503c26869b1909bf85651a12dc406533e"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.links = []
        self.labels = []
        self.ids = []
        self.projects = {}
        self.project = None
        self.source = path.read_text(encoding="utf-8")
        self.feed(self.source)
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
        cls.pages = {"/": Page(SITE / "index.html"), "/directory/": Page(directory.OUTPUT),
                     "/try/": Page(SITE / "try/index.html")}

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
                self.assertEqual(page.links.count(
                    "https://github.com/software-commons/software-commons.github.io/blob/main/NOTICE"), 1)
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
        snapshots = {a["href"] for a in page.elements("a")
                     if a.get("aria-label", "").startswith("Reviewed snapshot of ")}
        self.assertEqual(len(snapshots), 34)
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
                self.assertEqual(sum(bool(re.fullmatch(reviewed, link)) for link in links
                                     if link in snapshots), 1)

    def test_directory_separates_snapshots_and_later_work(self):
        page = self.pages["/directory/"]
        self.assertEqual(page.source.count("<small>At review</small>"), 34)
        self.assertEqual(page.source.count(">Release history</a>"), 33)
        self.assertEqual(page.source.count(">Version tags</a>"), 1)
        self.assertIn("Release history can be empty", page.source)
        self.assertIn(f"{directory.DOCS}/DOMAIN_CATALOG.md", page.links)
        later = re.findall(r"<p>Later work · (.*?)</p>", page.source)
        self.assertEqual(len(later), len(directory.LATER_WORK))
        targets = []
        for repo, entries in directory.LATER_WORK.items():
            key = "standards" if repo == ".github" else repo
            for revision, path, label in entries:
                self.assertRegex(revision, "^[0-9a-f]{40}$")
                target = f"{directory.ORG}/{repo}/blob/{revision}/{path}"
                self.assertIn(target, page.projects[key])
                self.assertIn(f'aria-label="{label} for ', page.source)
                targets.append(target)
        self.assertCountEqual(re.findall(r'<a href="([^"]+)"', "".join(later)), targets)

    def test_development_guides_preserve_historical_stages(self):
        home = self.pages["/"]
        page = self.pages["/directory/"]
        self.assertIn("<small>At review</small> Proposal only", page.source)
        self.assertIn("Atlas development client", home.source)
        self.assertNotIn("still in planning", home.source)
        atlas = [url for url in home.links if "/software-atlas/blob/" in url]
        self.assertEqual(len(atlas), 1)
        self.assertTrue(atlas[0].endswith("/GUIDE.md"))
        self.assertIn(atlas[0], page.projects["software-atlas"])
        self.assertTrue(any(url.endswith("/TRACE_LAB.md") for url in page.projects["algorithm-index"]))
        adoptions = [key for key, links in page.projects.items()
                     if any(url.endswith("/ADOPTION.md") for url in links)]
        self.assertEqual(len(adoptions), 15)
        self.assertCountEqual(adoptions, directory.ADOPTIONS)

    def test_lessons_and_studies_are_project_specific(self):
        page = self.pages["/directory/"]
        paths = {
            "computer-architecture-index": "research/cache_example/lesson.md",
            "computing-concept-index": "docs/operations.md",
            "data-model-index": "research/gbfs-station-identity-findings.md",
            "engineering-practice-index": "research/swe-052/findings.md",
            "failure-index": "examples/attempt.md",
            "instructional-method-index": "research/practice_example/lesson.md",
            "integration-index": "research/local-exchange.md",
            "interaction-pattern-index": "research/save_example/lesson.md",
            "observation-index": "research/response_example/lesson.md",
            "workflow-index": "research/README.md",
        }
        for repo, path in paths.items():
            with self.subTest(repo=repo):
                links = page.projects[repo]
                prefix = re.escape(f"{directory.ORG}/{repo}/blob/")
                matches = [link for link in links if re.fullmatch(prefix + r"[0-9a-f]{40}/" + re.escape(path), link)]
                self.assertEqual(len(matches), 1)
                self.assertEqual(page.links.count(matches[0]), 1)

    def test_replay_links_use_the_reviewed_edition(self):
        page = self.pages["/directory/"]
        exercises = {
            "algorithm-index": "7adf5e89cd5fc7e73f9798d095d1e8ad44ce8dbb/research/dfs-frames.md",
            "capability-index": "17c1d2504c16b5e6078d8d5a280e96eec5f6b873/research/relation-contracts/README.md",
            "format-index": "30457a7c3a29099d0d3bdcd362793de505de715c/README.md",
            "platform-index": "a0ce9379a572382aa6ad43ec822988edee1cf9cc/docs/operations.md",
            "runtime-index": "6f6703816fe46fdd2c8d900b2613152c135702f1/research/build-profile/README.md",
            "software-atlas": "d3a8d93e4683eefe503f99f94eb254b75cc16cc8/examples/correction/README.md",
            "specification-index": "5932fcf09b9cf8f3c81e1e80e4727df1483133ba/README.md",
            "task-index": "8f86a7b9111d10138da4b0b1ce0c285843858295/examples/README.md",
        }
        for repo, suffix in exercises.items():
            with self.subTest(repo=repo):
                url = f"{directory.ORG}/{repo}/blob/{suffix}"
                self.assertIn(url, page.projects[repo])
                self.assertEqual(page.links.count(url), 1)

    def test_first_run_checkout_and_shells(self):
        page = self.pages["/try/"]
        self.assertIn("/try/", self.pages["/"].links)
        self.assertIn("/try/", self.pages["/directory/"].projects["commons-engine"])
        base = f"{directory.ORG}/commons-engine"
        for path in ("README.md", "examples/observatories.json"):
            self.assertIn(f"{base}/blob/{ENGINE}/{path}", page.links)
        code = dict(re.findall(r'<pre><code id="(\w+)">(.*?)</code></pre>', page.source, re.S))
        self.assertEqual(code["checkout"].splitlines(), [
            f"git clone --no-checkout {base}.git commons-engine-example",
            "cd commons-engine-example", f"git checkout --detach {ENGINE}", "git rev-parse HEAD",
        ])
        cli = ["python", "-m", "commons_engine", "examples/observatories.json", "eligible", "--input"]
        posix = shlex.split(code["posix"])
        self.assertEqual(posix[:-1], cli)
        self.assertEqual(json.loads(posix[-1]), {"id": "w", "minimum": 300})
        self.assertEqual(code["powershell"], f"'{posix[-1]}' | {' '.join(cli)} -")

    def test_example_preserves_status_as_well_as_value(self):
        page = self.pages["/try/"]
        self.assertIn("Python 3.11 or later", page.source)
        self.assertIn("Commons Engine 1.2.0", page.source)
        self.assertIn("no approval for real decisions", page.source)
        rows = re.findall(r'<th scope="row">([^<]+)</th><td><code>(\w+)</code></td>'
                          r'<td><code>(\w+)</code></td>', page.source)
        self.assertEqual(rows, [("West, 300", "true", "unqualified"),
                                ("West, 301", "false", "unqualified"),
                                ("East, 300", "null", "unresolved")])

    def test_wheel_instructions_and_navigation(self):
        page = self.pages["/try/"]
        self.assertIn("/try/#install", self.pages["/"].links)
        self.assertIn("/try/#install", self.pages["/directory/"].projects["commons-engine"])
        self.assertIn("#install", page.links)
        self.assertIn("#get-source", page.links)
        self.assertIn("An earlier approval cannot cover 1.2.1", page.source)
        base = f"{directory.ORG}/commons-engine"
        self.assertIn(f"{base}/releases/tag/v1.2.1", page.links)
        pin = "470fb88751e9dc857f0b447f59bbc6a450b6377a"
        self.assertIn(f"<code>{pin}</code>", page.source)
        self.assertIn(f"{base}/blob/{pin}/releases/1.2.1/README.md",
                      self.pages["/directory/"].projects["commons-engine"])
        for path in ("releases/1.2.1/SHA256SUMS", "releases/1.2.1/README.md",
                     "README.md#run-the-installed-examples-offline"):
            self.assertIn(f"{base}/blob/{pin}/{path}", page.links)
        wheel = "software_commons_engine-1.2.1-py3-none-any.whl"
        digest = "23348dcad9fa1f8ce1faef6c4f9ee45b66bfba6e9c6c187ba6f30594338b65b1"
        code = dict(re.findall(r'<pre><code id="(\w+)">(.*?)</code></pre>', page.source, re.S))
        self.assertEqual(shlex.split(code["verify"]), [
            "python", "-I", "-c",
            f"import sys; from hashlib import sha256; from pathlib import Path; w = Path('{wheel}'); "
            f"print('Verified') if sha256(w.read_bytes()).hexdigest() == '{digest}' "
            "else sys.exit('Digest mismatch')",
        ])
        self.assertEqual(code["installwheel"].splitlines(), [
            f"python -I -m pip install --no-index --no-deps ./{wheel}",
            "python -I -m commons_engine --version",
        ])

    def test_engine_and_adapter_pins(self):
        page = self.pages["/directory/"]
        self.assertIn(f"{directory.ORG}/commons-engine/blob/f78724c304f74891230c23a2dd97065633d2f528/README.md",
                      page.projects["commons-engine"])
        self.assertIn(f"{directory.ORG}/software-atlas/blob/80c9c577e999411700209c6bd0df2f4d3053d3a4/GUIDE.md",
                      page.projects["software-atlas"])
        self.assertIn(f"{directory.ORG}/format-index/blob/9aedea57f5db204525d48827043c316f2c6c55d3/README.md",
                      page.projects["format-index"])
        self.assertIn("Adapter 1.1.2 candidate", page.source)
        self.assertIn("offline client requires Commons Engine 1.1.1", page.source)

    def test_governance_edition_and_consumer_guides(self):
        page = self.pages["/directory/"]
        self.assertIn(f"{directory.ORG}/.github/releases/tag/governance-2026.12.31",
                      page.projects["standards"])
        self.assertIn("Adapter 1.1.3 records the CSV field size limit", page.source)
        for project, document in (
            ("standards", "docs/workflow-inventory/README.md"),
            ("computing-concept-index", "docs/history.md"),
            ("context-index", "docs/release.md"),
            ("task-index", "examples/README.md"),
        ):
            with self.subTest(project=project):
                self.assertTrue(any(url.endswith("/" + document)
                                    for url in page.projects[project]))
        for name in ("data-model-index", "specification-index", "software-atlas"):
            with self.subTest(project=name):
                self.assertTrue(any(path == "README.md" for _, path, _ in directory.LATER_WORK[name]))

    def test_condition_links_use_the_reviewed_guide_revision(self):
        page = self.pages["/directory/"]
        docs = f"{directory.ORG}/.github/blob/{directory.REGISTER_REVISION}/docs"
        self.assertIn(f"{docs}/check-bindings.md", page.projects["standards"])
        conditions = [a["href"] for a in page.elements("a")
                      if a["href"].endswith("/DEPENDENCY_ARCHITECTURE.md#register")]
        self.assertEqual(conditions, [f"{docs}/DEPENDENCY_ARCHITECTURE.md#register"] * 21)
        self.assertIn(f"{directory.DOCS}/DOMAIN_CATALOG.md", page.links)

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
