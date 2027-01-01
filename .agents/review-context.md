# Review context

What the shared skills `self-review` and `minimalism` (`~/.agents/skills/`) need to know about this
repository. The process is in the skills, the facts are here. What counts as a defect is in
`REVIEW.md`, the checks to run are in `AGENTS.md`, «Definition of done».

## Generated and copied files

`package-lock.json`.

## Checks for a review

- The QML suite needs the Qt6 runner: `command -v /usr/lib/qt6/bin/qmltestrunner`. Empty means «не
  измерялось»: don't substitute plain `qmltestrunner`, it may be the Qt5 one, and don't install packages.
- CI runs Python → Jest → QML in one job and stops at the first red step: the suites after it are
  *skipped*, not passed.
- There is no linter and no `qmllint` gate.
- UI behaviour is checked by hand with `plasmoidviewer -a ./package`; not opened means «не измерялось».
  Never run `install.sh` for a review: it changes the user's installed widget.

## Coverage

Nothing here measures it, so judge by reading the cases against the branches.
- Jest loads the `.js` files as text through `new Function` and never instruments them: `--coverage`
  reports `All files | 0`. That is unmeasured.
- Python needs the `coverage` package, which is not a dependency. Don't install it.
- No suite loads the `.qml` files of the widget.

## Copy of the tree

`node_modules` is linked, not copied; run this from the repository root:

```bash
cp -r package tests package.json install.sh <copy>/
```
```bash
ln -s "$PWD/node_modules" <copy>/node_modules
```
Then, from `<copy>`, each as its own call:
```bash
python3 -m unittest discover tests/python
```
```bash
npm test
```
Never `npm install` or `npm ci` in the copy: the link leads to the real `node_modules`. `install.sh` is
there for `test_package.py`, which runs it against a stand-in `kpackagetool6`, `kquitapp6` and `kstart`.

## Areas

The UI (`package/contents/ui/`); fetch and formatting with their tests (`package/contents/code/`,
`tests/`); settings and packaging (`package/contents/config/`, `package/metadata.json`); tooling
(`install.sh`, `Makefile`, `.github/workflows/`); docs (`AGENTS.md`, `README.md`, `CHANGELOG.md`);
`.agents/` and `.claude/`.

## Guards

- `_fetching` in `doFetch` (`main.qml`): a second fetch while one is in flight is dropped, and only
  `onNewData` clears it.
- `nextPollInterval` (`timeUtils.js`): only `http_429` doubles the interval, up to 30 minutes; other errors
  keep it, data or `no_data` return it to 5 minutes.
- `compactLimit`, `session`, `weekly`: `null` hides a ring; a missing window is not 0%.
- `TIMEOUT` in `fetch_usage.py`: a stalled `codex app-server` is killed.
- The `package.json` check in `fetch_usage()`: an installed widget ignores `CODEX_USAGE_MOCK`.

## Tests

The `tests` skill has the policy: which file gets which suite, and a case in both engines where Qt and
Node differ.

## Code

- The contract is the stdout of `fetch_usage.py` (shape in `AGENTS.md`, «Data flow») and the settings keys
  of `main.xml`.
- Credits and extra usage are out of scope by decision: code for them is a candidate cut.

## Not a cut

The bare read of `root._tick` (the dependency that refreshes time labels), `.pragma library`, a case in
both the Jest and the QML suite, `i18n(...)`.

## Lenses

### QML (`package/contents/ui/`)

- **Bindings, not assignments.** A property assigned imperatively (`x = …` in a handler) loses its
  binding forever; a later change to its inputs no longer updates it. Look for a handler that
  overwrites something declared as a binding.
- **The `_tick` dependency.** Time labels re-evaluate each minute only because their functions read
  `root._tick` (`computeResetIn5h`, `computeResetIn7d`, `_rateLimitRetry` in `main.qml`). A new
  time-dependent label without that read freezes at its first value; the IDE warning about the bare read
  is the mechanism, not a bug.
- **The fetch lifecycle.** `_fetching` is set in `doFetch` and cleared only in `onNewData`. A new
  early `return` in `onNewData` before `root._fetching = false`, or a source that never produces
  stdout, leaves the widget polling nothing forever. `disconnectSource` must stay on every path.
- **Error and empty states.** `statusText` maps known codes to messages and any other code to a general
  one. A new state needs a look at the tooltip, the rings (hidden without data), the status label and the
  compact representation, which shows the first visible limit, `!` on an error and `…` while loading.
- **Plasma 6 API.** `PlasmoidItem`, `plasmoid.configuration`, `org.kde.plasma.plasma5support` for the
  DataSource, `org.kde.kirigami` for theme and units. Plasma 5 idioms (`PlasmaCore.Theme`,
  `units.gridUnit`, an `Item` instead of `PlasmoidItem` as the root) fail to load under Plasma 6 — the
  IDE may not say so, only `plasmoidviewer` will.
