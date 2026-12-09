var daysInput = document.getElementById('days-input');
var preview = document.getElementById('clone-preview');

function shiftDate(dateStr, days) {
    if (!dateStr) return null;
    var d = new Date(dateStr);
    d.setDate(d.getDate() + days);
    return d.toISOString().slice(0, 10);
}

function updatePreview() {
    if (!preview || !daysInput) return;
    var days = parseInt(daysInput.value, 10);
    var title = typeof originalTitle !== 'undefined' ? originalTitle : 'Todo';
    var deadline = typeof originalDeadline !== 'undefined' ? originalDeadline : '';

    var newTitle = title + ' (copy)';
    var newDeadline = (deadline && !isNaN(days)) ? shiftDate(deadline, days) : deadline;

    var html = '<strong>Preview:</strong> ' + newTitle;
    if (newDeadline) {
        html += ' &mdash; deadline: <em>' + newDeadline + '</em>';
    }
    if (!isNaN(days) && days !== 0) {
        html += ' <span style="color:#3182ce;">(+' + days + ' day' + (Math.abs(days) !== 1 ? 's' : '') + ')</span>';
    }
    preview.innerHTML = html;
}

if (daysInput) {
    daysInput.addEventListener('input', updatePreview);
    updatePreview();
}
