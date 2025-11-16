// Admin creation from student account

let allStudents = [];
let selectedStudent = null;

// Load approved students on page load
async function loadApprovedStudents() {
    try {
        console.log('Loading approved students...');
        
        // Load series list
        const seriesRes = await fetch('/api/series-list');
        if (!seriesRes.ok) throw new Error(`Series API failed: ${seriesRes.status}`);
        const seriesData = await seriesRes.json();
        console.log('Series data:', seriesData);
        populateSeriesFilter(seriesData.series);

        // Load departments list
        const deptRes = await fetch('/api/departments-list');
        if (!deptRes.ok) throw new Error(`Departments API failed: ${deptRes.status}`);
        const deptData = await deptRes.json();
        console.log('Departments data:', deptData);
        populateDepartmentFilter(deptData.departments);

        // Load approved students
        const studentsRes = await fetch('/api/students/approved');
        if (!studentsRes.ok) throw new Error(`Students API failed: ${studentsRes.status}`);
        const studentsData = await studentsRes.json();
        console.log('Students data:', studentsData);
        allStudents = studentsData.students;
        
        if (allStudents.length === 0) {
            document.getElementById('student-grid').innerHTML = '<div class="no-data">No approved students found in the system.</div>';
        } else {
            displayStudents(allStudents);
        }
    } catch (error) {
        console.error('Error loading data:', error);
        document.getElementById('student-grid').innerHTML = `<div class="no-data">Error loading students: ${error.message}</div>`;
    }
}

// Populate series filter dropdown
function populateSeriesFilter(series) {
    const select = document.getElementById('series-filter');
    
    // Clear existing options except the first one
    while (select.options.length > 1) {
        select.remove(1);
    }
    
    series.forEach(s => {
        const option = document.createElement('option');
        option.value = s.id;
        option.textContent = `${s.series_code} - ${s.name}`;
        select.appendChild(option);
    });
    
    select.addEventListener('change', applyFilters);
}

// Populate department filter dropdown
function populateDepartmentFilter(departments) {
    const select = document.getElementById('department-filter');
    
    // Clear existing options except the first one
    while (select.options.length > 1) {
        select.remove(1);
    }
    
    departments.forEach(dept => {
        const option = document.createElement('option');
        option.value = dept;
        option.textContent = dept;
        select.appendChild(option);
    });

    select.addEventListener('change', applyFilters);
}

// Apply all filters and search
function applyFilters() {
    const searchTerm = document.getElementById('search-input').value.toLowerCase();
    const seriesId = document.getElementById('series-filter').value;
    const department = document.getElementById('department-filter').value;

    console.log('Applying filters:', { searchTerm, seriesId, department });

    const filtered = allStudents.filter(student => {
        const matchesSearch = !searchTerm || 
            student.name.toLowerCase().includes(searchTerm) ||
            student.email.toLowerCase().includes(searchTerm) ||
            student.reg_number.toLowerCase().includes(searchTerm);

        const matchesSeries = !seriesId || String(student.series_id) === String(seriesId);
        const matchesDept = !department || student.department === department;

        return matchesSearch && matchesSeries && matchesDept;
    });

    console.log('Filtered results:', filtered.length);
    displayStudents(filtered);
}

// Clear all filters
function clearFilters() {
    console.log('Clearing filters...');
    document.getElementById('search-input').value = '';
    document.getElementById('series-filter').value = '';
    document.getElementById('department-filter').value = '';
    displayStudents(allStudents);
}

