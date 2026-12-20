---
name: tests
description: >
  Write and run tests for this plasmoid. Use when asked to add tests, write test coverage, fix
  failing tests ("допиши тесты", "почему падает unittest", "почему красный CI", "покрой тестами",
  "qmltestrunner не запускается"), or when a change to timeUtils.js or fetch_usage.py needs tests
  per AGENTS.md.
---

# Tests

Check the current tree first. The Plasma layout, test suites, CI and code examples below
are reference patterns until implemented here. Apply only the relevant checks and
report unavailable checks separately.

Three suites, one per runtime, all in CI (`.github/workflows/tests.yml`):

| Suite | Runner | Tests | Covers |
| --- | --- | --- | --- |
| Python | `unittest` (stdlib) | `tests/python/test_fetch_usage.py` | `package/contents/code/fetch_usage.py` |
| JS | Jest (Node) | `tests/js/timeUtils.test.js`, `tests/js/usage.test.js` | `package/contents/code/timeUtils.js`, `package/contents/code/usage.js` |
| QML | Qt6 `qmltestrunner` | `tests/qml/tst_timeUtils.qml`, `tests/qml/tst_usage.qml` | both JS files again, in Qt's JS engine |

No suite loads `main.qml`, `RingGauge.qml`, the config pages or `ThemeAdapter.qml` — they import
Plasma modules that only exist inside a Plasma shell. Logic that needs a test belongs in
`timeUtils.js` (time formatting), `usage.js` (reading the API response) — pure functions, both
engines — or `fetch_usage.py`, not in QML.

## Commands

| Command | What it does |
| --- | --- |
| `python3 -m unittest discover tests/python` | all Python tests |
| `python3 -m unittest discover tests/python -k token` | Python tests whose name matches |
| `npm test` | all Jest tests (`jest`, from `package.json`) |
| `npx jest -t formatResetTime` | Jest tests whose name matches |
| `/usr/lib/qt6/bin/qmltestrunner -input tests/qml` | all QML tests (`tst_*.qml`), Qt6 runner, as in CI |
| `make test` | all three, but `make test-js` runs `npm install` first and `make test-qml` calls bare `qmltestrunner` |

`unittest` and Jest exit non-zero on a failure, a wrong path or zero collected tests (`unittest`
prints `NO TESTS RAN` and exits 5; Jest prints `No tests found` and exits 1), so a non-zero exit is
never "green with warnings". Run each suite as its own call: CI runs them in sequence and a red
Python step skips the JS and QML steps (they show as *skipped*, not passed), so a red CI run says
nothing about the suites after the failure.

## The QML runner: Qt6 only

The test uses Qt6 imports (`import QtQuick`, no version). Through qtchooser, plain `qmltestrunner`
may resolve to the **Qt5** runner, which fails with `Library import requires a version` and exits 1
— a wrong tool, not a failing test. Check first:

```bash
command -v /usr/lib/qt6/bin/qmltestrunner
```

Empty → the QML suite can't run here. Say so in the report («не измерялось: нет Qt6 qmltestrunner»),
don't count the Qt5 failure as a result, and don't install packages. CI installs
`qt6-declarative-dev-tools` and the `qml6-module-*` packages and runs headless under `xvfb-run`
(`.github/workflows/tests.yml:44`); locally, with a display, the runner works without `xvfb-run`.

## Python (`tests/python/test_fetch_usage.py`)

Import the fetcher from `package/contents/code`. Patch the names the module actually
uses, including constants computed at import time. Mock the Codex data source with
synthetic responses. Cover missing data, invalid input and failures without reading
real credentials or contacting a live service.

If the fetcher uses `MOCK_RESPONSE` in development, patch it to `None` when testing
the real code path with a mocked data source. Test fixture loading separately.

**Pin the exact stdout.** `main()` prints one JSON object, and `main.qml` switches on its `error`
value — so the test asserts the exact string, not "something was printed":

```python
@patch('fetch_usage.load_token', return_value="token")
@patch('fetch_usage.fetch_usage')
@patch('builtins.print')
def test_main_http_500(self, mock_print, mock_fetch, mock_load):
    mock_fetch.side_effect = urllib.error.HTTPError("url", 500, "Internal Server Error", {}, None)
    fetch_usage.main()
    mock_print.assert_called_once_with(json.dumps({"error": "http_500"}))
```

