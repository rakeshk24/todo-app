// Run the page's inline script against the DOM state used by the bulk controls.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');

const html = readFileSync(0, 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
const bar = { style: { display: html.match(/id="bulk-bar" style="display:(\w+)/)[1] } };
const count = {};
const inputs = [...html.matchAll(/<input[^>]+name="todo_ids"[^>]*>/g)].map(([input]) => ({
    id: input.match(/\bid="([^"]+)"/)[1],
    value: input.match(/\bvalue="([^"]+)"/)[1],
    onchange: input.match(/\bonchange="([^"]+)"/)[1],
    className: input.match(/\bclass="([^"]+)"/)[1],
    checked: false,
}));
const labels = new Map([...html.matchAll(/<label for="([^"]+)">([^<]+)<\/label>/g)]
    .map(([, id, title]) => [title, id]));
assert.equal(inputs.length, 3);
assert.equal(new Set(inputs.map(({ id }) => id)).size, 3);
const actionInput = { value: '' };
const submitted = [];
const form = {
    submit() {
        submitted.push({
            action: actionInput.value,
            ids: inputs.filter(({ checked }) => checked).map(({ value }) => value),
        });
    },
};
const elements = {
    'bulk-bar': bar, 'bulk-count': count, 'bulk-form': form, 'bulk-action-input': actionInput,
};
const context = vm.createContext({
    document: {
        getElementById: (id) => elements[id],
        querySelectorAll(selector) {
            assert.equal(selector, '.todo-select:checked');
            return inputs.filter((input) => input.className === 'todo-select' && input.checked);
        },
    },
});
for (const [, script] of scripts) vm.runInContext(script, context);

function toggle(title) {
    const input = inputs.find(({ id }) => id === labels.get(title));
    assert.ok(input, `Missing checkbox associated with "${title}"`);
    input.checked = !input.checked;
    vm.runInContext(input.onchange, context);
    return input.value;
}

assert.equal(bar.style.display, 'none');
const pending = toggle('Pending');
assert.equal(bar.style.display, 'flex');
assert.equal(count.innerHTML, '1 selected');
toggle('Already done');
assert.equal(bar.style.display, 'flex');
assert.equal(count.innerHTML, '2 selected');
toggle('Already done');
assert.equal(bar.style.display, 'flex');
assert.equal(count.innerHTML, '1 selected');
vm.runInContext('submitBulk("complete")', context);
assert.deepEqual(submitted, [{ action: 'complete', ids: [pending] }]);
toggle('Pending');
assert.equal(bar.style.display, 'none');
