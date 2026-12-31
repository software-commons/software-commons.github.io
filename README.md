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
Keep the catalogue in the organization repository. Verify the directory and example links with Enter.

## Maintain the first example

The [first-run guide](site/try/index.html) uses a synthetic station and the
Commons Engine 1.2.0 source at
[`b355a05503c26869b1909bf85651a12dc406533e`](https://github.com/software-commons/commons-engine/blob/b355a05503c26869b1909bf85651a12dc406533e/README.md).
The page explains how to get that revision. For offline checks use a clean
local checkout at the same revision. Verify `git rev-parse HEAD` in the engine
checkout before testing the commands.

Run the shell examples there with Python 3.11 or later. Compare the value
and status against all three rows, including the missing altitude. Keep the
source links, checkout command, version and expected results in sync with
`tests/test_site.py`. The offline site tests check the instructions and
table without running external code. Replay the engine separately on any
change to this example. Other projects may require different reader pins.

## Maintain the wheel instructions

The [1.2.2 installation section](site/try/index.html#install) is separate
from the 1.2.0 exercise. Before deploying it, confirm that the public
[`v1.2.2` release](https://github.com/software-commons/commons-engine/releases/tag/v1.2.2)
points to the intended protected commit. Compare the tagged tree with the
[pinned source](https://github.com/software-commons/commons-engine/tree/a46d472716d81fcac2eb318aaf10384d8b60cb9f).
Match the downloaded wheel, release checksum, source `releases/1.2.2/SHA256SUMS`
and guide digest. Stop on any mismatch. Check the commands in a clean
environment outside the checkout, including failure on a modified copy.
The site tests check instructions offline. They cannot verify publication.

Retain the 1.2.0 source for the station exercise and the pinned Atlas guide.
Keep the directory’s historical snapshot and development reader distinct
from the installation link. Each project sets its own reader requirements.

## Refresh the directory

The [project directory](site/directory/index.html) is a static view of the
organization's domain catalogue and dependency register. Expand a project
to read its scope, follow its inputs and open its current guide or release
history. The stage and reviewed snapshot describe the catalogue revision.
Release history can be empty. An available file alone cannot establish
publication approval or permission to redistribute it.

Use Python 3.11 or later and Git for maintenance. With a sibling
`software-commons/.github` checkout named `.github`, run the following
commands from the site repository.

```sh
python -B tools/directory.py
python -B -m unittest discover -s tests -v
```

For another checkout location add `--architecture PATH` to the first
command. The renderer reads two protected Git revisions from
`tools/directory.py`. The catalogue stays at the dated review in
`REVISION`. The input rows, condition links and dependency guide use
`REGISTER_REVISION`. The corrected guide identifies the triggering
claim in column five. The earlier register remains available for replay
with the original decisions. To change either pin, check that the two
registers still agree. Reconcile project names, counts, reviewed
versions, cross-project inputs, the review date in `tools/directory.html`
and the home page count. Check each extra link in `LATER_WORK` against
its exact project commit and file. Keep subsequent work separate from
the reviewed stage and remove links superseded by the new catalogue.
Update the revision and regenerate with
`python -B tools/directory.py --write`. Inspect the diff and repeat both
checks. Publish the checked-in HTML through the existing Pages workflow.
No build tools or sibling repositories are required to serve it.

## Checks and publication

1. Tab through the skip link, navigation and content on `/`, `/directory/`
   and `/try/`. Follow the catalogue and example links with Enter. Test
   the section links after a reload.
2. Check a narrow phone and a desktop viewport for overflow, visible
   focus, command wrapping and table readability. Verify the emblem,
   illustration, repository links, canonical URLs, `robots.txt` and `sitemap.xml`.
3. Merge the reviewed pull request into `main`. Keep **Settings → Pages → Source**
   set to **GitHub Actions** and HTTPS enforced. The
   [workflow](.github/workflows/pages.yml) checks and uploads only `site/`,
   then publishes it through the `github-pages` environment. You can also
   dispatch it manually from `main`.
4. Confirm the [deployment](https://github.com/software-commons/software-commons.github.io/actions/workflows/pages.yml)
   succeeded and verify the public URL in a fresh browser. To undo a change,
   submit a revert through the same review process.

## License and attribution

For authorized original contributions, [Apache-2.0](LICENSE) covers code and tests. [CC BY 4.0](LICENSE-DATA) covers data and documentation. Credit Software Commons Organization Site contributors and retain individual credits. See [NOTICE](NOTICE) for attribution, exclusions and upstream terms. Existing grants and specific notices remain in effect.
