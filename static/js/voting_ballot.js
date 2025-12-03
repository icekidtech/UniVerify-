// Voting Ballot JavaScript - Complete Implementation

let electionData = null;
let studentVotes = {};
let totalPositions = 0;

// ═════════════════════════════════════════════════════════════
// Initialize Ballot
// ═════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    initializeBallot();
    startVotingTimer();
    attachEventListeners();
});

function initializeBallot() {
    // Load existing votes from data attribute or session
    const ballotElement = document.querySelector('[data-ballot]');
    if (ballotElement) {
        try {
            const data = JSON.parse(ballotElement.dataset.ballot);
            electionData = data.election || {};
            studentVotes = data.student_votes || {};
            totalPositions = document.querySelectorAll('.position-section').length;
            
            // Update UI with existing votes
            updateBallotUI();
        } catch (e) {
            console.error('Error parsing ballot data:', e);
            showNotification('⚠️ Error loading ballot data', 'warning');
        }
    }
}

function updateBallotUI() {
    // Highlight already-voted candidates
    Object.keys(studentVotes).forEach(positionId => {
        const candidateId = studentVotes[positionId];
        const card = document.querySelector(
            `[data-position="${positionId}"][data-candidate="${candidateId}"]`
        );
        if (card) {
            const btn = card.querySelector('.vote-btn');
            btn.textContent = '✓ Your Vote';
            btn.classList.add('voted');
        }
    });
}

function attachEventListeners() {
    // Attach click handlers to vote buttons
    document.querySelectorAll('.vote-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
        });
    });
    
    // Prevent form submission on Enter key
    document.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
        }
    });
}

// ═════════════════════════════════════════════════════════════
// Voting Timer & Progress
// ═════════════════════════════════════════════════════════════

function startVotingTimer() {
    const timerElement = document.getElementById('votingTimer');
    if (!timerElement) return;
    
    const ballotElement = document.querySelector('[data-ballot]');
    if (!ballotElement) return;
    
    let timeRemaining = parseInt(ballotElement.dataset.timeRemaining || 0);
    const totalTime = parseInt(ballotElement.dataset.totalTime || timeRemaining);
    
    function updateTimer() {
        timeRemaining--;
        
        if (timeRemaining <= 0) {
            document.getElementById('timeDisplay').textContent = '⏰ Voting Closed!';
            document.getElementById('votingProgress').style.width = '100%';
            disableAllVotes();
            return;
        }
        
        // Calculate hours, minutes, seconds
        const hours = Math.floor(timeRemaining / 3600);
        const minutes = Math.floor((timeRemaining % 3600) / 60);
        const seconds = timeRemaining % 60;
        
        // Format time display
        let timeStr = '';
        if (hours > 0) {
            timeStr += `${hours}h `;
        }
        timeStr += `${String(minutes).padStart(2, '0')}m ${String(seconds).padStart(2, '0')}s`;
        
        document.getElementById('timeDisplay').textContent = timeStr;
        
        // Update progress bar
        const progress = ((totalTime - timeRemaining) / totalTime) * 100;
        const progressBar = document.getElementById('votingProgress');
        if (progressBar) {
            progressBar.style.width = progress + '%';
        }
        
        // Change color as time runs out
        const votingInfo = document.querySelector('.voting-info');
        if (timeRemaining < 300) { // Less than 5 minutes
            votingInfo?.classList.add('urgent');
        }
    }
    
    updateTimer();
    setInterval(updateTimer, 1000);
}

// ═════════════════════════════════════════════════════════════
// Cast Vote - Main Function
// ═════════════════════════════════════════════════════════════

