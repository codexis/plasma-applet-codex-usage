# Changelog

## [1.0.0-beta.1] - 2027-01-01
First beta.

### Changed
- **Codex CLI** — 0.179.0 or newer is required, tested with 0.180.0
- **install.sh** — restarts `plasmashell`, so an update is shown at once

### Fixed
- **Version** — Plasma now shows the actual version of the widget; the alpha was shown as 1.0.0
- **Rings** — the gap is at the bottom and the arc fills from the bottom left; it was turned to the right
- **Glow of the arc** — no longer cut off at the edges of the ring
- **Ring names** — "5 hours" and "Weekly" are readable now; they were almost transparent

---

## [1.0.0-alpha.1] - 2026-12-20
### Added
- Two animated rings for KDE Plasma 6 showing the percentage used of the 5-hour and weekly Codex limits
- Usage data from Codex CLI 0.179.0 through the current ChatGPT sign-in
- Compact panel view showing 5-hour usage, or weekly usage when the 5-hour ring is hidden or unavailable
- Tooltip showing the percentages used and remaining for each visible limit
- Automatic refresh every 5 minutes and a manual refresh button. After HTTP 429, the interval doubles up to 30 minutes
- Settings → General — show or hide each ring and choose a countdown or the exact reset time or date
- Settings → Appearance — **Follow System Theme** or **Custom Colors** for the four usage levels (Low / Medium / High / Critical)
- Offline previews for development and testing in a source checkout
