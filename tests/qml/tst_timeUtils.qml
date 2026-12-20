import QtQuick
import QtTest
import "../../package/contents/code/timeUtils.js" as TimeUtils

TestCase {
    name: "TimeUtilsTests"

    // Base timestamp — current time rounded down to the minute
    readonly property var fixedNow: (function() { var d = new Date(); d.setSeconds(0, 0); return d })()

    function test_formatTimeLeft_null() {
        compare(TimeUtils.formatTimeLeft(null), "\u2013")
    }

    function test_formatTimeLeft_past() {
        var past = new Date(fixedNow.getTime() - 1000)
        compare(TimeUtils.formatTimeLeft(past.toISOString(), fixedNow), "now")
    }

    function test_formatTimeLeft_sub_minute() {
        var future = new Date(fixedNow.getTime() + 30 * 1000)
        compare(TimeUtils.formatTimeLeft(future.toISOString(), fixedNow), "now")
    }

    function test_formatTimeLeft_minutes() {
        var future = new Date(fixedNow.getTime() + 5 * 60 * 1000)
        compare(TimeUtils.formatTimeLeft(future.toISOString(), fixedNow), "5 min")
    }

    function test_formatTimeLeft_hours_minutes() {
        var future = new Date(fixedNow.getTime() + (1 * 3600 + 20 * 60) * 1000)
        compare(TimeUtils.formatTimeLeft(future.toISOString(), fixedNow), "1h 20m")
    }

    function test_formatTimeLeft_days_hours() {
        var future = new Date(fixedNow.getTime() + (2 * 86400 + 3 * 3600) * 1000)
        compare(TimeUtils.formatTimeLeft(future.toISOString(), fixedNow), "2d 3h")
    }

    function test_formatTimeLeftWeekly_null() {
        compare(TimeUtils.formatTimeLeftWeekly(null), "\u2013")
    }

    function test_formatTimeLeftWeekly_days() {
        var future = new Date(fixedNow.getTime() + (3 * 86400 + 5 * 3600) * 1000)
        compare(TimeUtils.formatTimeLeftWeekly(future.toISOString(), fixedNow), "3d 5h")
    }

    function test_formatTimeLeftWeekly_hours_minutes() {
        var future = new Date(fixedNow.getTime() + (12 * 3600 + 30 * 60) * 1000)
        compare(TimeUtils.formatTimeLeftWeekly(future.toISOString(), fixedNow), "12h 30m")
    }

    function test_formatResetDate_null() {
        compare(TimeUtils.formatResetDate(null, Qt.locale("en_US")), "\u2013")
    }

    function test_formatResetDate() {
        var date = new Date(2026, 3, 20, 10, 0, 0) // April 20
        var result = TimeUtils.formatResetDate(date.toISOString(), Qt.locale("en_US"))
        // Qt toLocaleDateString with "MMM d" should return "Apr 20"
        compare(result, "Apr 20")
    }

    function test_formatResetTime_null() {
        compare(TimeUtils.formatResetTime(null, Qt.locale("en_US")), "\u2013")
    }

    function test_formatResetTime_same_day() {
        const today = new Date()
        today.setHours(14, 37, 0, 0)
        compare(TimeUtils.formatResetTime(today.toISOString(), Qt.locale("en_US")), "14:37")
    }

    function test_formatResetTime_other_day() {
        const tomorrow = new Date()
        tomorrow.setDate(tomorrow.getDate() + 1)
        tomorrow.setHours(14, 37, 0, 0)
        const locale = Qt.locale("en_US")
        compare(TimeUtils.formatResetTime(tomorrow.toISOString(), locale),
                tomorrow.toLocaleDateString(locale, "MMM d") + " 14:37")
    }

    function test_poll_intervals() {
        const minute = 60000
        let interval = TimeUtils.nextPollInterval(0, "")
        compare(interval, 5 * minute)
        for (const minutes of [10, 20, 30, 30]) {
            interval = TimeUtils.nextPollInterval(interval, "http_429")
            compare(interval, minutes * minute)
        }
        compare(TimeUtils.nextPollInterval(interval, "network"), interval)
        compare(TimeUtils.nextPollInterval(interval, "no_data"), 5 * minute)
        compare(TimeUtils.nextPollInterval(interval, ""), 5 * minute)
    }

    function test_retry_between_ticks() {
        const deadline = 659000
        compare(TimeUtils.retryMinutes(deadline, 60000), 10)
        compare(TimeUtils.retryMinutes(deadline, 600000), 1)
        compare(TimeUtils.retryMinutes(deadline, 659000), 0)
    }
}