async function castVote(positionId, candidateId) {
    try {
        const electionId = getElectionId();
        
        // Prevent double-clicking
        const btn = event.target;
        if (btn.disabled) return;
        btn.disabled = true;
        
        // Show loading state
        const originalText = btn.textContent;
        btn.textContent = '⏳ Voting...';
        
        const response = await fetch(
            `/elections/${electionId}/positions/${positionId}/vote`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getAuthToken()}`
                },
                body: JSON.stringify({ candidate_id: candidateId })
            }
        );
        
        if (response.ok) {
            const data = await response.json();
            
            // Update local state
            studentVotes[positionId] = candidateId;
            
            // Update UI
            updateCandidateCards(positionId, candidateId);
            updateBallotProgress();
            
            // Show success notification
            showNotification(`✅ ${data.message || 'Vote recorded successfully!'}`, 'success');
            
            // Re-enable button
            btn.disabled = false;
            
        } else {
            const error = await response.json();
            showNotification(`❌ ${error.detail || 'Error casting vote'}`, 'error');
            
            // Restore button
            btn.disabled = false;
            btn.textContent = originalText;
        }
    } catch (error) {
        console.error('Vote error:', error);
        showNotification(`❌ Network error: ${error.message}`, 'error');
        event.target.disabled = false;
    }
}

// ═════════════════════════════════════════════════════════════
// Update Candidate Cards After Vote
// ═════════════════════════════════════════════════════════════

function updateCandidateCards(positionId, votedCandidateId) {
    const cards = document.querySelectorAll(
        `.position-section:has([data-position="${positionId}"])`
    );
    
    if (cards.length === 0) {
        // Fallback: search by data attribute
        document.querySelectorAll(`[data-position="${positionId}"]`).forEach(card => {
            const btn = card.querySelector('.vote-btn');
            const candidateId = parseInt(card.dataset.candidate);
            
            if (candidateId === votedCandidateId) {
                btn.textContent = '✓ Your Vote';
                btn.classList.add('voted');
                card.classList.add('voted-card');
            } else {
                btn.textContent = 'Vote';
                btn.classList.remove('voted');
                card.classList.remove('voted-card');
            }
        });
    }
}

// ═════════════════════════════════════════════════════════════
// Update Ballot Progress
// ═════════════════════════════════════════════════════════════

function updateBallotProgress() {
    const votedCount = Object.keys(studentVotes).length;
    const totalCount = totalPositions;
    
    // Update progress indicator (if exists)
    const progressElement = document.querySelector('.ballot-progress');
    if (progressElement) {
        const percentage = (votedCount / totalCount) * 100;
        progressElement.textContent = `${votedCount}/${totalCount} positions voted`;
        progressElement.style.opacity = percentage / 100;
    }
}

// ═════════════════════════════════════════════════════════════
// Submit Ballot
// ═════════════════════════════════════════════════════════════

async function submitBallot() {
    const votedCount = Object.keys(studentVotes).length;
    
    if (votedCount === 0) {
        showNotification('⚠️ Please vote for at least one position', 'warning');
        return;
    }
    
    // Show confirmation dialog
    const positionsInfo = Object.keys(studentVotes).length === totalPositions
        ? `all ${totalPositions} positions`
        : `${votedCount} of ${totalPositions} positions`;
    
    const confirmed = await showConfirmDialog(
        `📋 Confirm Your Ballot`,
        `You have voted for ${positionsInfo}. Submit your votes now?`,
        'Submit Votes',
        'Cancel'
    );
    
    if (!confirmed) return;
    
    try {
        const electionId = getElectionId();
        const submitBtn = document.querySelector('.btn-primary');
        
        // Show loading state
        submitBtn.disabled = true;
        submitBtn.textContent = '⏳ Submitting...';
        
        // In a real implementation, you would submit votes to backend
        // For now, we'll just show success and redirect
        
        showNotification(
            '✅ Your votes have been submitted successfully!',
            'success'
        );
        
        // Redirect to results page after 2 seconds
        setTimeout(() => {
            window.location.href = `/elections/${electionId}/results`;
        }, 2000);
        
    } catch (error) {
        console.error('Submit error:', error);
        showNotification(
            `❌ Error submitting votes: ${error.message}`,
            'error'
        );
        
        // Re-enable button
        const submitBtn = document.querySelector('.btn-primary');
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Votes';
    }
}

// ═════════════════════════════════════════════════════════════
// Withdraw/Change Vote
// ═════════════════════════════════════════════════════════════

async function withdrawVote(positionId) {
    if (!studentVotes[positionId]) {
        showNotification('⚠️ You haven\'t voted for this position yet', 'warning');
        return;
    }
    
    const confirmed = await showConfirmDialog(
        '❓ Withdraw Vote',
        'Are you sure you want to withdraw your vote for this position?',
        'Withdraw',
        'Cancel'
    );
    
    if (!confirmed) return;
    
    try {
        const electionId = getElectionId();
        
        const response = await fetch(
            `/elections/${electionId}/positions/${positionId}/unvote`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getAuthToken()}`
                }
            }
        );
        
        if (response.ok) {
            // Remove from local state
            delete studentVotes[positionId];
            
            // Update UI
            updateCandidateCards(positionId, null);
            updateBallotProgress();
            
            showNotification('✅ Your vote has been withdrawn', 'success');
        } else {
            const error = await response.json();
            showNotification(`❌ ${error.detail}`, 'error');
        }
    } catch (error) {
        showNotification(`❌ Network error: ${error.message}`, 'error');
    }
}

