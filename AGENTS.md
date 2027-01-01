# AGENTS.md

This repository is for a KDE Plasma 6 plasmoid that displays Codex usage.
Communicate with the user in Russian.

## Project status

Codex Usage is a Plasma 6 widget for five-hour and weekly Codex limits. Its package ID is
`io.github.codexis.codexusage`. Keep installation and removal isolated to this ID.
Credits and extra usage are out of scope.

## Agent tools

Keep the skills of this repository under `.agents/skills/`. Claude Code uses the same files through
the relative symlink `.claude/skills`. Personal settings stay out of git: `.codex/` and
`.claude/settings.local.json`.

- `ide-diagnostic` checks the active file through IntelliJ IDEA.
- `tests` covers writing and running Python, JavaScript and Qt 6 tests.

`self-review` and `minimalism` are shared by all repositories and live in `~/.agents/skills/`. Their
details for this one are in `.agents/review-context.md`, the review rules in `REVIEW.md`.

Leave changes on the checked-out branch. Never create branches or push. Check the default
branch with `gh repo view --json defaultBranchRef` before selecting a review base.

## Architecture

The package is installed by `install.sh` using kpackagetool6. It then restarts `plasmashell`, which keeps
the old QML in memory.

| Path | Responsibility |
| --- | --- |
| `package/metadata.json` | Package identity, version and author |
| `package/contents/code/fetch_usage.py` | Read Codex limits and emit one sanitized JSON object on stdout |
| `package/contents/code/usage.js` | Convert the response into display values |
| `package/contents/code/timeUtils.js` | Format reset times and time remaining |
| `package/contents/config/main.xml`, `config.qml` | KConfig XT schema and configuration pages |
| `package/contents/ui/main.qml` | Root PlasmoidItem, refresh timers, state and error handling |
| `package/contents/ui/RingGauge.qml` | Animated Canvas gauge with a separate value, label and reset text. The gap is at the bottom; `ringPadding` leaves room for the glow, less clips it |
| `package/contents/ui/ThemeAdapter.qml` | System theme and custom colors |
| `package/contents/ui/config*.qml`, `RingConfigSection.qml` | General and appearance settings |

### Data flow

The Python process uses the CLI's ChatGPT sign-in and calls `account/rateLimits/read`
on `codex app-server` over stdio. Keep credentials out of output, tests, logs and documents.
Select `rateLimitsByLimitId.codex` or the legacy `rateLimits` for a missing or empty map.
Identify windows by `windowDurationMins` (300 or 10080). Convert `resetsAt` from Unix
seconds to UTC ISO 8601 and use the integer `usedPercent` for both arc and label.

```json
{
  "five_hour": {"utilization": 47, "resets_at": "2026-12-20T17:00:00+00:00"},
  "seven_day": {"utilization": 82, "resets_at": "2026-12-24T00:00:00+00:00"}
}
```

Omit missing windows. An empty object maps to `no_data`. A reported zero is still valid.
Use `CODEX_USAGE_MOCK=success` for offline development in a source checkout (see README
for other scenarios). Installed packages must ignore this variable.

Keep fetching separate from parsing and display. Handle missing data and errors explicitly.
Avoid overlapping requests. Refresh countdowns locally without fetching usage each minute.

### Configuration

Keep `main.xml` entries, the configuration page's `cfg_<key>` properties and
`plasmoid.configuration.<key>` reads in sync. Use Kirigami theme colors for text and
check the gauges in light and dark themes and in the compact panel view.

## Testing

Run `npm ci` once, then run each suite separately from the repository root.

```bash
python3 -m unittest discover tests/python
npm test
/usr/lib/qt6/bin/qmltestrunner -input tests/qml
```

Test parsing and formatting in both Node and Qt where engine behavior can differ.
For a manual preview, use `plasmoidviewer -a ./package`.
Avoid reinstalling the widget or restarting the user's Plasma session during tests.

## Release

1. One commit `Release v<version>`: the version in `package/metadata.json` (Plasma shows it),
   `package.json`, `package-lock.json` and `clientInfo` in `fetch_usage.py`, and a dated section
   in `CHANGELOG.md`.
2. The user pushes it, waits for CI, then tags it `v<version>` and pushes that tag by name, never
   with `--tags`.
3. The package is built from the tag, so that only tracked files get in:

   ```bash
   git archive --format=zip -o build/plasma-codex-usage-<version>.plasmoid v<version>:package
   ```

4. It is attached to a GitHub release; alphas and betas are marked as pre-release.

## Definition of done

Read by the `do` skill (`~/.claude/skills/do`): what a task in this repo needs on top of the rules above.

**Checks** — all green before the commit, each as its own call:

```bash
python3 -m unittest discover tests/python
npm test
/usr/lib/qt6/bin/qmltestrunner -input tests/qml
```

No Qt6 `qmltestrunner` on the machine: the summary says that the QML suite did not run. A change of the UI
is checked with `plasmoidviewer -a ./package`; not checked — the summary says so. Never run `install.sh`
as a check: it changes the user's installed widget.

**Skills:** `tests` for tests.

**Self-check:** before the commit, go over your own diff with the checklist of the `minimalism` skill
(«What to look for» in `~/.agents/skills/minimalism/SKILL.md`, the details of this repo in
`.agents/review-context.md`) without waiting for the user to run it. A fix after an audit or a review goes
through it too. The result is one line of the report. What counts as a defect is in `REVIEW.md`.

**Steps of this repo:**
- A user-visible change gets a line in `CHANGELOG.md`.
- A setting changes in three places at once: `main.xml`, `cfg_<key>` on the config page, the
  `plasmoid.configuration.<key>` reads.
