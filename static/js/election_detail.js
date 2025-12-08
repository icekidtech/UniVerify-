const ELECTION_API = "/admin/elections";

// ═════════════════════════════════════════════════════════════
// Modal Management
// ═════════════════════════════════════════════════════════════

function closeModal(modalId) {
    document.getElementById(modalId).style.display = "none";
}

function showAddPositionModal() {
    const electionType = document.getElementById("electionTypeForPosition").value;
    
    // Show/hide series or department fields based on election type
    if (electionType === "series") {
        document.getElementById("seriesSelectionGroup").style.display = "block";
        document.getElementById("departmentSelectionGroup").style.display = "none";
    } else if (electionType === "departmental") {
        document.getElementById("seriesSelectionGroup").style.display = "none";
        document.getElementById("departmentSelectionGroup").style.display = "block";
    }
    
    document.getElementById("addPositionModal").style.display = "block";
}

// ═════════════════════════════════════════════════════════════
// Preset Position Handler
// ═════════════════════════════════════════════════════════════

function setPresetPosition() {
    const preset = document.getElementById("positionPreset").value;
    if (preset) {
        document.getElementById("positionName").value = preset;
    }
}

// ═════════════════════════════════════════════════════════════
// Add Position
// ═════════════════════════════════════════════════════════════

async function handleAddPosition(e) {
    e.preventDefault();
    
    const electionId = document.getElementById("electionIdForPosition").value;
    const positionName = document.getElementById("positionName").value.trim();
    const positionDescription = document.getElementById("positionDescription").value;
    const genderRestriction = document.getElementById("genderRestriction").value;
    const seriesId = document.getElementById("seriesId")?.value || null;
    const department = document.getElementById("department")?.value || null;
    
    if (!positionName) {
        alert("❌ Position name is required");
        return;
    }
    
    const formData = {
        name: positionName,
        description: positionDescription || null,
        gender_restriction: genderRestriction,
        series_id: seriesId ? parseInt(seriesId) : null,
        department: department || null
    };
    
    try {
        const response = await fetch(`${ELECTION_API}/${electionId}/positions`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(formData)
        });
        
        if (response.ok) {
            alert("✅ Position added successfully!");
            closeModal("addPositionModal");
            document.getElementById("addPositionForm").reset();
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            const error = await response.json();
            alert(`❌ Error: ${error.detail}`);
        }
    } catch (error) {
        alert(`❌ Network error: ${error.message}`);
    }
}

// ═════════════════════════════════════════════════════════════
// Edit Position
// ═════════════════════════════════════════════════════════════

async function editPosition(positionId) {
    alert(`Edit position ${positionId} - to be implemented`);
}

// ═════════════════════════════════════════════════════════════
// Delete Position
// ═════════════════════════════════════════════════════════════

async function deletePosition(positionId) {
    if (!confirm("Are you sure you want to delete this position?")) return;
    
    const electionId = document.getElementById("electionIdForPosition").value;
    
    try {
        const response = await fetch(`${ELECTION_API}/${electionId}/positions/${positionId}`, {
            method: "DELETE"
        });
        
        if (response.ok) {
            alert("✅ Position deleted successfully!");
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
// Edit/Delete Election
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
    if (!confirm("⚠️ Are you sure you want to delete this election?")) return;
    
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

window.onclick = function(event) {
    const modals = document.querySelectorAll(".modal");
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.style.display = "none";
        }
    });
};