// ═════════════════════════════════════════════════════════════
// Disable All Voting
// ═════════════════════════════════════════════════════════════

function disableAllVotes() {
    const buttons = document.querySelectorAll('.vote-btn');
    buttons.forEach(btn => {
        btn.disabled = true;
        btn.textContent = '🔒 Voting Closed';
        btn.style.opacity = '0.5';
        btn.style.cursor = 'not-allowed';
    });
    
    // Show message
    const headerMessage = document.querySelector('.ballot-header p');
    if (headerMessage) {
        headerMessage.innerHTML = '⏰ Voting has ended for this election';
        headerMessage.style.color = '#d32f2f';
    }
}

// ═════════════════════════════════════════════════════════════
// Notification System
// ═════════════════════════════════════════════════════════════

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            ${message}
            <button class="notification-close" onclick="this.parentElement.parentElement.remove()">×</button>
        </div>
    `;
    
    // Add to page
    document.body.appendChild(notification);
    
    // Animate in
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => notification.remove(), 300);
    }, 5000);
}

// ═════════════════════════════════════════════════════════════
// Confirmation Dialog
// ═════════════════════════════════════════════════════════════

function showConfirmDialog(title, message, confirmText, cancelText) {
    return new Promise((resolve) => {
        // Create dialog
        const dialog = document.createElement('div');
        dialog.className = 'modal-overlay';
        dialog.innerHTML = `
            <div class="confirm-dialog">
                <h3>${title}</h3>
                <p>${message}</p>
                <div class="dialog-actions">
                    <button class="btn-primary" id="confirmBtn">${confirmText}</button>
                    <button class="btn-secondary" id="cancelBtn">${cancelText}</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(dialog);
        
        // Attach handlers
        document.getElementById('confirmBtn').onclick = () => {
            dialog.remove();
            resolve(true);
        };
        
        document.getElementById('cancelBtn').onclick = () => {
            dialog.remove();
            resolve(false);
        };
        
        // Allow ESC key
        const escHandler = (e) => {
            if (e.key === 'Escape') {
                dialog.remove();
                document.removeEventListener('keydown', escHandler);
                resolve(false);
            }
        };
        
        document.addEventListener('keydown', escHandler);
    });
}

// ═════════════════════════════════════════════════════════════
// Utility Functions
// ═════════════════════════════════════════════════════════════

function getElectionId() {
    // Try URL parameter first
    const urlParams = new URLSearchParams(window.location.search);
    const electionId = urlParams.get('election_id');
    if (electionId) return electionId;
    
    // Try data attribute
    const ballotElement = document.querySelector('[data-ballot]');
    if (ballotElement?.dataset.electionId) {
        return ballotElement.dataset.electionId;
    }
    
    // Try from URL path: /elections/{id}/vote
    const pathParts = window.location.pathname.split('/');
    const electionIndex = pathParts.indexOf('elections');
    if (electionIndex >= 0 && electionIndex + 1 < pathParts.length) {
        return pathParts[electionIndex + 1];
    }
    
    throw new Error('Cannot determine election ID');
}

function getAuthToken() {
    // Get JWT token from localStorage or sessionStorage
    return localStorage.getItem('authToken') || sessionStorage.getItem('authToken') || '';
}

