# Software Commons

[software-commons.github.io](https://software-commons.github.io/) is the public landing page
for [Software Commons](https://github.com/software-commons).

## Local development

Serve the static directory from the repository root with Python 3.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open <http://127.0.0.1:8000/>. Edit `site/index.html` and `site/site.css`,
then refresh. Paths start at the host root. The site uses system fonts,
requires no JavaScript and has no package install or build step.

The [official GitHub avatar](https://avatars.githubusercontent.com/u/360064552?v=4)
is stored unchanged as `site/emblem.png`. The decorative illustration is
`site/chart.svg`. Keep essential information in the HTML.

Check the [Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md) and current project documentation before changing featured examples.
Keep the catalogue in the organization repository. Verify the directory link with Enter.

## Refresh the directory

The [project directory](site/directory/index.html) is a static view of the
organization's domain catalogue and dependency register. Expand a project
to read its scope, follow its inputs and open its current guide or release
page. A review snapshot describes the project at that revision. An empty
release page supplies no approved download.

Use Python 3.11 or later and Git for maintenance. With a sibling
`software-commons/.github` checkout named `.github`, run the following
commands from the site repository.

```sh
python -B tools/directory.py
python -B -m unittest discover -s tests -v
```

For another checkout location add `--architecture PATH` to the first
command. The renderer reads Git objects from the exact revision in
`tools/directory.py`. To adopt a newer review, check both registers at
the new protected revision. Reconcile project names, counts, reviewed
versions, cross-project inputs, the review date in `tools/directory.html`
and the home page count. Update the revision and regenerate with
`python -B tools/directory.py --write`. Inspect the diff and repeat both
checks. Publish the checked-in HTML through the existing Pages workflow.
No build tools or sibling repositories are required to serve it.

## Checks and publication

1. Tab through the skip link, navigation and content. Test the section
   links after a reload and follow the catalogue link with Enter.
2. Check a narrow phone and a desktop viewport for overflow and visible
   focus. Verify the emblem, illustration, repository links, canonical URL,
   `robots.txt` and `sitemap.xml`.
3. Merge the reviewed pull request into `main`. Keep **Settings → Pages → Source**
   set to **GitHub Actions** and HTTPS enforced. The
   [workflow](.github/workflows/pages.yml) checks and uploads only `site/`,
   then publishes it through the `github-pages` environment. You can also
   dispatch it manually from `main`.
4. Confirm the [deployment](https://github.com/software-commons/software-commons.github.io/actions/workflows/pages.yml)
   succeeded and verify the public URL in a fresh browser. To undo a change,
   submit a revert through the same review process.
