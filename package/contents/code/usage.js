.pragma library

function _window(window) {
    if (!window) return null
    const used = window.utilization
    if (!Number.isInteger(used) || used < 0 || used > 100) return null
    return {
        value: used / 100,
        percent: used,
        remaining: 100 - used,
        resetsAt: window.resets_at || ""
    }
}

function parseUsage(obj) {
    if (obj === null || typeof obj !== "object" || Array.isArray(obj)) return { error: "parse error" }
    if (obj.error) return { error: String(obj.error) }
    const session = _window(obj.five_hour)
    const weekly = _window(obj.seven_day)
    if (!session && !weekly) return { error: "no_data" }
    return { error: "", session, weekly }
}
