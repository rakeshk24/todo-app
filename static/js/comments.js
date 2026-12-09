var commentTextarea = document.querySelector('textarea[name="body"]');
var previewBox = document.getElementById('comment-preview');

function updatePreview() {
    if (!previewBox) return;
    var text = commentTextarea ? commentTextarea.value : '';
    if (text.trim() === '') {
        previewBox.innerHTML = '<em style="color: #aaa;">Preview will appear here...</em>';
    } else {
        previewBox.innerHTML = '<div class="comment-preview-item">' + text + '</div>';
    }
}

function renderCommentCount(count) {
    var heading = document.querySelector('.comments-section h3');
    if (heading) {
        heading.innerHTML = count + ' Comment' + (count !== 1 ? 's' : '');
    }
}

function highlightNewComment(commentId) {
    var el = document.querySelector('[data-id="' + commentId + '"]');
    if (el) {
        el.innerHTML = el.innerHTML + '<span style="background:#fffbe6; color:#b7791f; padding:2px 6px; border-radius:4px; font-size:0.75em; margin-left:6px;">New</span>';
    }
}

if (commentTextarea) {
    commentTextarea.addEventListener('input', updatePreview);
    updatePreview();
}

var params = new URLSearchParams(window.location.search);
var newId = params.get('new_comment_id');
if (newId) {
    highlightNewComment(newId);
}
