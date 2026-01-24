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
    whisperModel: document.getElementById('whisperModel'),
    processBtn: document.getElementById('processBtn'),
    processingStatus: document.getElementById('processingStatus'),
    logContainer: document.getElementById('logContainer'),
    resultsSection: document.getElementById('resultsSection'),
    resultsGrid: document.getElementById('resultsGrid')
};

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
        alert('Invalid file format. Please select a video or audio file.');
        return;
    }

    // Validate file size (500 MB)
    const maxSize = 500 * 1024 * 1024 * 1024; // 500 MB in bytes
    if (file.size > maxSize) {
        alert('File is too large. Maximum size is 500 MB.');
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
        const response = await fetch('/validate-token', {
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
        const response = await fetch('/validate-token', {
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
    } else {
        elements.ollamaToken.disabled = true;
        elements.ollamaModel.disabled = true;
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
    }

    try {
        state.isProcessing = true;
        updateProcessButton();
        elements.processBtn.querySelector('.btn-text').style.display = 'none';
        elements.processBtn.querySelector('.btn-spinner').style.display = 'inline-block';
        elements.processingStatus.style.display = 'flex'; // Show processing status

        // Upload file
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!data.success) {
            addLog('ERROR: ' + data.error, 'error');
            resetProcessButton();
            return;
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
    state.eventSource = new EventSource('/logs');

    state.eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        switch (data.type) {
            case 'log':
                addLog(data.message);
                break;

            case 'complete':
                addLog('═'.repeat(50), 'success');
                addLog('PROCESS COMPLETED SUCCESSFULLY', 'success');
                addLog('═'.repeat(50), 'success');
                resetProcessButton();
                state.eventSource.close();
                loadResults();
                break;

            case 'error':
                addLog('Processing failed. Check logs for details.', 'error');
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
        const response = await fetch('/results');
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
        <a href="${file.url}" class="btn-download" download>Download</a>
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

// ==================== INITIALIZATION ====================

// Validate pre-loaded tokens on page load
async function validatePreloadedTokens() {
    // Validate HF token if present
    const hfTokenValue = elements.hfToken.value.trim();
    if (hfTokenValue) {
        try {
            const response = await fetch('/validate-token', {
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
            const response = await fetch('/validate-token', {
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

// Update process button on page load
updateProcessButton();

// Check if already processing on page load
fetch('/status')
    .then(res => res.json())
    .then(data => {
        if (data.processing) {
            state.isProcessing = true;
            updateProcessButton();
            elements.processBtn.querySelector('.btn-text').style.display = 'none';
            elements.processBtn.querySelector('.btn-spinner').style.display = 'inline-block';
            elements.processingStatus.style.display = 'block';
            startLogStream();
        }
    })
    .catch(err => console.error('Error checking status:', err));
