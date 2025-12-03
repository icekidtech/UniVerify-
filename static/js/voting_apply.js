// Candidate Application Form JavaScript

// ═════════════════════════════════════════════════════════════
// Photo Option Toggle
// ═════════════════════════════════════════════════════════════

function togglePhotoOption() {
    const selected = document.querySelector('input[name="photoOption"]:checked').value;
    const existingSection = document.getElementById('existingPhotoSection');
    const newSection = document.getElementById('newPhotoSection');
    
    if (selected === 'existing') {
        existingSection.style.display = 'block';
        newSection.style.display = 'none';
    } else {
        existingSection.style.display = 'none';
        newSection.style.display = 'block';
    }
}

// ═════════════════════════════════════════════════════════════
// Photo Upload & Preview
// ═════════════════════════════════════════════════════════════

const uploadArea = document.getElementById('uploadArea');
const photoFile = document.getElementById('photoFile');

uploadArea.addEventListener('click', () => photoFile.click());

uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.style.backgroundColor = '#F0F7FF';
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.style.backgroundColor = 'transparent';
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    const files = e.dataTransfer.files;
    if (files.length) {
        photoFile.files = files;
        previewPhoto();
    }
});

function previewPhoto() {
    const file = photoFile.files[0];
    if (!file) return;
    
    // Validate file size
    if (file.size > 5 * 1024 * 1024) {
        alert('File must be 5MB or less');
        photoFile.value = '';
        return;
    }
    
    const reader = new FileReader();
    reader.onload = (e) => {
        const previewImage = document.getElementById('previewImage');
        previewImage.src = e.target.result;
        
        uploadArea.style.display = 'none';
        document.getElementById('photoPreview').style.display = 'block';
    };
    reader.readAsDataURL(file);
}

function clearPhoto() {
    photoFile.value = '';
    document.getElementById('photoPreview').style.display = 'none';
    uploadArea.style.display = 'block';
}

// ═════════════════════════════════════════════════════════════
// Character Counter
// ═════════════════════════════════════════════════════════════

document.getElementById('bioText').addEventListener('input', (e) => {
    document.getElementById('charCount').textContent = e.target.value.length;
});

// ═════════════════════════════════════════════════════════════
// Form Submission
// ═════════════════════════════════════════════════════════════

async function submitApplication(e) {
    e.preventDefault();
    
    const bioText = document.getElementById('bioText').value;
    const useExistingPhoto = document.querySelector('input[name="photoOption"]:checked').value === 'existing';
    const agreeTerms = document.getElementById('agreeTerms').checked;
    
    if (!agreeTerms) {
        alert('Please confirm the terms');
        return;
    }
    
    // Build FormData
    const formData = new FormData();
    formData.append('bio_text', bioText);
    formData.append('use_existing_photo', useExistingPhoto);
    
    if (!useExistingPhoto && photoFile.files[0]) {
        formData.append('photo_file', photoFile.files[0]);
    }
    
    try {
        const response = await fetch(window.location.href, {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            const data = await response.json();
            alert(`✅ ${data.message}`);
            setTimeout(() => {
                window.history.back();
            }, 1500);
        } else {
            const error = await response.json();
            alert(`❌ Error: ${error.detail}`);
        }
    } catch (error) {
        alert(`❌ Network error: ${error.message}`);
    }
}