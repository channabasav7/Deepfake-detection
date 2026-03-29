// API Configuration
const API_BASE_URL = 'http://localhost:8000/api/v1';

// DOM Elements
const detectTab = document.querySelector('[data-tab="detect"]');
const uploadTab = document.querySelector('[data-tab="upload"]');
const detectTabContent = document.getElementById('detect-tab');
const uploadTabContent = document.getElementById('upload-tab');
const detectForm = document.getElementById('detect-form');
const uploadForm = document.getElementById('upload-form');
const fileUploadArea = document.getElementById('file-upload-area');
const mediaFileInput = document.getElementById('media-file');
const fileName = document.getElementById('file-name');
const resultsContainer = document.getElementById('results-container');
const resultContent = document.getElementById('result-content');
const closeResultsBtn = document.getElementById('close-results');
const toastContainer = document.getElementById('toast-container');

// Tab Switching
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');

    // Hide results when switching tabs
    hideResults();
}

detectTab.addEventListener('click', () => switchTab('detect'));
uploadTab.addEventListener('click', () => switchTab('upload'));

// File Upload Area
fileUploadArea.addEventListener('click', () => {
    mediaFileInput.click();
});

fileUploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    fileUploadArea.classList.add('dragover');
});

fileUploadArea.addEventListener('dragleave', () => {
    fileUploadArea.classList.remove('dragover');
});

fileUploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    fileUploadArea.classList.remove('dragover');
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        mediaFileInput.files = files;
        updateFileName(files[0].name);
    }
});

mediaFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        updateFileName(e.target.files[0].name);
    }
});

function updateFileName(name) {
    fileName.textContent = name;
    fileUploadArea.classList.add('has-file');
}

// Detect Form Submission
detectForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const url = document.getElementById('media-url').value;
    const platform = document.getElementById('platform').value;
    const uploadDate = document.getElementById('upload-date').value;

    if (!url) {
        showToast('Please enter a valid URL', 'error');
        return;
    }

    const submitBtn = detectForm.querySelector('.btn-primary');
    setLoading(submitBtn, true);

    try {
        const requestBody = {
            url: url,
            platform: platform !== 'unknown' ? platform : undefined,
            uploaded_at: uploadDate ? new Date(uploadDate).toISOString() : undefined
        };

        const response = await fetch(`${API_BASE_URL}/detect`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Failed to detect repost');
        }

        displayResults(data, 'detect');
        showToast('Analysis complete!', 'success');

    } catch (error) {
        console.error('Error:', error);
        showToast(error.message || 'Failed to detect repost. Please try again.', 'error');
    } finally {
        setLoading(submitBtn, false);
    }
});

// Upload Form Submission
uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const file = mediaFileInput.files[0];
    const platform = document.getElementById('upload-platform').value;
    const sourceUrl = document.getElementById('upload-source-url').value;
    const timestamp = document.getElementById('upload-timestamp').value;

    if (!file) {
        showToast('Please select a file', 'error');
        return;
    }

    if (!platform || !sourceUrl || !timestamp) {
        showToast('Please fill in all required fields', 'error');
        return;
    }

    const submitBtn = uploadForm.querySelector('.btn-primary');
    setLoading(submitBtn, true);

    try {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('platform', platform);
        formData.append('source_url', sourceUrl);
        formData.append('uploaded_at', new Date(timestamp).toISOString());

        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Failed to upload media');
        }

        showToast('Media uploaded successfully!', 'success');
        uploadForm.reset();
        fileName.textContent = '';
        fileUploadArea.classList.remove('has-file');

    } catch (error) {
        console.error('Error:', error);
        showToast(error.message || 'Failed to upload media. Please try again.', 'error');
    } finally {
        setLoading(submitBtn, false);
    }
});

