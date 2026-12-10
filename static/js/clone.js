var daysInput = document.getElementById('days-input');
var preview = document.getElementById('clone-preview');

function shiftDate(dateStr, days) {
    var date = new Date(dateStr + 'T00:00:00Z');
    date.setUTCDate(date.getUTCDate() + days);
    if (date.getUTCFullYear() < 1 || date.getUTCFullYear() > 9999) return null;
    return date.toISOString().slice(0, 10);
}

function updatePreview() {
    if (!preview || !daysInput) return;
    var input = daysInput.value.trim() || '0';
    var days = Number(input);
    var min = Number(daysInput.min);
    var max = Number(daysInput.max);

    if (daysInput.validity.badInput || !/^[+-]?0*[0-9]{1,5}$/.test(input) ||
        days < min || days > max) {
        preview.textContent = 'Enter a whole number between ' + min + ' and ' + max + '.';
        return;
    }

    var newDeadline = originalDeadline ? shiftDate(originalDeadline, days) : null;
    if (originalDeadline && !newDeadline) {
        preview.textContent = 'The shifted deadline is outside the supported date range.';
        return;
    }

    var heading = document.createElement('strong');
    heading.textContent = 'Preview:';
    preview.replaceChildren(heading, ' ' + originalTitle + ' (copy)');

    if (newDeadline) {
        var deadline = document.createElement('em');
        deadline.textContent = newDeadline;
        preview.append(' — deadline: ', deadline);
        if (days !== 0) {
            var offset = document.createElement('span');
            offset.className = 'clone-preview-offset';
            offset.textContent = '(' + (days > 0 ? '+' : '') + days +
                ' day' + (Math.abs(days) !== 1 ? 's' : '') + ')';
            preview.append(' ', offset);
        }
    }
}

if (daysInput) {
    daysInput.addEventListener('input', updatePreview);
    updatePreview();
}
