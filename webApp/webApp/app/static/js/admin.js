document.addEventListener('DOMContentLoaded', function() {
    // Handle toggle admin
    document.querySelectorAll('.toggle-admin').forEach(btn => {
        btn.addEventListener('click', async function() {
            const row = this.closest('tr');
            const userId = row.dataset.userId;
            const response = await fetch(`/admin/toggle_admin/${userId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrf_token')
                }
            });
            const data = await response.json();
            if (data.success) {
                const adminCell = row.querySelector('.admin-status');
                adminCell.textContent = data.is_admin ? 'Yes' : 'No';
                this.textContent = data.is_admin ? 'Revoke Admin' : 'Make Admin';
            } else {
                alert(data.error || 'Error toggling admin status');
            }
        });
    });

    // Handle delete user
    document.querySelectorAll('.delete-user').forEach(btn => {
        btn.addEventListener('click', async function() {
            if (!confirm('Are you sure you want to delete this user?')) return;
            const row = this.closest('tr');
            const userId = row.dataset.userId;
            const response = await fetch(`/admin/delete_user/${userId}`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrf_token')
                }
            });
            const data = await response.json();
            if (data.success) {
                row.remove();
            } else {
                alert(data.error || 'Error deleting user');
            }
        });
    });
});

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}