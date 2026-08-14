// API Base URL
const API_BASE = 'http://localhost:5000/api';

// DOM Elements
const buildBtn = document.getElementById('build-btn');
const askBtn = document.getElementById('ask-btn');
const questionInput = document.getElementById('question-input');
const useLlmCheckbox = document.getElementById('use-llm-checkbox');
const buildStatus = document.getElementById('build-status');
const loading = document.getElementById('loading');
const resultsContainer = document.getElementById('results-container');
const errorContainer = document.getElementById('error-container');
const docsList = document.getElementById('docs-list');

// Upload elements
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const uploadProgress = document.getElementById('upload-progress');
const uploadStatus = document.getElementById('upload-status');
const progressFill = document.getElementById('progress-fill');
const uploadResult = document.getElementById('upload-result');
const pasteArea = document.getElementById('paste-area');
const docNameInput = document.getElementById('doc-name');
const pasteBtn = document.getElementById('paste-btn');
const pasteStatus = document.getElementById('paste-status');
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadStatus();
    loadDocuments();
    setupEventListeners();
    
    buildBtn.addEventListener('click', buildKG);
    askBtn.addEventListener('click', askQuestion);
    questionInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            askQuestion();
        }
    });
});

/**
 * Setup event listeners for upload
 */
function setupEventListeners() {
    // Tab switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            const tabId = e.target.getAttribute('data-tab');
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            e.target.classList.add('active');
            document.getElementById(tabId).classList.add('active');
        });
    });
    
    // File upload drag and drop
    dropZone.addEventListener('click', () => fileInput.click());
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
    
    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        handleFiles(e.dataTransfer.files);
    });
    
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });
    
    // Paste text
    pasteBtn.addEventListener('click', addPastedDocument);
}

/**
 * Handle file uploads
 */
