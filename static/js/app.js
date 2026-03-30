// ==================== GLOBAL STATE ====================

const state = {
    selectedFile: null,
    isProcessing: false,
    eventSource: null
};

// ==================== DOM ELEMENTS ====================

const elements = {
    dropZone: document.getElementById('dropZone'),
    fileInput: document.getElementById('fileInput'),
    fileInfo: document.getElementById('fileInfo'),
    fileName: document.getElementById('fileName'),
    clearFile: document.getElementById('clearFile'),
    hfToken: document.getElementById('hfToken'),
    hfIndicator: document.getElementById('hfIndicator'),
    ollamaToken: document.getElementById('ollamaToken'),
    ollamaIndicator: document.getElementById('ollamaIndicator'),
    generateMinutes: document.getElementById('generateMinutes'),
    ollamaModel: document.getElementById('ollamaModel'),
    minutesTemplate: document.getElementById('minutesTemplate'),
    whisperModel: document.getElementById('whisperModel'),
    processBtn: document.getElementById('processBtn'),
    processingStatus: document.getElementById('processingStatus'),
    logContainer: document.getElementById('logContainer'),
    resultsSection: document.getElementById('resultsSection'),
    resultsGrid: document.getElementById('resultsGrid'),
    userFilesList: document.getElementById('userFilesList'),
    refreshFilesBtn: document.getElementById('refreshFilesBtn')
};

// ==================== USER FILES MANAGEMENT ====================

