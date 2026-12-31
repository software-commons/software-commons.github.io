"""Render the static project directory from the organization's reviewed registers."""

import argparse
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "site/directory/index.html"
REVISION = "6f4a00c43d0fa31469294469ce9df0bf785f534f"
REGISTER_REVISION = "5b3df0fffab317e1caae7eb3bbb731d7b2110079"
ORG = "https://github.com/software-commons"
DOCS = f"{ORG}/.github/blob/{REVISION}/docs"
REGISTER = f"{ORG}/.github/blob/{REGISTER_REVISION}/docs/DEPENDENCY_ARCHITECTURE.md"
PROJECTS = {
    ".github": "Organization standards",
    "software-commons.github.io": "Software Commons website",
    "software-atlas": "Software Atlas",
    "commons-engine": "Commons Engine",
    "license-tools": "License Tools",
}
# Separately checked material after the catalogue snapshot. Never change a
# historical stage to accommodate later work in a project's source tree.
ADOPTIONS = {
    "capability-index": "24b5951b771ecb27f05228a66086fc325e1b9475",
    "computer-architecture-index": "2e8c380b7027578b164a970f9c23cb425667c70d",
    "data-model-index": "adf8b50465b81ddf719f11eb7a128976f1fff50f",
    "engineering-practice-index": "e16b686dcfa70a92b7b1e5dc61bc02913992b5a7",
    "failure-index": "c46a7b5552b8d86b1202574853779b0e25f8e0ae",
    "instructional-method-index": "b6ed71cd7e981bb548083be50447821744a02cff",
    "integration-index": "a3bad6574db20e1f0953996435624682706aec35",
    "interaction-pattern-index": "d02f9fd23985fac8225991ff9f7eb62f98d27a62",
    "observation-index": "dfa4b019e1a58d40348eb84d918f6450cf62ae7e",
    "runtime-index": "5f15459afb9e5059e3b03519f1a58fea1d810696",
    "software-design-index": "cf0808d0bfffd089d119e3961f37ffe1616cc432",
    "software-index": "8085216bc4300142438ac5a3fd8ff00eacc547d3",
    "software-interface-index": "8e689b1d0ff392cf1b269d352e451df81a126569",
    "workflow-index": "fc844ad60e7233ded2dfc0a9926ef0a25621406c",
    "workload-index": "a47e9df4e3280738d92c3bb92a72411328ad5e4b",
}
LATER_WORK = {
    **{repo: ((revision, "ADOPTION.md", "Synthetic examples and checks"),)
       for repo, revision in ADOPTIONS.items()},
    "capability-index": (
        (ADOPTIONS["capability-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("17c1d2504c16b5e6078d8d5a280e96eec5f6b873", "research/relation-contracts/README.md", "Compare direct links and prerequisite order"),
    ),
    "computer-architecture-index": (
        (ADOPTIONS["computer-architecture-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("d6ba18830dcd158081e6247357b7090b7a720aaf", "research/cache_example/lesson.md", "Explain a cache miss"),
    ),
    "data-model-index": (
        (ADOPTIONS["data-model-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("578950e6a5f9a01e71c3a232334cc9680108e7bd", "research/gbfs-station-identity-findings.md", "Trace station IDs across two GBFS editions"),
        ("70031e5ca1723fe0bd21fb5a08de380c1b6f13dc", "README.md", "Check keys and missing values"),
    ),
    "engineering-practice-index": (
        (ADOPTIONS["engineering-practice-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("1623ff2379b25bf81769e8a41419ec330d5f4934", "research/swe-052/findings.md", "Compare two editions of SWE-052"),
    ),
    "failure-index": (
        (ADOPTIONS["failure-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("eb88d7a930c46a16126fe185f5ebcc8bfec6efd6", "examples/attempt.md", "Follow a write after a timeout"),
        ("f0fce2310bb6da5787077ff1cc15199c3ce8d06b", "examples/README.md", "Test a replay interval"),
    ),
    "instructional-method-index": (
        (ADOPTIONS["instructional-method-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("fb909fe63490972fcc4cc0ee8f87dd4c2d6a21e1", "research/practice_example/lesson.md", "Practice a changed command"),
    ),
    "integration-index": (
        (ADOPTIONS["integration-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("88e49a0719fae077de123c9edba2684e3df991ff", "research/local-exchange.md", "Check identifiers after an interrupted write"),
    ),
    "interaction-pattern-index": (
        (ADOPTIONS["interaction-pattern-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("c18c2ddcf43a1ab119bdcbef2c623f618177fb1f", "research/save_example/lesson.md", "Identify which draft was saved"),
    ),
    "observation-index": (
        (ADOPTIONS["observation-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("b7d8730bd0d68fbc36e87852f2da14dfa4d80b3e", "research/response_example/lesson.md", "Compare survey response groups"),
    ),
    "runtime-index": (
        (ADOPTIONS["runtime-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("6f6703816fe46fdd2c8d900b2613152c135702f1", "research/build-profile/README.md", "Compare two builds on the same day"),
        ("84ff3d89cc2dc4d8d3615253ae527e407b0c2de0", "research/m1/README.md", "Check two editions of the Python manual"),
    ),
    "software-design-index": (
        (ADOPTIONS["software-design-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("5811ffd790fe7885b378cfb176a164f4450b372e", "README.md", "Compare retry and write roles"),
    ),
    "software-index": (
        (ADOPTIONS["software-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("a1d1201a3c91840f92273b2779250090ca6e2e96", "research/offer-window/RESEARCH_TASK.md", "Explore an invented deployment window"),
    ),
    "software-interface-index": (
        (ADOPTIONS["software-interface-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("6441c7f6408d78853295bf42509f38753e4a691d", "research/mentions.md", "Distinguish change log references"),
    ),
    "workflow-index": (
        (ADOPTIONS["workflow-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("c5066e6e8c8f5d1252840010a44f6d628b3a1adb", "research/README.md", "Replay an interrupted handoff"),
        ("8d5ed36936bfdabe7ab5ef4dbd1e569a352ac71a", "examples/README.md", "Test handoff and completion"),
    ),
    "workload-index": (
        (ADOPTIONS["workload-index"], "ADOPTION.md", "Synthetic examples and checks"),
        ("0ee6ca7788982a3b21b8d597616105020aff1203", "research/design-2/README.md", "Inspect the proposed peak study"),
    ),
    "algorithm-index": (
        ("7adf5e89cd5fc7e73f9798d095d1e8ad44ce8dbb", "research/dfs-frames.md", "Compare discovery trees with identical visit orders"),
        ("d43a5aa8868a519a04fd5e1fa9917cefe59361e7", "research/sorting.md", "Sorting research"),
        ("cf76f033be41490b5d5f2bf330affa6b43ccc022", "OFFLINE.md", "Offline research kit"),
        ("71d661245c623a192db224d6f2ea4e19ed586d96", "TRACE_LAB.md", "Trace experiments"),
    ),
    "protocol-index": (
        ("5f364767c6a60536b3abc3dc25353fe47fa29a14", "docs/offline.md", "Compare links with adapter candidate 1.3.1"),
        ("633d63077f248300f9b7ad0d10e46ce8cbc8c4da", "README.md", "Invoice exchange candidate"),
        ("0edece2281f1da18f424f93fb460f6070a34f684", "docs/offline.md", "Offline replay guide"),
    ),
    "computing-concept-index": (
        ("fd6393d79a8ff274525557867b6099b34fd67387", "docs/operations.md", "Distinguish specialization from contrast"),
        ("e1c596d6a88b2372d7d5b716bff72aa7496a475e", "docs/history.md", "Replay identity history"),
        ("fc90bbf2762b5feaf759593e6b530878a7dfe2e8", "tools/read.py", "Name and sense lookup"),
    ),
    "format-index": (
        ("30457a7c3a29099d0d3bdcd362793de505de715c", "README.md", "Explain why a search omitted a profile"),
        ("c6558cb476336269965094e3a5085064b5c4d40b", "docs/mappings.md", "Adapter 1.1.3 and CSV replay"),
        ("6cfce75d0b046721db0375e5a1a38886be4b8e02", "docs/mappings.md", "Adapter 1.1.1 and replay"),
        ("9aedea57f5db204525d48827043c316f2c6c55d3", "README.md", "Adapter 1.1.2 candidate"),
    ),
    "task-index": (
        ("8f86a7b9111d10138da4b0b1ce0c285843858295", "examples/README.md", "Try an evidence hold on one attempt"),
        ("3fb8dc33598342045c9a138ddda56363c7616d0a", "examples/README.md", "Save a task attempt"),
    ),
    "specification-index": (
        ("5932fcf09b9cf8f3c81e1e80e4727df1483133ba", "README.md", "Trace the evidence behind a dated report"),
        ("f8500bb8f08c889cc49cdc36a2de58c9cf036d92", "README.md", "Look up a citation by date"),
    ),
    "context-index": (
        ("bbeec7f106ad9099354accc3734167537e883080", "docs/release.md", "Verify the candidate reader"),
    ),
    "platform-index": (
        ("a0ce9379a572382aa6ad43ec822988edee1cf9cc", "docs/operations.md", "Check when a support answer must be withheld"),
        ("ee186ef47f5a3ed83da7f6d655b146177be7444b", "docs/acceptance.md", "Consumer checks"),
    ),
    ".github": (
        ("fbb29b56fef12096d7030ff0f613f30acd3fed81", "docs/workflow-inventory/README.md", "Check 29 workflow configurations"),
        ("8e8063a44679bcb99b13ed9baf6e64e19577f041", "docs/inspect-index-adoption.md", "Adoption checks"),
        (REGISTER_REVISION, "docs/check-bindings.md", "Review conditional inputs"),
    ),
    "commons-engine": (
        ("1ce5057161a202c3eb79f4a95f3dba92b890a3c4", "docs/selector-order.md", "When a selector stays unresolved"),
        ("e93c1e30ceeb6f033ffcb64b1868219f3b52d3a4", "README.md", "Development reader 1.2.1-dev.1"),
        ("470fb88751e9dc857f0b447f59bbc6a450b6377a", "releases/1.2.1/README.md", "1.2.1 compatibility notes"),
    ),
    "license-tools": (
        ("d2a537e8c39a3055716ddc756a975709299099d9", "tests/test_knowledge.py", "Input validation tests"),
    ),
    "software-atlas": (
        ("d3a8d93e4683eefe503f99f94eb254b75cc16cc8", "examples/correction/README.md", "Recheck a scenario after a Task edition change"),
        ("d1024df93c1b3b369d51b49e9477787c1dbca627", "report.md", "Compare savings across tied leaders"),
        ("50f60f9ca83eaebc9f9d3e2b3123e2cb8029059a", "README.md", "Preference and cost example"),
        ("80c9c577e999411700209c6bd0df2f4d3053d3a4", "GUIDE.md", "Offline scenario guide"),
    ),
}


@dataclass
class Project:
    repo: str
    topic: str
    purpose: str
    stage: str
    reviewed: str
    exclusion: str
    inputs: dict = field(default_factory=dict)

    @property
    def name(self):
        if self.repo in PROJECTS:
            return PROJECTS[self.repo]
        return self.repo.replace("-", " ").title().replace(" And ", " and ")

    @property
    def anchor(self):
        return "standards" if self.repo == ".github" else self.repo


def read(register, path, revision):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(register), "show", f"{revision}:docs/{path}.md"]
    ).decode("utf-8")


def catalogue(text, dependencies):
    projects = {}
    topic = None
    for row in text.splitlines():
        if row.startswith("## "):
            topic = row[3:]
        if not row.startswith("| ["):
            continue
        link, purpose, _, stage, exclusion = [part.strip() for part in row.strip("|").split("|")]
        repo = link[1:].partition("]")[0]
        url = f"{ORG}/{repo}"
        status = re.fullmatch(r"\[([^]]+)\]\(" + re.escape(url) + r"/blob/([0-9a-f]{40})/README\.md\)", stage)
        if (not topic or repo in projects or not re.fullmatch(r"[.a-z0-9-]+", repo)
                or link != f"[{repo}]({url})" or not status
                or not (repo.endswith("-index") or repo in PROJECTS)):
            raise ValueError(f"Check the catalogue entry for {repo}")
        projects[repo] = Project(repo, topic, purpose, status[1], status[2], exclusion)

    # Review the population explicitly on each architecture update.
    if len(projects) != 34 or not PROJECTS.keys() <= projects.keys():
        raise ValueError("Expected 29 indexes and five supporting projects")
    names = {p.name.removesuffix(" Index"): p.repo for p in projects.values()}
    names["Atlas"] = "software-atlas"
    rows = dependencies.split("## Register\n", 1)[1].split("\n## ", 1)[0]
    count = 0
    for row in rows.splitlines():
        if not row.startswith("| ") or row.startswith(("| Owner |", "| ---")):
            continue
        owner, consumer, output, gate, condition, _ = [part.strip() for part in row.strip("|").split("|")]
        source, target = names[owner], projects[names[consumer]]
        if gate not in {"R", "C"} or source in target.inputs or not output or not condition:
            raise ValueError(f"Check the dependency from {owner} to {consumer}")
        target.inputs[source] = (output, gate, condition)
        count += 1
    if count != 102:
        raise ValueError("Review the dependency register before changing its coverage")
    return projects


def requirements(project, projects):
    def link(repo):
        p = projects[repo]
        return f'<a href="#{p.anchor}">{escape(p.name.removesuffix(" Index"))}</a>'

    if project.repo == "license-tools":
        return f'<p>Uses {link("license-index")} and {link("commons-engine")} for local interpretation.</p>'
    if project.repo == "license-index":
        return f'<p>The interpretation adapter uses {link("commons-engine")}.</p>'
    if not project.inputs:
        return '<p>No required peer index in the reviewed dependency register.</p>'
    groups = {}
    for owner, (output, gate, _) in project.inputs.items():
        groups.setdefault(output, {"R": [], "C": []})[gate].append(link(owner))
    lines = []
    for output, gates in groups.items():
        lines.append(f'<p>Inputs for <strong>{escape(output)}</strong></p>')
        for code, label in (("R", "Required"), ("C", "When relevant")):
            if gates[code]:
                lines.append(f'<p class="peers"><span>{label}</span> {" ".join(gates[code])}</p>')
    lines.append(f'<p><a href="{REGISTER}#register">Check the conditions for each input</a></p>')
    return "\n".join(lines)


def entry(p, projects):
    repo = f"{ORG}/{p.repo}"
    channel = "tags" if p.repo == ".github" else "releases"
    label = "Version tags" if channel == "tags" else "Release history"
    title = escape(p.name)
    later = []
    for revision, path, text in LATER_WORK.get(p.repo, ()):
        caption = escape(text)
        later.append(f'<a href="{repo}/blob/{revision}/{path}" '
                     f'aria-label="{caption} for {title}">{caption}</a>')
    extra = ""
    if later:
        extra = '\n                <p>Later work · ' + ' · '.join(later) + '</p>'
    if p.repo == ".github":
        extra += (f'\n                <p><a href="{repo}/releases/tag/governance-2026.12.31">Governance and workflows · 31 December 2026</a></p>')
    if p.repo == "commons-engine":
        extra += ('\n                <p><a href="/try/">Run the 1.2.0 example</a> · '
                  '<a href="/try/#install">Verify and install 1.2.1</a></p>')
    if p.repo == "format-index":
        extra += ('\n                <p>Adapter 1.1.3 records the CSV field size limit for replay. '
                  'It remains a candidate. The offline client requires Commons Engine 1.1.1.</p>')
    return f'''        <li id="{p.anchor}" tabindex="-1">
          <details>
            <summary>
              <span class="repo">{title}</span>
              <span class="purpose">{escape(p.purpose)}</span>
              <span class="stage"><small>At review</small> {escape(p.stage)}</span>
            </summary>
            <div class="project-info">
              <div>
                <p><a href="{repo}">{p.repo}</a></p>
                <p>Outside scope · {escape(p.exclusion)}</p>
                <p><a href="{repo}/blob/{p.reviewed}/README.md" aria-label="Reviewed snapshot of {title}">Reviewed snapshot</a></p>{extra}
              </div>
              <div>
                {requirements(p, projects).replace(chr(10), chr(10) + '                ')}
                <p class="destinations"><a href="{repo}/blob/main/README.md" aria-label="Current guide for {title}">Current guide</a>
                  <a href="{repo}/{channel}" aria-label="{label} for {title}">{label}</a></p>
              </div>
            </div>
          </details>
        </li>'''


def render(projects):
    groups = {}
    for p in projects.values():
        groups.setdefault(p.topic, []).append(p)
    navigation, sections = [], []
    for topic, members in groups.items():
        anchor = topic.lower().replace(" ", "-")
        title = escape(topic)
        navigation.append(f'          <a href="#{anchor}">{title} <span>{len(members)}</span></a>')
        items = "\n".join(entry(p, projects) for p in members)
        sections.append(f'''      <section id="{anchor}" aria-labelledby="{anchor}-title">
        <h2 id="{anchor}-title">{title}</h2>
        <ul>
{items}
        </ul>
        <a class="back" href="#topics">Back to topics ↑</a>
      </section>''')
    template = (ROOT / "tools/directory.html").read_text(encoding="utf-8")
    return (template.replace("{{topics}}", "\n".join(navigation))
            .replace("{{sections}}", "\n".join(sections)).replace("{{docs}}", DOCS))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--architecture", type=Path, default=ROOT.parent / ".github",
                     help="local checkout of software-commons/.github")
    cli.add_argument("--write", action="store_true", help="replace the generated page after review")
    args = cli.parse_args()
    projects = catalogue(
        read(args.architecture, "DOMAIN_CATALOG", REVISION),
        read(args.architecture, "DEPENDENCY_ARCHITECTURE", REGISTER_REVISION),
    )
    page = render(projects)
    if args.write:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(page, encoding="utf-8", newline="\n")
    elif OUTPUT.read_text(encoding="utf-8") != page:
        cli.error("directory differs from the pinned registers. Review and rerun with --write")
    print(f"Checked {len(projects)} projects and {sum(len(p.inputs) for p in projects.values())} input relationships")


if __name__ == "__main__":
    main()
