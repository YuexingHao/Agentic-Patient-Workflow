let allFiles = [];

document.addEventListener('DOMContentLoaded', function() {
    loadFiles();

    // Search functionality
    const searchInput = document.getElementById('searchInput');
    searchInput.addEventListener('input', function() {
        filterFiles(this.value);
    });
});

async function loadFiles() {
    const loadingMessage = document.getElementById('loadingMessage');
    const errorMessage = document.getElementById('errorMessage');
    const filesTable = document.getElementById('filesTable');
    const refreshSpinner = document.getElementById('refreshSpinner');

    loadingMessage.classList.remove('d-none');
    errorMessage.classList.add('d-none');
    filesTable.classList.add('d-none');
    refreshSpinner.classList.remove('d-none');

    try {
        const response = await fetch('/api/raw-bucket');

        if (!response.ok) {
            // Try to get error message from response
            let errorMsg = `HTTP ${response.status}: ${response.statusText}`;
            try {
                const errorData = await response.json();
                errorMsg = errorData.error || errorData.message || errorMsg;
            } catch (e) {
                // Response is not JSON, use status text
            }
            throw new Error(errorMsg);
        }

        const data = await response.json();

        if (data.files && Array.isArray(data.files)) {
            allFiles = data.files;
            displayFiles(allFiles);
            loadingMessage.classList.add('d-none');
            filesTable.classList.remove('d-none');

            // Show success message if files were loaded
            if (allFiles.length > 0) {
                showSuccessMessage(`Loaded ${allFiles.length} file${allFiles.length !== 1 ? 's' : ''} successfully`);
            }
        } else if (data.error) {
            throw new Error(data.error);
        } else {
            throw new Error('Invalid response format: missing files array');
        }
    } catch (error) {
        loadingMessage.classList.add('d-none');
        let errorText = `Error loading files: ${error.message}`;

        // Provide more helpful error messages
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            errorText = 'Network error: Could not connect to server. Please check your connection and try again.';
        } else if (error.message.includes('404')) {
            errorText = 'Endpoint not found. The server may have been updated. Please refresh the page.';
        } else if (error.message.includes('500')) {
            errorText = 'Server error: The server encountered an issue. Please try again later or contact support.';
        } else if (error.message.includes('S3 storage not configured')) {
            errorText = 'Configuration error: S3 storage is not properly configured. Please contact the administrator.';
        }

        errorMessage.innerHTML = `
            <div class="d-flex align-items-center">
                <strong class="me-2">✗</strong>
                <span>${errorText}</span>
            </div>
            <button class="btn btn-sm btn-outline-danger mt-2" onclick="loadFiles()">Retry</button>
        `;
        errorMessage.classList.remove('d-none');
    } finally {
        refreshSpinner.classList.add('d-none');
    }
}