// Display students in grid
function displayStudents(students) {
    const grid = document.getElementById('student-grid');
    grid.innerHTML = '';

    if (students.length === 0) {
        grid.innerHTML = '<div class="no-data">No approved students found matching your criteria.</div>';
        return;
    }

    students.forEach(student => {
        const card = document.createElement('div');
        card.className = 'student-card';
        card.dataset.studentId = student.id;
        card.innerHTML = `
            <div class="card-header">
                <h4>${escapeHtml(student.name)}</h4>
                <span class="badge badge-success">Approved</span>
            </div>
            <div class="card-body">
                <div class="info-row">
                    <span class="info-label">Email:</span>
                    <span class="info-value">${escapeHtml(student.email)}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">Reg #:</span>
                    <span class="info-value">${escapeHtml(student.reg_number)}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">Department:</span>
                    <span class="info-value"><span class="dept-badge">${escapeHtml(student.department)}</span></span>
                </div>
                <div class="info-row">
                    <span class="info-label">Series:</span>
                    <span class="info-value"><span class="series-badge">${escapeHtml(student.series_code)}</span></span>
                </div>
            </div>
            <div class="card-footer">
                <button type="button" class="btn-select" onclick="selectStudent(${student.id}, '${escapeHtml(student.name)}', '${escapeHtml(student.email)}', '${escapeHtml(student.reg_number)}', '${escapeHtml(student.department)}', '${escapeHtml(student.series_code)}', ${student.series_id})">
                    Select
                </button>
            </div>
        `;
        grid.appendChild(card);
    });

    // Add event listeners to cards
    document.querySelectorAll('.student-card').forEach(card => {
        card.addEventListener('click', function(e) {
            if (e.target.closest('.btn-select')) return;
            const button = this.querySelector('.btn-select');
            button.click();
        });
    });
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Select a student
function selectStudent(id, name, email, regNumber, department, seriesCode, seriesId) {
    selectedStudent = { id, name, email, regNumber, department, seriesCode, seriesId };
    
    // Update form fields
    document.getElementById('selected-student-id').value = id;
    document.getElementById('display-name').textContent = name;
    document.getElementById('display-email').textContent = email;
    document.getElementById('display-reg').textContent = regNumber;
    document.getElementById('display-dept').textContent = department;
    document.getElementById('display-series').textContent = seriesCode;

    // Update summary
    document.getElementById('summary-name').textContent = name;
    document.getElementById('summary-email').textContent = email;
    document.getElementById('summary-series').textContent = seriesCode;

    // Highlight selected card
    document.querySelectorAll('.student-card').forEach(card => card.classList.remove('selected'));
    document.querySelector(`[data-student-id="${id}"]`).classList.add('selected');

    // Show step 2
    document.getElementById('step-1').style.display = 'none';
    document.getElementById('admin-form').classList.add('show');

    // Scroll to form
    document.getElementById('admin-form').scrollIntoView({ behavior: 'smooth' });
}

// Back to student selection
function backToStudentSelection() {
    selectedStudent = null;
    document.getElementById('step-1').style.display = 'block';
    document.getElementById('admin-form').classList.remove('show');
    document.getElementById('admin-form').reset();
    document.querySelectorAll('.student-card').forEach(card => card.classList.remove('selected'));
    clearFilters();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Update department field visibility based on role
function updateDepartmentField() {
    const role = document.querySelector('input[name="role"]:checked').value;
    const deptGroup = document.getElementById('department-group');
    const deptInput = document.getElementById('admin-department');

    if (role === 'admin') {
        deptGroup.style.display = 'block';
        deptInput.required = true;
        document.getElementById('summary-role').textContent = 'Regular Admin';
        document.getElementById('summary-dept').style.display = 'block';
    } else {
        deptGroup.style.display = 'none';
        deptInput.required = false;
        deptInput.value = '';
        document.getElementById('summary-role').textContent = 'Super Admin';
        document.getElementById('summary-dept').style.display = 'none';
    }
}

// Toggle password visibility
function togglePasswordVisibility() {
    const input = document.getElementById('admin-password');
    const button = event.target;
    if (input.type === 'password') {
        input.type = 'text';
        button.textContent = '🙈';
    } else {
        input.type = 'password';
        button.textContent = '👁️';
    }
}

// Update password strength indicator
function updatePasswordStrength() {
    const password = document.getElementById('admin-password').value;
    const fill = document.getElementById('strength-fill');
    const text = document.getElementById('strength-text');

    let strength = 0;
    if (password.length >= 8) strength++;
    if (/[a-z]/.test(password)) strength++;
    if (/[A-Z]/.test(password)) strength++;
    if (/[0-9]/.test(password)) strength++;
    if (/[^a-zA-Z0-9]/.test(password)) strength++;

    const levels = ['Weak', 'Fair', 'Good', 'Strong', 'Very Strong'];
    const colors = ['#f44336', '#ff9800', '#ffc107', '#4caf50', '#2e7d32'];

    fill.style.width = (strength * 20) + '%';
    fill.style.backgroundColor = colors[Math.max(0, strength - 1)];
    text.textContent = levels[Math.max(0, strength - 1)];
    text.style.color = colors[Math.max(0, strength - 1)];
}

// Validate password match
function validatePasswordMatch() {
    const password = document.getElementById('admin-password').value;
    const confirm = document.getElementById('confirm-password').value;
    const error = document.getElementById('password-match-error');

    if (confirm && password !== confirm) {
        error.style.display = 'block';
    } else {
        error.style.display = 'none';
    }
}

// Add event listener to search input
const searchInput = document.getElementById('search-input');
if (searchInput) {
    searchInput.addEventListener('input', applyFilters);
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', loadApprovedStudents);