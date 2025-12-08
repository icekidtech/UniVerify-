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
    
    const electionName = document.getElementById("electionName").value.trim();
    const electionType = document.getElementById("electionType").value;
    const startDateTime = document.getElementById("startDateTime").value;
    const endDateTime = document.getElementById("endDateTime").value;
    
    // Validation
    if (!electionName) {
        alert("Election name is required");
        return;
    }
    
    if (!electionType) {
        alert("Election type is required");
        return;
    }
    
    if (!startDateTime || !endDateTime) {
        alert("Start and end dates are required");
        return;
    }
    
    const startDate = new Date(startDateTime);
    const endDate = new Date(endDateTime);
    
    if (startDate >= endDate) {
        alert("Start date must be before end date");
        return;
    }
    
    // Get selected series or departments
    let applicableSeriesIds = [];
    let applicableDepartments = [];
    
    if (electionType === "series") {
        const seriesCheckboxes = document.querySelectorAll('input[name="seriesIds"]:checked');
        applicableSeriesIds = Array.from(seriesCheckboxes).map(cb => parseInt(cb.value));
        
        // At least one series must be selected
        if (applicableSeriesIds.length === 0) {
            alert("Please select at least one series");
            return;
        }
    } else if (electionType === "departmental") {
        const deptCheckboxes = document.querySelectorAll('input[name="departments"]:checked');
        applicableDepartments = Array.from(deptCheckboxes).map(cb => cb.value);
        
        // At least one department must be selected
        if (applicableDepartments.length === 0) {
            alert("Please select at least one department");
            return;
        }
    }
    
    const formData = {
        name: electionName,
        type: electionType,
        start_datetime: startDate.toISOString(),
        end_datetime: endDate.toISOString(),
        applicable_series_ids: applicableSeriesIds,
        applicable_departments: applicableDepartments
    };
    
    try {
        console.log("Submitting:", formData);
        const response = await fetch('/admin/elections', {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(formData)
        });
        
        console.log("Response status:", response.status);
        
        if (response.ok) {
            const result = await response.json();
            alert("Election created successfully!");
            closeModal("createElectionModal");
            document.getElementById("createElectionForm").reset();
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            const error = await response.json();
            alert(`Error: ${error.detail || 'Failed to create election'}`);
        }
    } catch (error) {
        console.error("Error:", error);
        alert(`Network error: ${error.message}`);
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
        alert(`Error loading election: ${error.message}`);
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
            alert("Election updated successfully!");
            closeModal("editElectionModal");
            location.reload();
        } else {
            const error = await response.json();
            alert(`Error: ${error.detail}`);
        }
    } catch (error) {
        alert(`Network error: ${error.message}`);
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
                alert("Election deleted successfully!");
                location.reload();
            } else {
                const error = await response.json();
                alert(`Error: ${error.detail}`);
            }
        } catch (error) {
            alert(`Network error: ${error.message}`);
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

// Load series and departments on page load
document.addEventListener('DOMContentLoaded', function() {
    loadSeriesAndDepartments();
});

async function loadSeriesAndDepartments() {
    try {
        // CHANGE FROM /api/series TO /api/series-list
        const response = await fetch('/api/series-list');
        if (response.ok) {
            const data = await response.json();
            populateSeriesCheckboxes(data.series);  // data.series is the array
        }
    } catch (error) {
        console.error('Failed to load series:', error);
    }
}

function populateSeriesCheckboxes(series) {
    const container = document.getElementById("seriesCheckboxes");
    if (!container) return;
    
    container.innerHTML = '';
    
    if (!series || series.length === 0) {
        container.innerHTML = '<p>No series available</p>';
        return;
    }
    
    series.forEach(s => {
        const label = document.createElement('label');
        label.className = 'checkbox-label';
        label.innerHTML = `
            <input type="checkbox" name="seriesIds" value="${s.id}">
            <span>${s.series_code} - ${s.name}</span>
        `;
        container.appendChild(label);
    });
}

function updateElectionTypeFields() {
    const type = document.getElementById("electionType").value;
    const seriesGroup = document.getElementById("seriesSelectionGroup");
    const departmentGroup = document.getElementById("departmentSelectionGroup");
    
    if (type === "series") {
        seriesGroup.style.display = "block";
        departmentGroup.style.display = "none";
    } else if (type === "departmental") {
        seriesGroup.style.display = "none";
        departmentGroup.style.display = "block";
        populateDepartmentCheckboxes();
    } else {
        seriesGroup.style.display = "none";
        departmentGroup.style.display = "none";
    }
}

function populateDepartmentCheckboxes() {
    const container = document.getElementById("departmentCheckboxes");
    if (!container) return;
    
    // Get departments from your database or define them
    const departments = [
        "Computer Science",
        "Cyber Security",
        "Data Science",
        "Information Systems",
        "Software Engineering"
    ];
    
    container.innerHTML = '';
    departments.forEach(dept => {
        const label = document.createElement('label');
        label.className = 'checkbox-label';
        label.innerHTML = `
            <input type="checkbox" name="departments" value="${dept.id}">
            <span>${dept.name}</span>
        `;
        container.appendChild(label);
    });
}