function displayFiles(files) {
    const tbody = document.getElementById('filesTableBody');
    const fileCount = document.getElementById('fileCount');

    tbody.innerHTML = '';

    if (files.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">No files found</td></tr>';
        fileCount.textContent = '0 files';
        return;
    }

    files.forEach(file => {
        const row = document.createElement('tr');
        const filename = file.key ? file.key.split('/').pop() : 'Unknown';
        const size = formatFileSize(file.size || 0);
        let lastModified = 'Unknown';
        try {
            if (file.last_modified) {
                lastModified = new Date(file.last_modified).toLocaleString();
            }
        } catch (e) {
            lastModified = file.last_modified || 'Unknown';
        }

        // Get category from file object or extract from key
        const category = file.category || (file.key ? file.key.split('/')[0] : 'Unknown');
        const categoryDisplay = formatCategoryName(category);

        const s3Key = escapeHtml(file.key || '');
        const processingStatus = file.processing_status || PROCESSING_STATUS.PENDING;

        // Determine button states
        const canProcess = processingStatus === PROCESSING_STATUS.PENDING || processingStatus === PROCESSING_STATUS.FAILED;
        const isProcessing = processingStatus === PROCESSING_STATUS.PROCESSING;
        const isCompleted = processingStatus === PROCESSING_STATUS.COMPLETE;

        // Status badge
        let statusBadge = '';
        if (isProcessing) {
            statusBadge = '<span class="badge bg-warning text-dark">Processing</span>';
        } else if (isCompleted) {
            statusBadge = '<span class="badge bg-success">Complete</span>';
        } else if (processingStatus === PROCESSING_STATUS.FAILED) {
            statusBadge = '<span class="badge bg-danger">Failed</span>';
        } else {
            statusBadge = '<span class="badge bg-secondary">Pending</span>';
        }

        row.innerHTML = `
            <td><code>${escapeHtml(filename)}</code></td>
            <td><span class="badge bg-primary">${escapeHtml(categoryDisplay)}</span></td>
            <td><code class="text-muted">${s3Key}</code></td>
            <td>${size}</td>
            <td>${lastModified}</td>
            <td>
                <div class="d-flex align-items-center gap-2">
                    ${statusBadge}
                    <button class="btn btn-sm btn-primary process-btn" 
                            data-s3-key="${s3Key}" 
                            data-filename="${escapeHtml(filename)}"
                            data-category="${escapeHtml(category)}"
                            ${canProcess ? '' : 'disabled'}
                            title="${canProcess ? 'Process file with AI' : 'File already processed or processing'}">
                        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" class="me-1">
                            <path d="M8 0L10.5 5.5L16 8L10.5 10.5L8 16L5.5 10.5L0 8L5.5 5.5L8 0Z" fill="currentColor"/>
                        </svg>
                        ${isProcessing ? '<span class="spinner-border spinner-border-sm me-1"></span>Processing' : 'Process'}
                    </button>
                    <button class="btn btn-sm btn-danger delete-btn" data-s3-key="${s3Key}" data-filename="${escapeHtml(filename)}" title="Delete file">
                        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M5.5 5.5C5.77614 5.5 6 5.72386 6 6V12C6 12.2761 5.77614 12.5 5.5 12.5C5.22386 12.5 5 12.2761 5 12V6C5 5.72386 5.22386 5.5 5.5 5.5Z" fill="currentColor"/>
                            <path d="M8 5.5C8.27614 5.5 8.5 5.72386 8.5 6V12C8.5 12.2761 8.27614 12.5 8 12.5C7.72386 12.5 7.5 12.2761 7.5 12V6C7.5 5.72386 7.72386 5.5 8 5.5Z" fill="currentColor"/>
                            <path d="M11 6C11 5.72386 10.7761 5.5 10.5 5.5C10.2239 5.5 10 5.72386 10 6V12C10 12.2761 10.2239 12.5 10.5 12.5C10.7761 12.5 11 12.2761 11 12V6Z" fill="currentColor"/>
                            <path fill-rule="evenodd" clip-rule="evenodd" d="M14.5 2H11V1.5C11 0.671573 10.3284 0 9.5 0H6.5C5.67157 0 5 0.671573 5 1.5V2H1.5C1.22386 2 1 2.22386 1 2.5C1 2.77614 1.22386 3 1.5 3H2V13.5C2 14.3284 2.67157 15 3.5 15H12.5C13.3284 15 14 14.3284 14 13.5V3H14.5C14.7761 3 15 2.77614 15 2.5C15 2.22386 14.7761 2 14.5 2ZM6 1.5V2H10V1.5C10 1.22386 9.77614 1 9.5 1H6.5C6.22386 1 6 1.22386 6 1.5ZM13 13.5V3H3V13.5C3 13.7761 3.22386 14 3.5 14H12.5C12.7761 14 13 13.7761 13 13.5Z" fill="currentColor"/>
                        </svg>
                        Delete
                    </button>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });

    // Attach delete event listeners
    attachDeleteListeners();

    // Attach process event listeners
    attachProcessListeners();

    fileCount.textContent = `${files.length} file${files.length !== 1 ? 's' : ''}`;
}

function filterFiles(searchTerm) {
    const term = searchTerm.toLowerCase();
    const filtered = allFiles.filter(file =>
        (file.key || '').toLowerCase().includes(term)
    );
    displayFiles(filtered);
}

function attachDeleteListeners() {
    const deleteButtons = document.querySelectorAll('.delete-btn');
    deleteButtons.forEach(btn => {
        // Remove existing listeners to avoid duplicates
        const newBtn = btn.cloneNode(true);
        btn.parentNode.replaceChild(newBtn, btn);

        newBtn.addEventListener('click', function() {
            const s3Key = this.getAttribute('data-s3-key');
            const filename = this.getAttribute('data-filename');
            deleteFile(s3Key, filename);
        });
    });
}

function attachProcessListeners() {
    const processButtons = document.querySelectorAll('.process-btn');
    processButtons.forEach(btn => {
        // Remove existing listeners to avoid duplicates
        const newBtn = btn.cloneNode(true);
        btn.parentNode.replaceChild(newBtn, btn);

        newBtn.addEventListener('click', function() {
            const s3Key = this.getAttribute('data-s3-key');
            const filename = this.getAttribute('data-filename');
            const category = this.getAttribute('data-category');
            processFile(s3Key, filename, category);
        });
    });
}

async function deleteFile(s3Key, filename) {
    // Show confirmation dialog
    if (!confirm(`Are you sure you want to delete "${filename}"?\n\nThis action cannot be undone.`)) {
        return;
    }

    // Find the button and disable it
    const deleteBtn = document.querySelector(`.delete-btn[data-s3-key="${CSS.escape(s3Key)}"]`);
    if (deleteBtn) {
        deleteBtn.disabled = true;
        deleteBtn.innerHTML = `
            <span class="spinner-border spinner-border-sm me-1" role="status"></span>
            Deleting...
        `;
    }

    try {
        const response = await fetch('/api/raw-bucket/delete', {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ s3_key: s3Key })
        });

        const data = await response.json();

        if (data.success) {
            showSuccessMessage(`File "${filename}" deleted successfully`);
            // Reload files list
            loadFiles();
        } else {
            throw new Error(data.error || 'Failed to delete file');
        }
    } catch (error) {
        if (deleteBtn) {
            deleteBtn.disabled = false;
            deleteBtn.innerHTML = `
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M5.5 5.5C5.77614 5.5 6 5.72386 6 6V12C6 12.2761 5.77614 12.5 5.5 12.5C5.22386 12.5 5 12.2761 5 12V6C5 5.72386 5.22386 5.5 5.5 5.5Z" fill="currentColor"/>
                    <path d="M8 5.5C8.27614 5.5 8.5 5.72386 8.5 6V12C8.5 12.2761 8.27614 12.5 8 12.5C7.72386 12.5 7.5 12.2761 7.5 12V6C7.5 5.72386 7.72386 5.5 8 5.5Z" fill="currentColor"/>
                    <path d="M11 6C11 5.72386 10.7761 5.5 10.5 5.5C10.2239 5.5 10 5.72386 10 6V12C10 12.2761 10.2239 12.5 10.5 12.5C10.7761 12.5 11 12.2761 11 12V6Z" fill="currentColor"/>
                    <path fill-rule="evenodd" clip-rule="evenodd" d="M14.5 2H11V1.5C11 0.671573 10.3284 0 9.5 0H6.5C5.67157 0 5 0.671573 5 1.5V2H1.5C1.22386 2 1 2.22386 1 2.5C1 2.77614 1.22386 3 1.5 3H2V13.5C2 14.3284 2.67157 15 3.5 15H12.5C13.3284 15 14 14.3284 14 13.5V3H14.5C14.7761 3 15 2.77614 15 2.5C15 2.22386 14.7761 2 14.5 2ZM6 1.5V2H10V1.5C10 1.22386 9.77614 1 9.5 1H6.5C6.22386 1 6 1.22386 6 1.5ZM13 13.5V3H3V13.5C3 13.7761 3.22386 14 3.5 14H12.5C12.7761 14 13 13.7761 13 13.5Z" fill="currentColor"/>
                </svg>
                Delete
            `;
        }

        const errorMessage = document.getElementById('errorMessage');
        if (errorMessage) {
            errorMessage.innerHTML = `
                <div class="d-flex align-items-center">
                    <strong class="me-2">✗</strong>
                    <span>Error deleting file: ${error.message}</span>
                </div>
            `;
            errorMessage.classList.remove('d-none');
        }
    }
}

async function processFile(s3Key, filename, category) {
    // Show confirmation dialog with more details
    const confirmed = confirm(
        `Process "${filename}" with AI?\n\n` +
        `Category: ${formatCategoryName(category)}\n\n` +
        `This will:\n` +
        `• Extract all data items from the file\n` +
        `• Classify each item according to medical data standards\n` +
        `• Store structured data in MongoDB\n\n` +
        `This may take a few moments depending on file size.`
    );

    if (!confirmed) {
        return;
    }

    // Find the button and update UI
    const processBtn = document.querySelector(`.process-btn[data-s3-key="${CSS.escape(s3Key)}"]`);
    if (processBtn) {
        processBtn.disabled = true;
        processBtn.innerHTML = `
            <span class="spinner-border spinner-border-sm me-1" role="status"></span>
            Processing...
        `;

        // Update status badge
        const row = processBtn.closest('tr');
        const statusCell = row.querySelector('td:last-child');
        const statusBadge = statusCell.querySelector('.badge');
        if (statusBadge) {
            statusBadge.className = 'badge bg-warning text-dark';
            statusBadge.textContent = 'Processing';
        }
    }

    // Show processing notification
    const processingNotification = document.createElement('div');
    processingNotification.className = 'alert alert-info alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3';
    processingNotification.style.zIndex = '9999';
    processingNotification.innerHTML = `
        <div class="d-flex align-items-center">
            <div class="spinner-border spinner-border-sm me-2" role="status"></div>
            <strong>Processing "${filename}"...</strong>
            <button type="button" class="btn-close ms-auto" data-bs-dismiss="alert" aria-label="Close"></button>
        </div>
        <div class="mt-2 small">Extracting and classifying data items. This may take a moment.</div>
    `;
    document.body.appendChild(processingNotification);

    try {
        const startTime = Date.now();
        const response = await fetch('/api/process-file', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                s3_key: s3Key,
                category: category
            })
        });

        const data = await response.json();
        const processingTime = ((Date.now() - startTime) / 1000).toFixed(1);

        // Remove processing notification
        if (processingNotification.parentNode) {
            const bsAlert = new bootstrap.Alert(processingNotification);
            bsAlert.close();
        }

        if (data.success) {
            const itemsExtracted = data.items_extracted || 0;
            const itemsStored = data.items_stored || 0;
            const errors = data.errors || [];

            let message = `File "${filename}" processed successfully!\n\n`;
            message += `• Items extracted: ${itemsExtracted}\n`;
            message += `• Items stored: ${itemsStored}\n`;
            message += `• Processing time: ${processingTime}s`;

            if (errors.length > 0) {
                message += `\n• Warnings: ${errors.length}`;
            }

            showSuccessMessage(message);

            // Show preview link if items were stored
            if (itemsStored > 0) {
                const previewLink = document.createElement('div');
                previewLink.className = 'alert alert-success alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-5';
                previewLink.style.zIndex = '9999';
                previewLink.innerHTML = `
                    <div class="d-flex align-items-center">
                        <strong>✓ Processing Complete!</strong>
                        <a href="/processed-data?category=${encodeURIComponent(category)}" class="btn btn-sm btn-primary ms-3">View Processed Data</a>
                        <button type="button" class="btn-close ms-auto" data-bs-dismiss="alert" aria-label="Close"></button>
                    </div>
                `;
                document.body.appendChild(previewLink);

                // Auto-dismiss after 10 seconds
                setTimeout(() => {
                    if (previewLink.parentNode) {
                        const bsAlert = new bootstrap.Alert(previewLink);
                        bsAlert.close();
                    }
                }, 10000);
            }

            // Reload files list to show updated status
            loadFiles();
        } else {
            // Build detailed error message
            const errorMsg = data.error || data.message || 'Failed to process file';
            const errors = data.errors || [];
            let fullErrorMsg = errorMsg;

            if (errors.length > 0) {
                fullErrorMsg += '\n\nDetails:\n' + errors.map((e, i) => `${i + 1}. ${e}`).join('\n');
            }

            throw new Error(fullErrorMsg);
        }
    } catch (error) {
        // Remove processing notification
        if (processingNotification.parentNode) {
            const bsAlert = new bootstrap.Alert(processingNotification);
            bsAlert.close();
        }

        if (processBtn) {
            processBtn.disabled = false;
            processBtn.innerHTML = `
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" class="me-1">
                    <path d="M8 0L10.5 5.5L16 8L10.5 10.5L8 16L5.5 10.5L0 8L5.5 5.5L8 0Z" fill="currentColor"/>
                </svg>
                Process
            `;

            // Update status badge to failed
            const row = processBtn.closest('tr');
            const statusCell = row.querySelector('td:last-child');
            const statusBadge = statusCell.querySelector('.badge');
            if (statusBadge) {
                statusBadge.className = 'badge bg-danger';
                statusBadge.textContent = 'Failed';
            }
        }

        const errorMessage = document.getElementById('errorMessage');
        if (errorMessage) {
            const formattedError = formatMessageForHtml(error.message, false);
            errorMessage.innerHTML = `
                <div class="d-flex align-items-start">
                    <strong class="me-2">✗</strong>
                    <div>
                        <div><strong>Error processing file:</strong></div>
                        <div class="mt-1">${formattedError}</div>
                    </div>
                </div>
                <button class="btn btn-sm btn-outline-danger mt-2" onclick="processFile('${escapeHtml(s3Key)}', '${escapeHtml(filename)}', '${escapeHtml(category)}')">Retry</button>
            `;
            errorMessage.classList.remove('d-none');
        }
    }
}