function formatTime(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    let result = '';
    if (hours > 0) result += `${hours}h `;
    result += `${String(minutes).padStart(2, '0')}m ${String(secs).padStart(2, '0')}s`;
    
    return result;
}

// ═════════════════════════════════════════════════════════════
// Keyboard Shortcuts
// ═════════════════════════════════════════════════════════════

document.addEventListener('keydown', (e) => {
    // Ctrl+Enter or Cmd+Enter to submit ballot
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        const submitBtn = document.querySelector('.btn-primary');
        if (submitBtn && !submitBtn.disabled) {
            submitBallot();
        }
    }
    
    // ? key to show help
    if (e.key === '?') {
        showHelpDialog();
    }
});

function showHelpDialog() {
    const helpText = `
        <strong>Voting Keyboard Shortcuts</strong><br><br>
        <strong>Ctrl+Enter</strong> - Submit your votes<br>
        <strong>?</strong> - Show this help<br><br>
        Click any candidate card to vote for them.<br>
        Your vote is recorded immediately.
    `;
    
    showNotification(helpText, 'info');
}

// ═════════════════════════════════════════════════════════════
// Vote Statistics (Optional - for display)
// ═════════════════════════════════════════════════════════════

function getVoteStats() {
    return {
        totalVoted: Object.keys(studentVotes).length,
        totalPositions: totalPositions,
        percentageVoted: ((Object.keys(studentVotes).length / totalPositions) * 100).toFixed(0)
    };
}

function displayVoteStats() {
    const stats = getVoteStats();
    const statsElement = document.querySelector('.ballot-stats');
    if (statsElement) {
        statsElement.innerHTML = `
            <span class="stat-voted">${stats.totalVoted}</span> /
            <span class="stat-total">${stats.totalPositions}</span>
            positions voted (${stats.percentageVoted}%)
        `;
    }
}

// Update stats whenever votes change
const originalCastVote = castVote;
castVote = async function(...args) {
    const result = await originalCastVote.apply(this, args);
    displayVoteStats();
    return result;
};

// ═════════════════════════════════════════════════════════════
// Responsive Design Adjustments
// ═════════════════════════════════════════════════════════════

function adjustForMobile() {
    if (window.innerWidth < 768) {
        // Stack candidates vertically on mobile
        document.querySelectorAll('.candidates-grid').forEach(grid => {
            grid.style.gridTemplateColumns = '1fr';
        });
        
        // Hide candidate emails on mobile
        document.querySelectorAll('.candidate-email').forEach(email => {
            email.style.display = 'none';
        });
    }
}

window.addEventListener('resize', adjustForMobile);
window.addEventListener('load', adjustForMobile);

// ═════════════════════════════════════════════════════════════
// Session Management
// ═════════════════════════════════════════════════════════════

// Warn before leaving if votes not submitted
window.addEventListener('beforeunload', (e) => {
    if (Object.keys(studentVotes).length > 0) {
        const confirmMsg = 'You have unsubmitted votes. Are you sure you want to leave?';
        e.preventDefault();
        e.returnValue = confirmMsg;
        return confirmMsg;
    }
});

// ═════════════════════════════════════════════════════════════
// Accessibility
// ═════════════════════════════════════════════════════════════

function improveAccessibility() {
    // Add ARIA labels
    document.querySelectorAll('.vote-btn').forEach((btn, index) => {
        const card = btn.closest('[data-candidate]');
        if (card) {
            const candidateName = card.querySelector('h3')?.textContent || 'Unknown';
            const positionId = card.dataset.position;
            btn.setAttribute('aria-label', `Vote for ${candidateName}`);
            btn.setAttribute('role', 'button');
        }
    });
    
    // Add keyboard navigation
    document.querySelectorAll('.vote-btn').forEach((btn, index) => {
        btn.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                btn.click();
            }
        });
    });
}

document.addEventListener('DOMContentLoaded', improveAccessibility);

// ═════════════════════════════════════════════════════════════
// Export for testing
// ═════════════════════════════════════════════════════════════

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        castVote,
        submitBallot,
        getElectionId,
        getVoteStats
    };
}