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
ORG = "https://github.com/software-commons"
DOCS = f"{ORG}/.github/blob/{REVISION}/docs"
PROJECTS = {
    ".github": "Organization standards",
    "software-commons.github.io": "Software Commons website",
    "software-atlas": "Software Atlas",
    "commons-engine": "Commons Engine",
    "license-tools": "License Tools",
}
# Separately checked material after the catalogue snapshot. Never change a
# historical stage to accommodate later work in a project's source tree.
LATER_WORK = {
    "algorithm-index": ("d43a5aa8868a519a04fd5e1fa9917cefe59361e7", "research/sorting.md",
                        "Sorting research"),
    "protocol-index": ("633d63077f248300f9b7ad0d10e46ce8cbc8c4da", "README.md",
                       "Invoice exchange candidate"),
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


def read(register, path):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(register), "show", f"{REVISION}:docs/{path}.md"]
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
    lines.append(f'<p><a href="{DOCS}/DEPENDENCY_ARCHITECTURE.md#register">Check the conditions for each input</a></p>')
    return "\n".join(lines)


def entry(p, projects):
    repo = f"{ORG}/{p.repo}"
    channel = "tags" if p.repo == ".github" else "releases"
    label = "Version tags" if channel == "tags" else "Release history"
    title = escape(p.name)
    extra = ""
    if p.repo in LATER_WORK:
        revision, path, text = LATER_WORK[p.repo]
        extra = (f'\n                <p>Later work · '
                 f'<a href="{repo}/blob/{revision}/{path}">{escape(text)}</a></p>')
    elif p.repo == "commons-engine":
        extra = '\n                <p><a href="/try/">Run the local example</a></p>'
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
    projects = catalogue(read(args.architecture, "DOMAIN_CATALOG"), read(args.architecture, "DEPENDENCY_ARCHITECTURE"))
    page = render(projects)
    if args.write:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(page, encoding="utf-8", newline="\n")
    elif OUTPUT.read_text(encoding="utf-8") != page:
        cli.error("directory differs from the pinned registers. Review and rerun with --write")
    print(f"Checked {len(projects)} projects and {sum(len(p.inputs) for p in projects.values())} input relationships")


if __name__ == "__main__":
    main()
