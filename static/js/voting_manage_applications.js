// Manage Applications Admin JavaScript

// ═════════════════════════════════════════════════════════════
// Filtering
// ═════════════════════════════════════════════════════════════

function filterApplications() {
    const statusFilter = document.getElementById('statusFilter').value;
    const positionFilter = document.getElementById('positionFilter').value;
    const searchStudent = document.getElementById('searchStudent').value.toLowerCase();
    
    const cards = document.querySelectorAll('.application-card');
    
    cards.forEach(card => {
        let show = true;
        
        if (statusFilter && card.dataset.status !== statusFilter) {
            show = false;
        }
        
        if (positionFilter && card.dataset.position !== positionFilter) {
            show = false;
        }
        
        if (searchStudent) {
            const studentName = card.querySelector('h3').textContent.toLowerCase();
            if (!studentName.includes(searchStudent)) {
                show = false;
            }
        }
        
        card.style.display = show ? '' : 'none';
    });
}

// ═════════════════════════════════════════════════════════════
// Approve Application
// ═════════════════════════════════════════════════════════════

async function approveApplication(appId) {
    if (!confirm('Approve this application?')) return;
    
    try {
        const response = await fetch(`/admin/elections/${getElectionId()}/applications/${appId}/approve`, {
            method: 'POST'
        });
        
        if (response.ok) {
            const data = await response.json();
            alert(`✅ ${data.message}`);
            location.reload();
        } else {
            const error = await response.json();
            alert(`❌ Error: ${error.detail}`);
        }
    } catch (error) {
        alert(`❌ Network error: ${error.message}`);
    }
}

// ═════════════════════════════════════════════════════════════
// Reject Application
// ═════════════════════════════════════════════════════════════

async function rejectApplication(appId) {
    if (!confirm('Reject this application?')) return;
    
    try {
        const response = await fetch(`/admin/elections/${getElectionId()}/applications/${appId}/reject`, {
            method: 'POST'
        });
        
        if (response.ok) {
            const data = await response.json();
            alert(`✅ ${data.message}`);
            location.reload();
        } else {
            const error = await response.json();
            alert(`❌ Error: ${error.detail}`);
        }
    } catch (error) {
        alert(`❌ Network error: ${error.message}`);
    }
}

// Helper
function getElectionId() {
    return new URLSearchParams(window.location.search).get('election_id') || 
           window.location.pathname.split('/')[3];
}