async function handleFiles(files) {
    if (files.length === 0) return;
    
    const SUPPORTED_FORMATS = ['.txt', '.pdf', '.docx', '.doc', '.md', '.odt'];
    
    uploadProgress.classList.remove('hidden');
    uploadResult.classList.add('hidden');
    
    let successCount = 0;
    let errorCount = 0;
    const errors = [];
    
    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        const fileExt = '.' + file.name.split('.').pop().toLowerCase();
        
        if (!SUPPORTED_FORMATS.includes(fileExt)) {
            errorCount++;
            errors.push(`${file.name} - Unsupported format`);
            continue;
        }
        
        try {
            uploadStatus.textContent = `Uploading ${i + 1}/${files.length}: ${file.name}...`;
            progressFill.style.width = `${((i + 1) / files.length) * 100}%`;
            
            const formData = new FormData();
            formData.append('file', file);
            
            const response = await fetch(`${API_BASE}/upload-document`, {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (response.ok) {
                successCount++;
            } else {
                errorCount++;
                errors.push(`${file.name} - ${data.error}`);
            }
        } catch (error) {
            console.error('Error uploading file:', error);
            errorCount++;
            errors.push(`${file.name} - ${error.message}`);
        }
    }
    
    uploadProgress.classList.add('hidden');
    
    // Show result
    uploadResult.classList.remove('hidden');
    if (errorCount === 0) {
        uploadResult.innerHTML = `<div class="upload-result success">✓ Successfully uploaded and processed ${successCount} file(s)!</div>`;
    } else {
        let resultHTML = `<div class="upload-result error">`;
        resultHTML += `<strong>Uploaded: ${successCount}, Failed: ${errorCount}</strong>`;
        if (errors.length > 0) {
            resultHTML += `<ul>`;
            errors.forEach(err => {
                resultHTML += `<li>${err}</li>`;
            });
            resultHTML += `</ul>`;
        }
        resultHTML += `</div>`;
        uploadResult.innerHTML = resultHTML;
    }
    
    // Reload documents list
    setTimeout(loadDocuments, 500);
}

/**
 * Add pasted text document
 */
async function addPastedDocument() {
    const text = pasteArea.value.trim();
    const docName = docNameInput.value.trim();
    
    if (!text) {
        showPasteStatus('Please paste some text content', 'error');
        return;
    }
    
    if (!docName) {
        showPasteStatus('Please enter a document name', 'error');
        return;
    }
    
    pasteBtn.disabled = true;
    
    try {
        const response = await fetch(`${API_BASE}/add-text-document`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: docName,
                content: text
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showPasteStatus(`✓ Document "${docName}" added successfully!`, 'success');
            pasteArea.value = '';
            docNameInput.value = 'pasted_content.txt';
            setTimeout(loadDocuments, 500);
        } else {
            showPasteStatus(`Error: ${data.error}`, 'error');
        }
    } catch (error) {
        showPasteStatus(`Error: ${error.message}`, 'error');
    } finally {
        pasteBtn.disabled = false;
    }
}

/**
 * Show paste status message
 */
function showPasteStatus(message, type) {
    pasteStatus.textContent = message;
    pasteStatus.className = `status-message ${type}`;
}

/**
 * Load system status
 */
async function loadStatus() {
    try {
        const response = await fetch(`${API_BASE}/status`);
        const data = await response.json();
        
        const kgStatus = document.getElementById('kg-status');
        const entitiesCount = document.getElementById('entities-count');
        const relationsCount = document.getElementById('relations-count');
        
        if (data.kg_loaded) {
            kgStatus.textContent = '✓ Loaded';
            kgStatus.className = 'status-value';
            kgStatus.style.color = '#10b981';
        } else {
            kgStatus.textContent = '✗ Not loaded';
            kgStatus.className = 'status-value';
            kgStatus.style.color = '#ef4444';
        }
        
        entitiesCount.textContent = data.entities_count;
        relationsCount.textContent = data.relations_count;
    } catch (error) {
        console.error('Error loading status:', error);
    }
}

/**
 * Load available documents
 */
async function loadDocuments() {
    try {
        const response = await fetch(`${API_BASE}/documents`);
        const data = await response.json();
        
        if (data.documents && data.documents.length > 0) {
            docsList.innerHTML = data.documents
                .map(doc => `<span>📄 ${doc}</span>`)
                .join('');
        } else {
            docsList.innerHTML = '<p>No documents found in data/sample_docs/</p>';
        }
    } catch (error) {
        console.error('Error loading documents:', error);
        docsList.innerHTML = '<p>Error loading documents</p>';
    }
}

/**
 * Build Knowledge Graph
 */
async function buildKG() {
    buildBtn.disabled = true;
    buildStatus.textContent = 'Building knowledge graph...';
    buildStatus.className = 'status-message';
    
    try {
        const response = await fetch(`${API_BASE}/build-kg`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (response.ok) {
            buildStatus.textContent = `✓ Success! Processed ${data.chunks_count} chunks. Found ${data.entities_count} entities and ${data.relations_count} relations.`;
            buildStatus.className = 'status-message success';
            
            // Reload status after short delay
            setTimeout(loadStatus, 500);
        } else {
            buildStatus.textContent = `✗ Error: ${data.error}`;
            buildStatus.className = 'status-message error';
        }
    } catch (error) {
        buildStatus.textContent = `✗ Error: ${error.message}`;
        buildStatus.className = 'status-message error';
    } finally {
        buildBtn.disabled = false;
    }
}

/**
 * Ask a question
 */
async function askQuestion() {
    const question = questionInput.value.trim();
    
    if (!question) {
        showError('Please enter a question');
        return;
    }
    
    askBtn.disabled = true;
    loading.classList.remove('hidden');
    resultsContainer.classList.add('hidden');
    errorContainer.classList.add('hidden');
    
    try {
        const response = await fetch(`${API_BASE}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                question: question,
                use_llm: useLlmCheckbox.checked
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displayResults(data);
        } else {
            showError(data.error || 'An error occurred');
        }
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        askBtn.disabled = false;
        loading.classList.add('hidden');
    }
}

/**
 * Display results - Show ONLY the answer
 */
function displayResults(data) {
    // Display answer if available
    const answerSection = document.querySelector('#answer-section');
    const answerContent = document.getElementById('answer-content');
    
    if (data.answer) {
        answerContent.textContent = data.answer;
        answerSection.classList.remove('hidden');
    } else if (data.answer_error) {
        answerContent.innerHTML = `<em>Could not generate answer: ${data.answer_error}</em>`;
        answerSection.classList.remove('hidden');
    } else {
        answerSection.classList.add('hidden');
    }
    
    // Hide retrieval summary and context sections
    const summaryCard = document.querySelector('.result-card:first-of-type');
    const contextCard = document.querySelector('.result-card:last-of-type');
    
    if (summaryCard) summaryCard.classList.add('hidden');
    if (contextCard) contextCard.classList.add('hidden');
    
    // Show results
    resultsContainer.classList.remove('hidden');
}

/**
 * Show error message
 */
function showError(message) {
    const errorMessage = document.getElementById('error-message');
    errorMessage.textContent = message;
    errorContainer.classList.remove('hidden');
    resultsContainer.classList.add('hidden');
}

/**
 * Refresh status periodically (optional)
 */
setInterval(loadStatus, 10000);
