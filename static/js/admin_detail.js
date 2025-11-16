document.addEventListener('DOMContentLoaded', function() {
    const adminForm = document.getElementById('admin-edit-form');
    const regenerateBtn = document.getElementById('regenerate-passcode-btn');
    const deleteBtn = document.getElementById('delete-admin-btn');
    const feedbackDiv = document.getElementById('feedback-message');
    
    const adminId = window.location.pathname.split('/').pop();

    // Show feedback message
    function showFeedback(message, type = 'success') {
        feedbackDiv.textContent = message;
        feedbackDiv.className = `feedback-message alert alert-${type}`;
        feedbackDiv.style.display = 'block';
        window.scrollTo({ top: 0, behavior: 'smooth' });
        
        if (type === 'success') {
            setTimeout(() => {
                location.reload();
            }, 2000);
        }
    }

    // Update admin details
    if (adminForm) {
        adminForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const formData = new FormData(adminForm);

            fetch(`/admin/update-admin/${adminId}`, {
                method: 'POST',
                body: formData
            })
            .then(r => r.json())
            .then(data => {
                showFeedback(data.message, data.success ? 'success' : 'error');
            })
            .catch(error => {
                console.error('Error:', error);
                showFeedback('Error updating admin details', 'error');
            });
        });
    }

    // Regenerate passcode
    if (regenerateBtn) {
        regenerateBtn.addEventListener('click', function() {
            if (confirm('Generate a new passcode for this admin?')) {
                fetch(`/admin/regenerate-admin-passcode/${adminId}`, {
                    method: 'POST'
                })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        document.getElementById('new-passcode').textContent = data.passcode;
                        document.getElementById('passcode-display').style.display = 'block';
                        regenerateBtn.textContent = '✓ Passcode Generated';
                        regenerateBtn.disabled = true;
                    } else {
                        showFeedback(data.message || 'Error regenerating passcode', 'error');
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    showFeedback('Error regenerating passcode', 'error');
                });
            }
        });
    }

    // Copy new passcode
    window.copyNewPasscode = function() {
        const passcode = document.getElementById('new-passcode').textContent;
        navigator.clipboard.writeText(passcode).then(() => {
            const btn = event.target;
            const originalText = btn.textContent;
            btn.textContent = '✓ Copied!';
            setTimeout(() => {
                btn.textContent = originalText;
            }, 2000);
        }).catch(() => {
            alert('Failed to copy passcode');
        });
    };

    // Delete admin
    if (deleteBtn) {
        deleteBtn.addEventListener('click', function() {
            const confirmed = confirm('Are you sure you want to delete this admin account? This action cannot be undone.');
            if (confirmed) {
                const doubleConfirm = confirm('This will permanently delete the admin account. Type "DELETE" to confirm.');
                if (doubleConfirm) {
                    fetch(`/admin/delete-admin/${adminId}`, {
                        method: 'DELETE'
                    })
                    .then(r => r.json())
                    .then(data => {
                        if (data.success) {
                            showFeedback('Admin account deleted successfully', 'success');
                            setTimeout(() => {
                                window.location.href = '/admin/manage-admins';
                            }, 1500);
                        } else {
                            showFeedback(data.message || 'Error deleting admin', 'error');
                        }
                    })
                    .catch(error => {
                        console.error('Error:', error);
                        showFeedback('Error deleting admin', 'error');
                    });
                }
            }
        });
    }
});