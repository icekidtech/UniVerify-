// Admin creation from student account

let allStudents = [];
let selectedStudent = null;
let generatedPasscode = null;
let generatedPassword = null;

// Generate passcode function
function generatePasscode(length = 12) {
    const characters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    let passcode = '';
    for (let i = 0; i < length; i++) {
        passcode += characters.charAt(Math.floor(Math.random() * characters.length));
    }
    return passcode;
}

// Generate strong password function
function generateStrongPassword(length = 12) {
    const uppercase = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    const lowercase = 'abcdefghijklmnopqrstuvwxyz';
    const numbers = '0123456789';
    const symbols = '!@#$%^&*()_+-=[]{}|;:,.<>?';
    const allChars = uppercase + lowercase + numbers + symbols;
    
    let password = '';
    password += uppercase.charAt(Math.floor(Math.random() * uppercase.length));
    password += lowercase.charAt(Math.floor(Math.random() * lowercase.length));
    password += numbers.charAt(Math.floor(Math.random() * numbers.length));
    password += symbols.charAt(Math.floor(Math.random() * symbols.length));
    
    for (let i = 4; i < length; i++) {
        password += allChars.charAt(Math.floor(Math.random() * allChars.length));
    }
    
    return password.split('').sort(() => Math.random() - 0.5).join('');
}

