# AGENTS.md

This repository is for a KDE Plasma 6 plasmoid that displays Codex usage.
Communicate with the user in Russian.

## Project status

The repository currently contains the agent tooling and license. The applet, data source,
package ID, installation scripts and CI are still to be implemented. The layout below and
the examples in the skills come from the sibling Plasma widget. Check the actual tree before
running commands or reporting missing tests. Update this guide as the implementation lands.

## Agent tools

Keep the shared skills under `.agents/skills/`. Claude Code uses the same files through
the relative symlink `.claude/skills`. The project MCP configuration for IntelliJ IDEA is
in `.codex/config.toml`.

- `ide-diagnostic` checks the active file through IntelliJ IDEA.
- `tests` covers writing and running Python, JavaScript and Qt 6 tests.

Leave changes on the checked-out branch. Never create branches or push. Check the default
branch with `gh repo view --json defaultBranchRef` before selecting a review base.

## Architecture

Use the following layout as a reference when building the plasmoid.

| Path | Responsibility |
| --- | --- |
| `package/metadata.json` | Package identity, version and author |
| `package/contents/code/fetch_usage.py` | Retrieve Codex usage and emit one JSON object on stdout |
| `package/contents/code/usage.js` | Convert the response into display values |
| `package/contents/code/timeUtils.js` | Format reset times and time remaining |
| `package/contents/config/main.xml`, `config.qml` | KConfig XT schema and configuration pages |
| `package/contents/ui/main.qml` | Root PlasmoidItem, refresh timers, state and error handling |
| `package/contents/ui/RingGauge.qml` | Animated Canvas gauge with a separate value, label and reset text |
| `package/contents/ui/ThemeAdapter.qml` | System theme and custom colors |
| `package/contents/ui/config*.qml`, `RingConfigSection.qml` | General and appearance settings |

### Data flow

Confirm the Codex usage source, authentication requirements, available windows, units and reset
timestamps before implementing the parser. Document the contract here with a sanitized example.
Keep credentials out of logs, stdout, error messages, test fixtures and review documents.
Use synthetic data in tests.

Keep fetching separate from parsing and display. Handle missing data and errors explicitly.
Avoid overlapping requests. Refresh countdowns locally without fetching usage each minute.

### Configuration

Keep `main.xml` entries, the configuration page's `cfg_<key>` properties and
`plasmoid.configuration.<key>` reads in sync. Use Kirigami theme colors for text and
check the gauges in light and dark themes and in the compact panel view.

## Testing

Once the corresponding suites exist, run them separately from the repository root.

```bash
python3 -m unittest discover tests/python
npm test
/usr/lib/qt6/bin/qmltestrunner -input tests/qml
```

Test parsing and formatting in both Node and Qt where engine behavior can differ.
For a manual preview, use `plasmoidviewer -a ./package` once the package exists.
Avoid reinstalling the widget or restarting the user's Plasma session during tests.