Network errors are simulated at the level `urlopen` raises them: `urllib.error.URLError(socket.gaierror())`
for no network, `URLError(socket.timeout(...))` and a bare `TimeoutError()` for the two timeout
paths. For `fetch_usage()` itself, patch `urllib.request.urlopen` and give the mock an `__enter__`
that returns it (the code uses `with urlopen(...) as resp`).

`HTTPError(..., None)` emits a `ResourceWarning` on cleanup — noise, not a failure.

## JS (`tests/js/*.test.js`)

`timeUtils.js` and `usage.js` are Qt `.pragma library` files, not CommonJS modules. The test reads it as text, strips
the pragma and evaluates it with `new Function`, exporting functions **by an explicit list**
(`tests/js/timeUtils.test.js:12`, `tests/js/usage.test.js:11`). A new public function must be added
to that list, or the test file fails with a `ReferenceError`.

Consequences of that loader:

- `npx jest --coverage` reports `All files | 0` — Jest never instruments the evaluated text. Coverage
  of `timeUtils.js` is not measurable this way; judge it by reading the cases against the branches.
- Time is pinned with `jest.useFakeTimers()` + `jest.setSystemTime(...)`; functions that take `now`
  can also get it as an argument.

**Node is not Qt.** `toLocaleDateString(locale, "MMM d")` and `toLocaleTimeString(locale, "hh:mm")`
are Qt signatures: Qt reads the second argument as a format, Node reads it as options and ignores
it. That is why the existing Jest cases for `formatResetDate`/`formatResetTime` accept either `Apr`
or `4/20`. Don't tighten those in Jest — pin the exact format in the QML test.

## QML (`tests/qml/tst_*.qml`)

One `TestCase` per JS file, importing it the same way `main.qml` does.
CI runs the whole directory, so a new `tst_*.qml` is picked up without touching the workflow. Test functions are named
`test_*` and use `compare(actual, expected)`. Time is pinned through `fixedNow` (current time rounded
down to the minute) passed as the `now` argument — the QML engine has no fake timers, so a function
that reads `new Date()` itself can only be tested relative to the real clock.

This is the suite that proves Qt-specific behaviour: locale formatting, `Qt.locale()` objects passed
as `locale`, anything that differs between engines.

## After changing code

- `timeUtils.js` changed → a case in **both** `tests/js/timeUtils.test.js` and
  `tests/qml/tst_timeUtils.qml`, plus the export list in the Jest wrapper for a new function.
- `usage.js` changed → a case in `tests/js/usage.test.js`, and in `tests/qml/tst_usage.qml` for
  anything that could differ in Qt's engine. Compare fractions with `toBeCloseTo` / `fuzzyCompare`:
  `81.1 / 100` is not exactly `0.811`.
- `fetch_usage.py` changed → a `TestMain` case per new output, asserting the exact JSON; a new error
  string also needs its message in the error switch in `package/contents/ui/main.qml`.
- QML changed → no automated test; check by hand (below) and say so in the report.

## What isn't tested, and how to say so

- **The widget itself** (`main.qml`, rings, config pages, theme). Check by hand:
  `plasmoidviewer -a ./package` runs it from the checkout without installing. From the checkout the
  script serves `dev/mock/response.json`, so editing the mock reaches states the real API rarely
  gives such as an error, a missing usage window or zero usage. Restore it afterwards.
  Look at both a light and a dark Plasma theme and at Custom Colors. **Don't run `install.sh` to
  test** — it reinstalls the widget and restarts the user's `plasmashell`; that is the user's call.
- **The live Codex data source.** Test fixtures only establish how the widget handles
  those inputs. Document the verified shape and units in `AGENTS.md` when available.

Report which checks ran and which remain unverified.

## Mutation check

Run the suite in a temporary copy, change the value the test should guard, and confirm
the expected test fails. Discard only that copy, preserving all working-tree changes.

## Pitfalls

- A test written against a commented-out branch fails for the right reason: if code is disabled on
  purpose, the test either goes with it or is updated in the same change — leaving it red hides every
  later failure in CI behind the first step.
- `tests/__pycache__/` and `tests/python/__pycache__/` appear after a run; `__pycache__/` is in
  `.gitignore`.
- Jest prints `Warning: --localstorage-file was provided without a valid path` under newer Node — a
  Node warning, not a test problem.
