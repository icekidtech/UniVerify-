// Voting Elections Management JavaScript

const ELECTION_API = "/admin/elections";

// ═════════════════════════════════════════════════════════════
// Modal Management
// ═════════════════════════════════════════════════════════════

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove("show");
}

function showCreateElectionModal() {
    document.getElementById("createElectionModal").classList.add("show");
}

function showEditElectionModal() {
    document.getElementById("editElectionModal").classList.add("show");
}

// Close modal when clicking outside
window.onclick = function(event) {
    const modals = document.querySelectorAll(".modal");
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.classList.remove("show");
        }
    });
};

// ═════════════════════════════════════════════════════════════
// Create Election
// ═════════════════════════════════════════════════════════════

async function handleCreateElection(e) {
    e.preventDefault();
    
    const startDateTime = document.getElementById("startDateTime").value;
    const endDateTime = document.getElementById("endDateTime").value;
    
    if (new Date(startDateTime) >= new Date(endDateTime)) {
        alert("Start date must be before end date");
        return;
    }
    
    const formData = {
        name: document.getElementById("electionName").value,
        type: document.getElementById("electionType").value,
        start_datetime: new Date(startDateTime).toISOString(),
        end_datetime: new Date(endDateTime).toISOString()
    };
    
    try {
        const response = await fetch(ELECTION_API, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(formData)
        });
        
        if (response.ok) {
            const data = await response.json();
            alert(`✅ Election "${data.name}" created successfully!`);
            closeModal("createElectionModal");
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
// Edit Election
// ═════════════════════════════════════════════════════════════

async function editElection(electionId) {
    try {
        const response = await fetch(`${ELECTION_API}/${electionId}`);
        const election = await response.json();
        
        document.getElementById("editElectionId").value = election.id;
        document.getElementById("editElectionName").value = election.name;
        document.getElementById("editElectionType").value = election.type;
        document.getElementById("editStartDateTime").value = new Date(election.start_datetime).toISOString().slice(0, 16);
        document.getElementById("editEndDateTime").value = new Date(election.end_datetime).toISOString().slice(0, 16);
        
        showEditElectionModal();
    } catch (error) {
        alert(`❌ Error loading election: ${error.message}`);
    }
}

async function handleEditElection(e) {
    e.preventDefault();
    
    const electionId = document.getElementById("editElectionId").value;
    const startDateTime = document.getElementById("editStartDateTime").value;
    const endDateTime = document.getElementById("editEndDateTime").value;
    
    if (new Date(startDateTime) >= new Date(endDateTime)) {
        alert("Start date must be before end date");
        return;
    }
    
    const formData = {
        name: document.getElementById("editElectionName").value,
        type: document.getElementById("editElectionType").value,
        start_datetime: new Date(startDateTime).toISOString(),
        end_datetime: new Date(endDateTime).toISOString()
    };
    
    try {
        const response = await fetch(`${ELECTION_API}/${electionId}`, {
            method: "PUT",  // ← CHANGE THIS FROM POST TO PUT
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(formData)
        });
        
        if (response.ok) {
            alert("✅ Election updated successfully!");
            closeModal("editElectionModal");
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
// Delete Election
// ═════════════════════════════════════════════════════════════

async function confirmDelete(electionId) {
    if (confirm("Are you sure you want to delete this election? This action cannot be undone.")) {
        try {
            const response = await fetch(`${ELECTION_API}/${electionId}`, {
                method: "DELETE"  // ← CHANGE THIS FROM POST TO DELETE
            });
            
            if (response.ok) {
                alert("✅ Election deleted successfully!");
                location.reload();
            } else {
                const error = await response.json();
                alert(`❌ Error: ${error.detail}`);
            }
        } catch (error) {
            alert(`❌ Network error: ${error.message}`);
        }
    }
}

// ═════════════════════════════════════════════════════════════
// Filter Elections
// ═════════════════════════════════════════════════════════════

function filterElections() {
    const state = document.getElementById("stateFilter").value;
    const rows = document.querySelectorAll(".election-row");
    
    rows.forEach(row => {
        if (!state || row.dataset.state === state) {
            row.style.display = "";
        } else {
            row.style.display = "none";
        }
    });
}