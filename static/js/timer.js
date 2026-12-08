var minutesInput = document.getElementById('minutes-input');
var formPreview = document.getElementById('form-preview');
var totalDisplay = document.getElementById('total-display');
var currentTotal = typeof initialTotal !== 'undefined' ? initialTotal : 0;

function formatDuration(mins) {
    if (mins < 60) return mins + ' min';
    return Math.floor(mins / 60) + 'h ' + (mins % 60) + 'm';
}

function updatePreview() {
    if (!formPreview || !minutesInput) return;
    var val = parseInt(minutesInput.value, 10);
    if (isNaN(val) || val <= 0) {
        formPreview.innerHTML = '';
        return;
    }
    var projected = currentTotal + val;
    formPreview.innerHTML = 'Adding <strong>' + val + ' min</strong> → new total: <strong>' + formatDuration(projected) + '</strong>';
}

function refreshTotal(addedMinutes) {
    currentTotal += addedMinutes;
    if (totalDisplay) {
        totalDisplay.innerHTML = formatDuration(currentTotal);
    }
}

if (minutesInput) {
    minutesInput.addEventListener('input', updatePreview);
}

var form = document.getElementById('timelog-form');
if (form) {
    form.addEventListener('submit', function () {
        var val = parseInt(minutesInput ? minutesInput.value : '0', 10);
        if (!isNaN(val) && val > 0) {
            refreshTotal(val);
        }
    });
}
