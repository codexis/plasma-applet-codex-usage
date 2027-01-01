# Codex Usage for KDE Plasma 6

<p>
  <img src="images/Screenshot_01.png" width="49%" alt="Five-hour and weekly rings at 42% and 73% in the dark theme">
  <img src="images/Screenshot_02.png" width="49%" alt="Five-hour and weekly rings at 78% and 95% in the light theme">
</p>

The rings show the **percentage used** of your five-hour and weekly Codex limits.
The tooltip lists both used and remaining percentages. The compact panel shows the
five-hour percentage or the weekly percentage if the five-hour ring is hidden or unavailable.
A missing limit is hidden. A reported 0% remains visible.

This is an unofficial widget, not affiliated with OpenAI.

## Setup

Requires Plasma 6 with the `org.kde.plasma.plasma5support` QML module, Python 3.9+
and Codex CLI 0.179.0 or newer (tested with 0.180.0) on the Plasma session's `PATH`.
Sign in with ChatGPT using `codex login`. The widget uses the CLI's current account.
An API key alone does not provide these ChatGPT limits.

In **General**, choose visible rings and exact reset times or countdowns.
**Appearance** provides system colors and custom colors for each usage level.
The widget refreshes at startup, every five minutes and on demand. Countdown labels
update locally every minute. After HTTP 429 the automatic interval doubles to at most
30 minutes and returns to five minutes after a successful read, even if it contains no supported windows.

## Data source

For each refresh, `fetch_usage.py` starts `codex app-server` over standard input and
output and calls [account/rateLimits/read](https://developers.openai.com/codex/app-server/#6-rate-limits-chatgpt).
Codex handles sign-in and credentials. Only the two readings or a predefined error
code are sent to Plasma. The helper limits the exchange to 15 seconds.

The helper selects `rateLimitsByLimitId.codex` or the legacy `rateLimits` snapshot
when the map is absent or empty. It checks both `primary` and `secondary` for
`windowDurationMins` of 300 or 10080. The arc and label use `usedPercent` directly.
For example, 30% used corresponds to 70% left in Codex `/status`. The helper converts
`resetsAt` from Unix seconds to UTC ISO 8601. Plasma displays the local reset time
or a countdown and shows a dash if the reset is unavailable.

## Preview

Run `plasmoidviewer -a ./package` from a checkout for live data.
For offline development, set `CODEX_USAGE_MOCK` explicitly in the source checkout.
These previews skip Codex entirely. The installed widget ignores this variable.

```sh
CODEX_USAGE_MOCK=success plasmoidviewer -a ./package
CODEX_USAGE_MOCK=loading plasmoidviewer -a ./package
CODEX_USAGE_MOCK=error plasmoidviewer -a ./package
CODEX_USAGE_MOCK=empty plasmoidviewer -a ./package
CODEX_USAGE_MOCK=rate_limit plasmoidviewer -a ./package
```

The sample shows 47% and 82%. Loading delays it by five seconds. Empty displays “No usage data”.

## Install or remove

Both ways need `kpackagetool6`.

From a release: download the `.plasmoid` file from
[Releases](https://github.com/codexis/plasma-applet-codex-usage/releases), then:

```sh
kpackagetool6 --type Plasma/Applet --install plasma-codex-usage-<version>.plasmoid
```

To update, use `--upgrade` instead of `--install`.

From source:

```sh
git clone https://github.com/codexis/plasma-applet-codex-usage
cd plasma-applet-codex-usage
./install.sh
```

Re-run the installer to replace an existing build. It restarts `plasmashell` to load the new version:
the panel and the desktop disappear for a moment, open windows stay.

Choose **Add Widgets → Codex Usage** on the desktop or panel, or run `plasmawindowed io.github.codexis.codexusage`.
After an update from a release file, restart `plasmashell` or log in again.

To remove the widget:

```sh
kpackagetool6 --type Plasma/Applet --remove io.github.codexis.codexusage
```

## Tests

Use Python 3.9+, Node.js 22 with npm, and Qt 6 Quick Test with the QtTest, QtQuick, QtQuick.Window and QtQml.WorkerScript QML modules.

```sh
npm ci
python3 -m unittest discover tests/python
npm test
QT_QPA_PLATFORM=offscreen /usr/lib/qt6/bin/qmltestrunner -input tests/qml
```

Alternatively run `make test`. Override `QMLTESTRUNNER` if Qt 6 is installed elsewhere.

## License

MIT
