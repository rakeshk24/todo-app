document.getElementById('copy-link').addEventListener('click', async function () {
    const link = window.location.href;
    const status = document.getElementById('copy-status');
    const fallback = 'Could not copy the link. Copy it from the address bar.';

    status.textContent = '';
    try {
        if (typeof navigator.clipboard?.writeText !== 'function') {
            status.textContent = fallback;
            return;
        }
        await navigator.clipboard.writeText(link);
        status.textContent = 'Copied: ' + link;
    } catch {
        status.textContent = fallback;
    }
});