// Load approved students on page load
async function loadApprovedStudents() {
    try {
        console.log('Loading approved students...');
        
        // Load series list
        const seriesRes = await fetch('/api/series-list');
        if (!seriesRes.ok) throw new Error(`Series API failed: ${seriesRes.status}`);
        const seriesData = await seriesRes.json();
        console.log('Series data:', seriesData);
        populateSeriesFilter(seriesData.series || []);
        populateSeriesDropdown(seriesData.series || []); // Add this line

        // Load departments list
        const deptRes = await fetch('/api/departments-list');
        if (!deptRes.ok) throw new Error(`Departments API failed: ${deptRes.status}`);
        const deptData = await deptRes.json();
        console.log('Departments data:', deptData);
        populateDepartmentFilter(deptData.departments || []);

        // Load approved students
        const studentsRes = await fetch('/api/students/approved');
        if (!studentsRes.ok) throw new Error(`Students API failed: ${studentsRes.status}`);
        const studentsData = await studentsRes.json();
        console.log('Students data:', studentsData);
        
        // Handle the response correctly
        allStudents = studentsData.students || [];
        
        if (!Array.isArray(allStudents)) {
            throw new Error('Students data is not an array');
        }
        
        console.log(`Loaded ${allStudents.length} students`);
        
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
    if (!select) {
        console.error('series-filter element not found');
        return;
    }
    
    // Clear existing options except the first one
    while (select.options.length > 1) {
        select.remove(1);
    }
    
    if (!Array.isArray(series)) {
        console.error('Series is not an array:', series);
        return;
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
    if (!select) {
        console.error('department-filter element not found');
        return;
    }
    
    // Clear existing options except the first one
    while (select.options.length > 1) {
        select.remove(1);
    }
    
    if (!Array.isArray(departments)) {
        console.error('Departments is not an array:', departments);
        return;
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
    console.log('Applying filters...');
    const searchTerm = document.getElementById('search-input').value.toLowerCase();
    const seriesFilter = document.getElementById('series-filter').value;
    const departmentFilter = document.getElementById('department-filter').value;
    const genderFilter = document.getElementById('gender-filter').value;

    const filtered = allStudents.filter(student => {
        const matchesSearch = !searchTerm || 
            student.name.toLowerCase().includes(searchTerm) ||
            student.email.toLowerCase().includes(searchTerm) ||
            student.reg_number.toLowerCase().includes(searchTerm);

        const matchesSeries = !seriesFilter || student.series_id == seriesFilter;
        
        const matchesDepartment = !departmentFilter || student.department === departmentFilter;
        
        // FIX: Handle null/undefined gender values
        const studentGender = student.gender ? student.gender.trim() : '';
        const matchesGender = !genderFilter || studentGender === genderFilter;
        
        console.log(`Student: ${student.name}, Gender: "${studentGender}", Filter: "${genderFilter}", Match: ${matchesGender}`);

        return matchesSearch && matchesSeries && matchesDepartment && matchesGender;
    });

    console.log(`Filtered results: ${filtered.length} students`);
    displayStudents(filtered);
}

// Clear all filters
function clearFilters() {
    console.log('Clearing filters...');
    document.getElementById('search-input').value = '';
    document.getElementById('series-filter').value = '';
    document.getElementById('department-filter').value = '';
    document.getElementById('gender-filter').value = ''; // ✅ ADD THIS
    displayStudents(allStudents);
}

// Display students in grid
function displayStudents(students) {
    const grid = document.getElementById('student-grid');
    if (!grid) {
        console.error('student-grid element not found');
        return;
    }
    
    grid.innerHTML = '';

    // FIX: Add defensive check here
    if (!students) {
        console.error('Students is null or undefined:', students);
        grid.innerHTML = '<div class="no-data">Error: Student data is null</div>';
        return;
    }

    if (!Array.isArray(students)) {
        console.error('Students is not an array:', students, typeof students);
        grid.innerHTML = '<div class="no-data">Error: Invalid student data format. Expected array, got ' + typeof students + '</div>';
        return;
    }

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
                <h4>${escapeHtml(student.name || 'N/A')}</h4>
                <span class="badge badge-success">Approved</span>
            </div>
            <div class="card-body">
                <div class="info-row">
                    <span class="info-label">Email:</span>
                    <span class="info-value">${escapeHtml(student.email || 'N/A')}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">Reg #:</span>
                    <span class="info-value">${escapeHtml(student.reg_number || 'N/A')}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">Department:</span>
                    <span class="info-value"><span class="dept-badge">${escapeHtml(student.department || 'N/A')}</span></span>
                </div>
                <!-- ADD GENDER DISPLAY -->
                <div class="info-row">
                    <span class="info-label">Gender:</span>
                    <span class="info-value">${escapeHtml(student.gender || 'Not Specified')}</span>
                </div>
                <div class="info-row">
                    <span class="info-label">Series:</span>
                    <span class="info-value"><span class="series-badge">${escapeHtml(student.series_code || 'N/A')}</span></span>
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
            if (button) button.click();
        });
    });
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    if (!text) return '';
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return String(text).replace(/[&<>"']/g, m => map[m]);
}

// Select a student
function selectStudent(id, name, email, regNumber, department, seriesCode, seriesId) {
    selectedStudent = { id, name, email, regNumber, department, seriesCode, seriesId };
    
    // Generate unique passcode and password
    generatedPasscode = generatePasscode(12);
    generatedPassword = generateStrongPassword(12);
    console.log('Generated passcode:', generatedPasscode);
    console.log('Generated password:', generatedPassword);
    
    // Update form fields
    document.getElementById('selected-student-id').value = id;
    document.getElementById('display-name').textContent = name;
    document.getElementById('display-email').textContent = email;
    document.getElementById('display-reg').textContent = regNumber;
    document.getElementById('display-dept').textContent = department;
    document.getElementById('display-series').textContent = seriesCode;

    // Display generated passcode
    document.getElementById('generated-passcode').textContent = generatedPasscode;
    document.getElementById('passcode-input').value = generatedPasscode;
    
    // Set hidden password fields
    document.getElementById('admin-password').value = generatedPassword;
    document.getElementById('confirm-password').value = generatedPassword;

    // Update summary
    document.getElementById('summary-name').textContent = name;
    document.getElementById('summary-email').textContent = email;
    document.getElementById('summary-series').textContent = seriesCode;
    document.getElementById('summary-passcode').textContent = generatedPasscode;

    // Highlight selected card
    document.querySelectorAll('.student-card').forEach(card => card.classList.remove('selected'));
    const selectedCard = document.querySelector(`[data-student-id="${id}"]`);
    if (selectedCard) selectedCard.classList.add('selected');

    // Show step 2
    document.getElementById('step-1').style.display = 'none';
    document.getElementById('admin-form').classList.add('show');

    // Scroll to form
    setTimeout(() => {
        document.getElementById('admin-form').scrollIntoView({ behavior: 'smooth' });
    }, 100);
}

// Copy passcode to clipboard
function copyPasscodeToClipboard() {
    if (!generatedPasscode) {
        alert('No passcode generated yet');
        return;
    }
    
    navigator.clipboard.writeText(generatedPasscode).then(() => {
        const btn = event.target;
        const originalText = btn.textContent;
        btn.textContent = '✓ Copied!';
        setTimeout(() => {
            btn.textContent = originalText;
        }, 2000);
    }).catch(() => {
        alert('Failed to copy passcode. Please try again.');
    });
}

// Copy credential to clipboard
function copyCredential(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const text = element.textContent;
    navigator.clipboard.writeText(text).then(() => {
        const btn = event.target;
        const originalText = btn.textContent;
        btn.textContent = '✓ Copied!';
        setTimeout(() => {
            btn.textContent = originalText;
        }, 2000);
    }).catch(() => {
        alert('Failed to copy. Please try again.');
    });
}

// Show success screen
function showSuccessScreen(adminName, adminEmail, adminRole, adminDepartment) {
    document.getElementById('form-container').style.display = 'none';
    document.getElementById('success-container').style.display = 'block';
    
    document.getElementById('success-name').textContent = adminName;
    document.getElementById('success-email').textContent = adminEmail;
    document.getElementById('success-role').textContent = adminRole === 'super_admin' ? 'Super Admin' : 'Regular Admin';
    document.getElementById('success-department').textContent = adminDepartment || 'N/A';
    
    document.getElementById('share-email').textContent = adminEmail;
    document.getElementById('share-passcode').textContent = generatedPasscode;
    document.getElementById('share-password').textContent = generatedPassword;
    
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ✅ Create another admin
function createAnother() {
    document.getElementById('success-container').style.display = 'none';
    document.getElementById('form-container').style.display = 'block';
    document.getElementById('step-1').style.display = 'block';
    document.getElementById('admin-form').classList.remove('show');
    document.getElementById('admin-form').reset();
    selectedStudent = null;
    generatedPasscode = null;
    generatedPassword = null;
    clearFilters();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Back to student selection
function backToStudentSelection() {
    selectedStudent = null;
    generatedPasscode = null;
    generatedPassword = null;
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
    const departmentGroup = document.getElementById('department-group');
    const seriesGroup = document.getElementById('series-group');
    
    if (role === 'admin') {
        departmentGroup.style.display = 'block';
        seriesGroup.style.display = 'none';
        document.getElementById('admin-department').required = true;
        document.getElementById('admin-series').required = false;
    } else if (role === 'super_admin') {
        departmentGroup.style.display = 'none';
        seriesGroup.style.display = 'block';
        document.getElementById('admin-department').required = false;
        document.getElementById('admin-series').required = true;
    }
}

// Toggle password visibility
function togglePasswordVisibility() {
    const input = document.getElementById('admin-password');
    const button = event.target;
    if (!input) return;
    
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

    if (!password || !fill || !text) return;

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

    if (!error) return;

    if (confirm && password !== confirm) {
        error.style.display = 'block';
    } else {
        error.style.display = 'none';
    }
}

// Populate series dropdown in admin form
function populateSeriesDropdown(series) {
    const select = document.getElementById('admin-series');
    if (!select) {
        console.error('admin-series element not found');
        return;
    }
    
    while (select.options.length > 1) {
        select.remove(1);
    }
    
    if (!Array.isArray(series)) {
        console.error('Series is not an array:', series);
        return;
    }
    
    series.forEach(s => {
        const option = document.createElement('option');
        option.value = s.id;
        option.textContent = `${s.series_code} - ${s.name}`;
        select.appendChild(option);
    });
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM Content Loaded - Starting initialization');
    
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('input', applyFilters);
    }
    
    // Load students
    loadApprovedStudents();
    
    const genderFilter = document.getElementById('gender-filter');
    if (genderFilter) {
        genderFilter.addEventListener('change', applyFilters);
    }
});