async function loadUserFiles() {
    try {
        const response = await fetch('/api/files');
        const data = await response.json();

        if (!data.success) {
            console.error('Error loading files:', data.error);
            return;
        }

        elements.userFilesList.innerHTML = '';

        if (data.files.length === 0) {
            elements.userFilesList.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center">${window.i18n.no_files_found || 'No files found.'}</td>
                </tr>
            `;
            return;
        }

        data.files.forEach(file => {
            const row = document.createElement('tr');
            
            const date = new Date(file.created_at).toLocaleString();
            const size = formatBytes(file.size);

            row.innerHTML = `
                <td><span class="file-name-cell">${file.name}</span></td>
                <td>${size}</td>
                <td>${date}</td>
                <td>
                    <div class="file-actions">
                        <a href="${file.url}" class="btn btn-secondary btn-sm" download>${window.i18n.download}</a>
                        <button class="btn btn-danger btn-sm delete-file-btn" data-filename="${file.name}">×</button>
                    </div>
                </td>
            `;
            elements.userFilesList.appendChild(row);
        });

        // Add event listeners to delete buttons
        document.querySelectorAll('.delete-file-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const filename = e.target.getAttribute('data-filename');
                if (confirm(window.i18n.delete_file_confirm)) {
                    deleteFile(filename);
                }
            });
        });

    } catch (error) {
        console.error('Error in loadUserFiles:', error);
    }
}

async function deleteFile(filename) {
    try {
        const response = await fetch(`/api/files/${filename}`, {
            method: 'DELETE'
        });
        const data = await response.json();

        if (data.success) {
            loadUserFiles();
        } else {
            alert('Error deleting file: ' + (data.error.message || data.error));
        }
    } catch (error) {
        console.error('Error deleting file:', error);
    }
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

elements.refreshFilesBtn.addEventListener('click', loadUserFiles);

// ==================== FILE UPLOAD HANDLERS ====================

// Click to upload
elements.dropZone.addEventListener('click', () => {
    elements.fileInput.click();
});

// File input change
elements.fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        handleFileSelect(file);
    }
});

// Drag and drop
elements.dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    elements.dropZone.classList.add('drag-over');
});

elements.dropZone.addEventListener('dragleave', () => {
    elements.dropZone.classList.remove('drag-over');
});

elements.dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    elements.dropZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) {
        handleFileSelect(file);
    }
});

// Clear file
elements.clearFile.addEventListener('click', (e) => {
    e.stopPropagation();
    clearFile();
});

function handleFileSelect(file) {
    // Validate file type
    const allowedExtensions = ['mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm', 'wav', 'mp3', 'ogg', 'flac', 'm4a'];
    const fileExt = file.name.split('.').pop().toLowerCase();

    if (!allowedExtensions.includes(fileExt)) {
        alert(window.i18n.invalid_file_format);
        return;
    }

    // Validate file size (5 GB)
    const maxSize = 5 * 1024 * 1024 * 1024; // 5 GB in bytes
    if (file.size > maxSize) {
        alert(window.i18n.file_too_large);
        return;
    }

    state.selectedFile = file;
    elements.fileName.textContent = file.name;
    elements.dropZone.style.display = 'none';
    elements.fileInfo.style.display = 'flex';

    updateProcessButton();
}

function clearFile() {
    state.selectedFile = null;
    elements.fileInput.value = '';
    elements.dropZone.style.display = 'block';
    elements.fileInfo.style.display = 'none';
    updateProcessButton();
}

// ==================== TOKEN VALIDATION ====================

// Real-time HF token validation
elements.hfToken.addEventListener('input', async () => {
    const token = elements.hfToken.value.trim();

    if (!token) {
        elements.hfIndicator.textContent = '';
        elements.hfIndicator.className = 'token-indicator';
        updateProcessButton();
        return;
    }

    try {
        const response = await fetch('/api/validate-token', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                type: 'hf',
                value: token
            })
        });

        const data = await response.json();

        if (data.valid) {
            elements.hfIndicator.textContent = '✓';
            elements.hfIndicator.className = 'token-indicator valid';
        } else {
            elements.hfIndicator.textContent = '✗';
            elements.hfIndicator.className = 'token-indicator invalid';
        }
    } catch (error) {
        console.error('Error validating token:', error);
    }

    updateProcessButton();
});

// Real-time Ollama token validation
elements.ollamaToken.addEventListener('input', async () => {
    const token = elements.ollamaToken.value.trim();

    if (!token) {
        elements.ollamaIndicator.textContent = '';
        elements.ollamaIndicator.className = 'token-indicator';
        return;
    }

    try {
        const response = await fetch('/api/validate-token', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                type: 'ollama',
                value: token
            })
        });

        const data = await response.json();

        if (data.valid) {
            elements.ollamaIndicator.textContent = '✓';
            elements.ollamaIndicator.className = 'token-indicator valid';
        } else {
            elements.ollamaIndicator.textContent = '✗';
            elements.ollamaIndicator.className = 'token-indicator invalid';
        }
    } catch (error) {
        console.error('Error validating token:', error);
    }
});

// ==================== CHECKBOX HANDLERS ====================

elements.generateMinutes.addEventListener('change', () => {
    const isChecked = elements.generateMinutes.checked;

    if (isChecked) {
        elements.ollamaToken.disabled = false;
        elements.ollamaModel.disabled = false;
        elements.minutesTemplate.disabled = false;
    } else {
        elements.ollamaToken.disabled = true;
        elements.ollamaModel.disabled = true;
        elements.minutesTemplate.disabled = true;
        elements.minutesTemplate.value = '';
    }
});

// ==================== PROCESS BUTTON ====================

function updateProcessButton() {
    const hasFile = state.selectedFile !== null;
    const hasValidHfToken = elements.hfIndicator.classList.contains('valid');

    elements.processBtn.disabled = !hasFile || !hasValidHfToken || state.isProcessing;
}

elements.processBtn.addEventListener('click', async () => {
    if (state.isProcessing) return;

    // Clear previous results
    elements.resultsSection.style.display = 'none';
    clearLog();

    // Create form data
    const formData = new FormData();
    formData.append('file', state.selectedFile);
    formData.append('hf_token', elements.hfToken.value.trim());
    formData.append('whisper_model', elements.whisperModel.value);
    formData.append('generate_minutes', elements.generateMinutes.checked);

    if (elements.generateMinutes.checked) {
        formData.append('ollama_token', elements.ollamaToken.value.trim());
        formData.append('ollama_model', elements.ollamaModel.value);
        if (elements.minutesTemplate.files[0]) {
            formData.append('minutes_template', elements.minutesTemplate.files[0]);
        }
    }

    // Add additional notification emails
    if (additionalEmails.length > 0) {
        formData.append('additional_emails', JSON.stringify(additionalEmails));
    }

    try {
        state.isProcessing = true;
        updateProcessButton();
        elements.processBtn.querySelector('.btn-text').style.display = 'none';
        elements.processBtn.querySelector('.btn-spinner').style.display = 'inline-block';
        elements.processingStatus.style.display = 'flex'; // Show processing status

        // Upload file
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!data.success) {
            addLog('ERROR: ' + data.error, 'error');
            resetProcessButton();
            return;
        }

        // Show queue position in the log
        if (data.queue_position <= 2) {
            addLog(window.i18n.queue_position_immediate, 'success');
        } else {
            addLog(window.i18n.queue_position_waiting.replace('{position}', data.queue_position));
        }

        // Start listening to logs
        startLogStream();

    } catch (error) {
        console.error('Error uploading file:', error);
        addLog('ERROR: ' + error.message, 'error');
        resetProcessButton();
    }
});

function resetProcessButton() {
    state.isProcessing = false;
    updateProcessButton();
    elements.processBtn.querySelector('.btn-text').style.display = 'inline';
    elements.processBtn.querySelector('.btn-spinner').style.display = 'none';
    elements.processingStatus.style.display = 'none'; // Hide processing status
}

// ==================== LOG STREAMING ====================

function startLogStream() {
    // Close existing connection if any
    if (state.eventSource) {
        state.eventSource.close();
    }

    // Create new EventSource for Server-Sent Events
    state.eventSource = new EventSource('/api/logs');

    state.eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        switch (data.type) {
            case 'log':
                addLog(data.message);
                break;

            case 'complete':
                addLog('═'.repeat(50), 'success');
                addLog(window.i18n.process_completed, 'success');
                addLog('═'.repeat(50), 'success');
                resetProcessButton();
                state.eventSource.close();
                loadResults();
                loadUserFiles(); // Refresh files list
                break;

            case 'error':
                addLog(window.i18n.process_failed, 'error');
                resetProcessButton();
                state.eventSource.close();
                break;

            case 'keepalive':
                // Do nothing, just keep connection alive
                break;
        }
    };

    state.eventSource.onerror = (error) => {
        console.error('EventSource error:', error);
        state.eventSource.close();
        resetProcessButton();
    };
}

// ==================== LOG MANAGEMENT ====================

function clearLog() {
    elements.logContainer.innerHTML = '';
}

function addLog(message, type = 'normal') {
    const logEntry = document.createElement('div');
    logEntry.className = 'log-entry';

    if (type === 'error') {
        logEntry.classList.add('error');
    } else if (type === 'success') {
        logEntry.classList.add('success');
    }

    // Extract timestamp if present
    const timestampMatch = message.match(/^\[(\d{2}:\d{2}:\d{2})\]\s*(.+)$/);

    if (timestampMatch) {
        const timeSpan = document.createElement('span');
        timeSpan.className = 'log-time';
        timeSpan.textContent = `[${timestampMatch[1]}]`;

        const messageSpan = document.createElement('span');
        messageSpan.className = 'log-message';
        messageSpan.textContent = timestampMatch[2];

        logEntry.appendChild(timeSpan);
        logEntry.appendChild(messageSpan);
    } else {
        const timeSpan = document.createElement('span');
        timeSpan.className = 'log-time';
        timeSpan.textContent = '[--:--:--]';

        const messageSpan = document.createElement('span');
        messageSpan.className = 'log-message';
        messageSpan.textContent = message;

        logEntry.appendChild(timeSpan);
        logEntry.appendChild(messageSpan);
    }

    elements.logContainer.appendChild(logEntry);

    // Auto-scroll to bottom
    elements.logContainer.scrollTop = elements.logContainer.scrollHeight;
}

// ==================== RESULTS LOADING ====================

async function loadResults() {
    try {
        const response = await fetch('/api/results');
        const data = await response.json();

        if (!data.success) {
            console.error('No results available');
            return;
        }

        // Show results section
        elements.resultsSection.style.display = 'block';

        // Clear previous results
        elements.resultsGrid.innerHTML = '';

        // Add result cards
        data.files.forEach(file => {
            const card = createResultCard(file);
            elements.resultsGrid.appendChild(card);
        });

    } catch (error) {
        console.error('Error loading results:', error);
    }
}

function createResultCard(file) {
    const card = document.createElement('div');
    card.className = 'result-card';

    const icon = getFileIcon(file.type);

    card.innerHTML = `
        <div class="result-icon">${icon}</div>
        <div class="result-type">${file.type}</div>
        <div class="result-name">${file.name}</div>
        <a href="${file.url}" class="btn-download" download>${window.i18n.download}</a>
    `;

    return card;
}

function getFileIcon(type) {
    const icons = {
        'MP3 Audio': '🎵',
        'WAV Audio': '🎵',
        'Diarization CSV': '📊',
        'Transcription TXT': '📝',
        'AI Minutes': '🤖'
    };

    return icons[type] || '📄';
}

// ==================== NOTIFICATION EMAILS ====================

const additionalEmails = [];

const emailInput = document.getElementById('additionalEmailInput');
const addEmailBtn = document.getElementById('addEmailBtn');
const emailsList = document.getElementById('notificationEmailsList');

function renderAdditionalEmails() {
    // Remove all extra email items (keep the owner item at index 0)
    const extras = emailsList.querySelectorAll('.notification-email-extra');
    extras.forEach(el => el.remove());

    additionalEmails.forEach((email, idx) => {
        const item = document.createElement('div');
        item.className = 'notification-email-item notification-email-extra';
        item.innerHTML = `
            <span class="email-icon">✉️</span>
            <span class="email-text">${email}</span>
            <button class="notification-email-remove" data-idx="${idx}" title="Remove">×</button>
        `;
        emailsList.appendChild(item);
    });

    emailsList.querySelectorAll('.notification-email-remove').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.getAttribute('data-idx'), 10);
            additionalEmails.splice(idx, 1);
            renderAdditionalEmails();
        });
    });
}

addEmailBtn.addEventListener('click', () => {
    const value = emailInput.value.trim();
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailRegex.test(value)) {
        alert(window.i18n.invalid_email);
        return;
    }

    if (additionalEmails.includes(value)) {
        alert(window.i18n.email_already_added);
        return;
    }

    additionalEmails.push(value);
    emailInput.value = '';
    renderAdditionalEmails();
});

emailInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
        e.preventDefault();
        addEmailBtn.click();
    }
});

// ==================== INITIALIZATION ====================

// Validate pre-loaded tokens on page load
async function validatePreloadedTokens() {
    // Validate HF token if present
    const hfTokenValue = elements.hfToken.value.trim();
    if (hfTokenValue) {
        try {
            const response = await fetch('/api/validate-token', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    type: 'hf',
                    value: hfTokenValue
                })
            });
            const data = await response.json();
            if (data.valid) {
                elements.hfIndicator.textContent = '✓';
                elements.hfIndicator.className = 'token-indicator valid';
            } else {
                elements.hfIndicator.textContent = '✗';
                elements.hfIndicator.className = 'token-indicator invalid';
            }
        } catch (error) {
            console.error('Error validating HF token:', error);
        }
    }

    // Validate Ollama token if present
    const ollamaTokenValue = elements.ollamaToken.value.trim();
    if (ollamaTokenValue) {
        try {
            const response = await fetch('/api/validate-token', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    type: 'ollama',
                    value: ollamaTokenValue
                })
            });
            const data = await response.json();
            if (data.valid) {
                elements.ollamaIndicator.textContent = '✓';
                elements.ollamaIndicator.className = 'token-indicator valid';
                // If token is valid, enable the checkbox
                elements.generateMinutes.checked = false; // User can enable it manually
            } else {
                elements.ollamaIndicator.textContent = '✗';
                elements.ollamaIndicator.className = 'token-indicator invalid';
            }
        } catch (error) {
            console.error('Error validating Ollama token:', error);
        }
    }

    // Update process button after validation
    updateProcessButton();
}

// Run validations on page load
validatePreloadedTokens();
loadUserFiles(); // Load files on startup

// Update process button on page load
updateProcessButton();