// Display Results
function displayResults(data, type) {
    resultContent.innerHTML = '';

    if (type === 'detect') {
        // Repost Detection Results
        const isRepost = data.is_repost;
        const badgeClass = isRepost ? 'badge-repost' : 'badge-original';
        const badgeText = isRepost ? 'REPOST DETECTED' : 'ORIGINAL CONTENT';
        const message = isRepost 
            ? 'This media appears to be a repost. An earlier upload was found.'
            : 'No similar media found in database. This appears to be original content.';

        const resultHTML = `
            <div class="result-item">
                <h3>Detection Result</h3>
                <p>${message}</p>
                <span class="result-badge ${badgeClass}">${badgeText}</span>
            </div>
        `;
        resultContent.innerHTML += resultHTML;

        if (data.earliest_known_upload) {
            const earliestHTML = `
                <div class="result-item">
                    <h3>Earliest Known Upload</h3>
                    <p><strong>Platform:</strong> ${data.earliest_known_upload.platform || 'Unknown'}</p>
                    <p><strong>URL:</strong> <a href="${data.earliest_known_upload.url}" target="_blank" style="color: var(--primary-light); word-break: break-all;">${data.earliest_known_upload.url}</a></p>
                    <p><strong>Uploaded:</strong> ${formatDate(data.earliest_known_upload.uploaded_at)}</p>
                </div>
            `;
            resultContent.innerHTML += earliestHTML;
        }

        if (data.confidence_score !== undefined) {
            const confidencePercent = Math.round(data.confidence_score * 100);
            const confidenceHTML = `
                <div class="result-item">
                    <h3>Confidence Score</h3>
                    <div class="confidence-meter">
                        <p>${confidencePercent}% confidence</p>
                        <div class="confidence-bar">
                            <div class="confidence-fill" style="width: ${confidencePercent}%"></div>
                        </div>
                    </div>
                </div>
            `;
            resultContent.innerHTML += confidenceHTML;
        }

        if (data.timeline && data.timeline.length > 0) {
            const timelineHTML = `
                <div class="result-item">
                    <h3>Upload Timeline (${data.total_matches || data.timeline.length} matches found)</h3>
                    <div class="timeline">
                        ${data.timeline.map((item, index) => `
                            <div class="timeline-item">
                                <p><strong>${index === 0 ? '⭐ Earliest' : `#${index + 1}`}</strong></p>
                                <p><strong>Platform:</strong> ${item.platform || 'Unknown'}</p>
                                <p><strong>URL:</strong> <a href="${item.url}" target="_blank" style="color: var(--primary-light); word-break: break-all; font-size: 0.9rem;">${item.url}</a></p>
                                <p><strong>Date:</strong> ${formatDate(item.uploaded_at)}</p>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
            resultContent.innerHTML += timelineHTML;
        }

        if (data.similarity_distance !== undefined) {
            const similarityHTML = `
                <div class="result-item">
                    <h3>Similarity</h3>
                    <p>Similarity distance: ${data.similarity_distance}</p>
                    <p style="font-size: 0.9rem; color: var(--text-muted);">Lower values indicate higher similarity</p>
                </div>
            `;
            resultContent.innerHTML += similarityHTML;
        }
    }

    // Show results with animation
    resultsContainer.classList.add('show');
    resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// Hide Results
function hideResults() {
    resultsContainer.classList.remove('show');
}

closeResultsBtn.addEventListener('click', hideResults);

// Utility Functions
function setLoading(button, isLoading) {
    if (isLoading) {
        button.classList.add('loading');
        button.disabled = true;
    } else {
        button.classList.remove('loading');
        button.disabled = false;
    }
}

function formatDate(dateString) {
    if (!dateString) return 'Unknown';
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icon = type === 'success' ? '✓' : type === 'error' ? '✕' : '⚠';
    toast.innerHTML = `
        <span style="font-size: 1.2rem;">${icon}</span>
        <span>${message}</span>
    `;

    toastContainer.appendChild(toast);

    // Animate in
    setTimeout(() => {
        toast.style.opacity = '1';
    }, 10);

    // Remove after 5 seconds
    setTimeout(() => {
        toast.classList.add('hide');
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 5000);
}

// Set default upload timestamp to now
document.getElementById('upload-timestamp').value = new Date().toISOString().slice(0, 16);

// Initialize
console.log('Media Provenance System Frontend Loaded');

