# AGENTS.md

This repository is for a KDE Plasma 6 plasmoid that displays Codex usage.
Communicate with the user in Russian.

## Project status

Codex Usage is a Plasma 6 widget with a synthetic offline source. Its package ID is
`io.github.codexis.codexusage`. Keep installation and removal isolated to this ID.
Real data is not connected yet.

## Agent tools

Keep the shared skills under `.agents/skills/`. Claude Code uses the same files through
the relative symlink `.claude/skills`. The project MCP configuration for IntelliJ IDEA is
in `.codex/config.toml`.

- `ide-diagnostic` checks the active file through IntelliJ IDEA.
- `tests` covers writing and running Python, JavaScript and Qt 6 tests.

Leave changes on the checked-out branch. Never create branches or push. Check the default
branch with `gh repo view --json defaultBranchRef` before selecting a review base.

## Architecture

The package is installed by `install.sh` using kpackagetool6.

| Path | Responsibility |
| --- | --- |
| `package/metadata.json` | Package identity, version and author |
| `package/contents/code/fetch_usage.py` | Generate mock usage and emit one JSON object on stdout |
| `package/contents/code/usage.js` | Convert the response into display values |
| `package/contents/code/timeUtils.js` | Format reset times and time remaining |
| `package/contents/config/main.xml`, `config.qml` | KConfig XT schema and configuration pages |
| `package/contents/ui/main.qml` | Root PlasmoidItem, refresh timers, state and error handling |
| `package/contents/ui/RingGauge.qml` | Animated Canvas gauge with a separate value, label and reset text |
| `package/contents/ui/ThemeAdapter.qml` | System theme and custom colors |
| `package/contents/ui/config*.qml`, `RingConfigSection.qml` | General and appearance settings |

### Data flow

The Python process prints a single JSON object. The display contract below is
synthetic. Confirm the real source, authentication, windows, units and reset timestamps
before connecting real data. Keep credentials out of output, tests, logs and documents.

```json
{
  "five_hour": {"utilization": 47, "utilization_precise": 46.5, "resets_at": "2026-12-20T17:00:00+00:00"},
  "seven_day": {"utilization": 82, "utilization_precise": 81.6, "resets_at": "2026-12-24T00:00:00+00:00"},
  "extra_usage": {"is_enabled": true, "monthly_limit": 1700, "used_credits": 877, "utilization": 51.59, "currency": "EUR"}
}
```

The arc uses precise percent, the label uses integer percent, and amounts are in cents.
Resets fall on the next five-hour and seven-day boundaries measured from the Unix epoch.
`CODEX_USAGE_MOCK` selects `loading`, `error`, `empty` or `rate_limit` (see README).
An empty object maps to `no_data`. A reported zero is still a valid reading.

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