- **Theme.** Colors through `ThemeAdapter` or `Kirigami.Theme`; check the change in both Follow System
  Theme and Custom Colors, and in a light and a dark Plasma theme. A color that is fine on dark is
  often invisible on light.
- **Sizes.** `Layout.minimumWidth/Height` on the root decide how the widget fits a desktop; on a panel
  the compact representation is used. A layout change is worth opening in `plasmoidviewer` at the
  minimum size, not only the preferred one.
- **IDE noise is not a finding.** "Unresolved function i18n()", `connectSource`, `disconnectSource`,
  `Qt.resolvedUrl` — Plasma globals the IDE doesn't model.

### `fetch_usage.py`

- **Stdlib only, system Python.** It runs as `python3 '<path>'` under the user's interpreter. Syntax
  that needs a newer Python than the distros Plasma 6 ships on (`Path | None` already needs 3.10) is a
  compatibility question worth naming.
- **One JSON object on stdout, always.** `main.qml` parses stdout as a whole; a stray `print`, a
  warning written to stdout instead of stderr, or a traceback on an unhandled path turns into
  "parse error" in the widget. Every new path ends in exactly one `print(json.dumps(...))`.
- **Error strings are an API.** `main.qml` switches on them and `nextPollInterval` backs off on `http_429`.
  Only the fixed codes of `UsageError` and `rpc_error` leave the script, never the text of a reply.
- **The mock is development-only.** `CODEX_USAGE_MOCK` works only when `package/` sits next to the
  project's `package.json`. A change that widens that condition ships fake data to users.
- **No credentials.** The script speaks to `codex app-server` over stdio and never reads
  `~/.codex/auth.json`. A branch that does reverses a decision documented in `AGENTS.md`.

### `timeUtils.js`

- **Two engines.** The same file runs in Qt's JS engine (the widget, `tests/qml/`) and in Node
  (`tests/js/`). `toLocaleDateString(locale, "MMM d")` is Qt's signature; Node ignores the format and
  the Jest tests accept either shape. Locale- and format-dependent behaviour is proven only by the QML
  test — and that one runs only where the Qt6 runner exists.
- **`now` as a parameter.** `formatTimeLeft(iso, now)` takes the current time so tests can pin it;
  `formatResetTime` reads `new Date()` itself. A new function that reads the clock internally is
  harder to test than it needs to be.
- **Text is not translated.** `"now"`, `"min"`, `"d"`, `"h"` are literals outside `i18n`. A branch
  adding words here is adding untranslatable text.

### Settings (`package/contents/config/`, config pages)

- **The triangle.** `<entry>` in `main.xml`, `cfg_<key>` on the page, `plasmoid.configuration.<key>`
  in the UI. `REVIEW.md` has the check that they move together; the judgment left here is whether the
  default is right for existing users who never opened the settings.
- **Renames are migrations.** There is no migration hook — a renamed key or enum value is a setting
  every upgraded user loses. Prefer keeping the old name, or reading both.
- **Pages.** `configGeneral.qml` builds each ring's section from `RingConfigSection.qml`; a new ring
  setting that bypasses the shared component is a second way to do the same thing.

### Packaging and release

- **`install.sh`** stages a reinstall on the same filesystem and puts the previous build back when a step
  fails. A change there keeps that path, stays within this package ID, and still bails out cleanly when
  `kpackagetool6` is missing. `tests/python/test_package.py` covers install, reinstall and removal.
- **Version.** `Version` in `package/metadata.json`, the CHANGELOG heading, and the `.plasmoid` file
  name in `build/` should agree for a release. The archive itself is gitignored, so nothing in the
  diff proves it was rebuilt.
- **CHANGELOG** is user-facing: written for someone deciding whether to upgrade, not a commit log.

### Tests

- **The test asserts something.** A Python test that patches `print` and never checks its argument,
  or a Jest test whose regex accepts any output (`/Apr/.test(result) || result.includes('4/20')` is
  already permissive), passes while the behaviour is wrong. Name those false greens.
- **Patching the right name.** Patch what the module uses: `fetch_usage.read_limits`,
  `fetch_usage.subprocess.Popen`. A test that reaches the real `codex` is a finding.
- **The mock in tests.** `CODEX_USAGE_MOCK` left in the environment makes `main()` return the mock: a new
  test class clears it.

### CI (`.github/workflows/tests.yml`)

- **Order hides results.** Python → Jest → Qt6 QML, one job, sequential. A red step skips the ones
  after it; "CI failed" never means "everything after failed too".
- **Pinned environment.** The QML step depends on Ubuntu package names and on
  `/usr/lib/qt6/bin/qmltestrunner`; a runner image change breaks it with no code change. A branch that
  touches only the workflow deserves a look at its own CI run, not at the diff.
