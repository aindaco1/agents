# Open Design reference catalog

The offline checkout uses upstream release `open-design-v0.27.3`, commit
`2fadcd53cdd628e4e5f771f31a7298c15a288658`. The two runtimes share one
reference library. Its templates and their own `SKILL.md` files are read on
demand. The roster entry point is `open-design-studio`.

To install the catalog on another machine with Git, use a new destination.
The checkout includes the design systems, templates, craft guidance, and two
upstream workflows for writing briefs and reference-based design specifications.

```sh
library="$HOME/.local/share/open-design/open-design-v0.27.3"
revision=2fadcd53cdd628e4e5f771f31a7298c15a288658
mkdir -p "$(dirname "$library")" &&
  git clone --depth 1 --filter=blob:none --no-checkout --branch open-design-v0.27.3 \
    https://github.com/nexu-io/open-design.git "$library" &&
  test "$(git -C "$library" rev-parse HEAD)" = "$revision" &&
  git -C "$library" sparse-checkout set design-systems design-templates craft \
    skills/design-brief skills/reference-design-contract &&
  git -C "$library" checkout --detach "$revision"
```

Set `OPEN_DESIGN_DIR` to use a different local checkout. For reproducible
handoffs, record its actual commit with `git -C "$OPEN_DESIGN_DIR" rev-parse HEAD`.
On a machine without a checkout, read the same files at the pinned revision.

| Design task | Starting point |
|---|---|
| Turn references into a visual specification | [Reference design contract](https://github.com/nexu-io/open-design/tree/2fadcd53cdd628e4e5f771f31a7298c15a288658/skills/reference-design-contract) |
| Choose a system or author a compatible package | [Systems catalog](https://github.com/nexu-io/open-design/tree/2fadcd53cdd628e4e5f771f31a7298c15a288658/design-systems) and [package contract](https://github.com/nexu-io/open-design/blob/2fadcd53cdd628e4e5f771f31a7298c15a288658/docs/design-systems.md) |
| Select a template and locate its seed or example | [Templates catalog](https://github.com/nexu-io/open-design/tree/2fadcd53cdd628e4e5f771f31a7298c15a288658/design-templates) |
| Review state coverage, typography or motion | [Craft guidance](https://github.com/nexu-io/open-design/tree/2fadcd53cdd628e4e5f771f31a7298c15a288658/craft) |

For example, an operating review can pair `simple-deck` with an existing
project system. Read `design-templates/simple-deck/assets/template.html` and
`references/layouts.md` inside that template. Adapt a working copy, map its
theme variables to the project's tokens, remove sample figures, and verify
slide navigation and the actual export. A `wireframe-mobile-flow` task instead
starts from the template's instructions and example, with annotations for
the changes between screens.

The repository carries an Apache 2.0 license. Individual resources can credit
other sources. Consult the selected package's notices, provenance and asset
terms when reusing material. [Upstream license](https://github.com/nexu-io/open-design/blob/2fadcd53cdd628e4e5f771f31a7298c15a288658/LICENSE)
