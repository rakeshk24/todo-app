const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const { JSDOM } = require('jsdom');

const script = readFileSync(join(__dirname, '../static/js/clone.js'), 'utf8');
process.env.TZ = 'America/New_York';

function loadPreview(t, title, deadline) {
    const { window } = new JSDOM(
        '<input id="days-input" type="number" value="0" min="-36500" max="36500" step="1">' +
        '<div id="clone-preview"></div>',
        { runScripts: 'outside-only' },
    );
    t.after(() => window.close());
    window.originalTitle = title;
    window.originalDeadline = deadline;
    window.eval(script);

    const input = window.document.getElementById('days-input');
    return {
        window,
        preview: window.document.getElementById('clone-preview'),
        enterOffset(value) {
            input.value = value;
            input.dispatchEvent(new window.Event('input', { bubbles: true }));
        },
    };
}

test('renders a markup-containing title as literal text', t => {
    const title = '<b>Buy milk</b>';
    const { preview } = loadPreview(t, title, '');

    assert.equal(preview.textContent, 'Preview: ' + title + ' (copy)');
    assert.equal(preview.querySelector('b'), null);
});

test('shifts the displayed deadline across spring DST and labels the offset', t => {
    const { window, preview, enterOffset } = loadPreview(t, 'Buy milk', '2026-03-08');

    // UTC midnight starts on the prior evening in New York, before the clock change.
    assert.equal(new window.Date('2026-03-08T00:00:00Z').getTimezoneOffset(), 300);
    assert.equal(new window.Date('2026-03-09T00:00:00Z').getTimezoneOffset(), 240);

    enterOffset('1');
    assert.equal(preview.textContent, 'Preview: Buy milk (copy) — deadline: 2026-03-09 (+1 day)');

    enterOffset('-1');
    assert.equal(preview.textContent, 'Preview: Buy milk (copy) — deadline: 2026-03-07 (-1 day)');

    enterOffset('1e2');
    assert.equal(preview.textContent, 'Enter a whole number between -36500 and 36500.');

    enterOffset('');
    assert.equal(preview.textContent, 'Preview: Buy milk (copy) — deadline: 2026-03-08');
});
