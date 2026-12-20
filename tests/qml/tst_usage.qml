import QtQuick
import QtTest
import "../../package/contents/code/usage.js" as Usage

// Proves usage.js loads and behaves the same in Qt's JS engine as in Jest.
TestCase {
    name: "UsageTests"

    function test_errors() {
        compare(Usage.parseUsage({ error: "http_429" }).error, "http_429")
        compare(Usage.parseUsage({ error: "auth" }).error, "auth")
        compare(Usage.parseUsage([]).error, "parse error")
        compare(Usage.parseUsage(null).error, "parse error")
        compare(Usage.parseUsage({}).error, "no_data")
        compare(Usage.parseUsage({ five_hour: null, seven_day: null }).error, "no_data")
    }

    function test_used_and_remaining() {
        const reset = "2026-12-20T14:10:00+00:00"
        const r = Usage.parseUsage({
            five_hour: { utilization: 47, resets_at: reset },
            seven_day: { utilization: 82, resets_at: null }
        })
        compare(r.error, "")
        fuzzyCompare(r.session.value, 0.47, 1e-9)
        compare(r.session.percent, 47)
        compare(r.session.remaining, 53)
        compare(r.session.resetsAt, reset)
        fuzzyCompare(r.weekly.value, 0.82, 1e-9)
        compare(r.weekly.percent, 82)
        compare(r.weekly.remaining, 18)
        compare(r.weekly.resetsAt, "")
    }

    function test_partial_readings() {
        const zero = Usage.parseUsage({ five_hour: null, seven_day: { utilization: 0 } })
        compare(zero.session, null)
        compare(zero.weekly.percent, 0)
        compare(zero.weekly.remaining, 100)
        const full = Usage.parseUsage({ five_hour: { utilization: 100 } })
        compare(full.weekly, null)
        compare(full.session.remaining, 0)
        compare(full.session.value, 1)
    }

    function test_invalid_usage() {
        for (const utilization of [null, undefined, "0", false, -1, 101, 2.5, NaN, Infinity]) {
            compare(Usage.parseUsage({ five_hour: { utilization } }).error, "no_data")
        }
    }
}
