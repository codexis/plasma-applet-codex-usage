# Codex Usage for KDE Plasma 6

This preview uses **simulated data only**. It works offline without an account or a Codex installation. It never reads credentials.

The Session and Weekly rings show 47% and 82%. The optional Extra ring shows €8.77 spent out of €17. Each ring can be hidden in **General**. Choose an exact reset time or date, a countdown, and whether Extra shows spent or remaining credit. **Appearance** offers system colors and custom colors for each usage level.

## Preview

Requires Plasma 6 with the `org.kde.plasma.plasma5support` QML module and Python 3. Use `plasmoidviewer` from the Plasma SDK to preview a checkout. Resize the desktop widget to at least 580 × 220 if it starts small.

```sh
plasmoidviewer -a ./package
CODEX_USAGE_MOCK=loading plasmoidviewer -a ./package
CODEX_USAGE_MOCK=error plasmoidviewer -a ./package
CODEX_USAGE_MOCK=empty plasmoidviewer -a ./package
CODEX_USAGE_MOCK=rate_limit plasmoidviewer -a ./package
```

Loading delays the response by five seconds. Empty displays “No usage data”. A simulated rate limit doubles the five-minute refresh interval up to 30 minutes. Relaunch without the variable to see the normal response. The refresh button requests another sample and the countdown updates every minute.

## Install or remove

Run from the repository root with `kpackagetool6` available.

```sh
./install.sh
```

Choose **Add Widgets → Codex Usage** on the desktop or panel, or run `plasmawindowed io.github.codexis.codexusage`. Re-run the installer to replace an existing build. Reopen the widget if Plasma still shows the previous version. The script leaves the running shell and other widgets alone.

```sh
./install.sh --remove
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
