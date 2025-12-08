const ELECTION_API = "/admin/elections";

// ═════════════════════════════════════════════════════════════
// Modal Management
// ═════════════════════════════════════════════════════════════

function closeModal(modalId) {
    document.getElementById(modalId).style.display = "none";
}

function showAddPositionModal() {
    document.getElementById("addPositionModal").style.display = "block";
}

// ═════════════════════════════════════════════════════════════
// Edit Election Detail
// ═════════════════════════════════════════════════════════════

async function editElectionDetail(electionId) {
    try {
        const response = await fetch(`${ELECTION_API}/api/${electionId}`);
        if (response.ok) {
            const election = await response.json();
            
            document.getElementById("editElectionId").value = election.id;
            document.getElementById("editElectionName").value = election.name;
            document.getElementById("editElectionType").value = election.type;
            
            const startDT = new Date(election.start_datetime).toISOString().slice(0, 16);
            const endDT = new Date(election.end_datetime).toISOString().slice(0, 16);
            
            document.getElementById("editStartDateTime").value = startDT;
            document.getElementById("editEndDateTime").value = endDT;
            
            document.getElementById("editElectionModal").style.display = "block";
        } else {
            alert("Failed to load election details");
        }
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
}

async function handleEditElectionDetail(e) {
    e.preventDefault();
    
    const electionId = document.getElementById("editElectionId").value;
    const startDateTime = document.getElementById("editStartDateTime").value;
    const endDateTime = document.getElementById("editEndDateTime").value;
    
    if (new Date(startDateTime) >= new Date(endDateTime)) {
        alert("❌ Start date must be before end date");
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
            method: "PUT",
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

async function confirmDeleteElection(electionId) {
    if (confirm("⚠️ Are you sure you want to delete this election? This action cannot be undone.")) {
        try {
            const response = await fetch(`${ELECTION_API}/${electionId}`, {
                method: "DELETE"
            });
            
            if (response.ok) {
                alert("✅ Election deleted successfully!");
                window.location.href = "/admin/elections";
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
// Position Management
// ═════════════════════════════════════════════════════════════

async function handleAddPosition(e) {
    e.preventDefault();
    alert("Add position - to be implemented");
    closeModal("addPositionModal");
}

function editPosition(positionId) {
    alert(`Edit position ${positionId} - to be implemented`);
}

function deletePosition(positionId) {
    if (confirm("Are you sure you want to delete this position?")) {
        alert(`Delete position ${positionId} - to be implemented`);
    }
}

// ═════════════════════════════════════════════════════════════
// Modal Click Handler
// ═════════════════════════════════════════════════════════════

window.onclick = function(event) {
    const modals = document.querySelectorAll(".modal");
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.style.display = "none";
        }
    });
};