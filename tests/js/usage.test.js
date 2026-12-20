const fs = require('fs');
const path = require('path');

const jsPath = path.join(__dirname, '../../package/contents/code/usage.js');
let content = fs.readFileSync(jsPath, 'utf8');

// Remove .pragma library for Node.js
content = content.replace('.pragma library', '');

const moduleWrapper = { exports: {} };
const script = new Function('module', 'exports', content + '\nmodule.exports = { parseUsage };');
script(moduleWrapper, moduleWrapper.exports);

const { parseUsage } = moduleWrapper.exports;

describe('parseUsage', () => {
    test.each(['auth', 'network', 'http_429', 'missing_cli', 'codex_error'])('passes through %s', error => {
        expect(parseUsage({ error })).toEqual({ error });
    });

    test.each([null, [], 42, 'five_hour'])('rejects non-object output %j', input => {
        expect(parseUsage(input)).toEqual({ error: 'parse error' });
    });

    test('uses the same spent percentage for numbers and arcs', () => {
        const reset = '2026-12-20T14:10:00+00:00';
        const r = parseUsage({
            five_hour: { utilization: 47, resets_at: reset },
            seven_day: { utilization: 82, resets_at: null },
        });
        expect(r.error).toBe('');
        expect(r.session).toEqual({ percent: 47, remaining: 53, value: 0.47, resetsAt: reset });
        expect(r.weekly).toEqual({ percent: 82, remaining: 18, value: 0.82, resetsAt: '' });
    });

    test('distinguishes a missing window from zero and exhausted usage', () => {
        const zero = parseUsage({ five_hour: null, seven_day: { utilization: 0 } });
        expect(zero.session).toBeNull();
        expect(zero.weekly).toEqual({ percent: 0, remaining: 100, value: 0, resetsAt: '' });
        const full = parseUsage({ five_hour: { utilization: 100 } });
        expect(full.weekly).toBeNull();
        expect(full.session.remaining).toBe(0);
        expect(full.session.value).toBe(1);
    });

    test('ignores unsupported and absent limits', () => {
        expect(parseUsage({})).toEqual({ error: 'no_data' });
        expect(parseUsage({ five_hour: null, seven_day: null })).toEqual({ error: 'no_data' });
        expect(parseUsage({ extra_usage: {} })).toEqual({ error: 'no_data' });
    });

    test.each([null, undefined, '0', false, -1, 101, 2.5, NaN, Infinity])('never fabricates zero from %p', utilization => {
        expect(parseUsage({ five_hour: { utilization } })).toEqual({ error: 'no_data' });
    });
});
