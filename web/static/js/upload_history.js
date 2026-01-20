let historyItems = [];

document.addEventListener('DOMContentLoaded', function() {
    loadCategories();
    loadHistory();
});

const debounceSearch = debounce(() => {
    loadHistory();
}, 400);

async function loadCategories() {
    try {
        const response = await fetch('/api/categories');
        const data = await response.json();
        if (data.success && data.categories) {
            const categoryFilter = document.getElementById('categoryFilter');
            data.categories.forEach(cat => {
                const option = document.createElement('option');
                option.value = cat;
                option.textContent = formatCategoryName(cat);
                categoryFilter.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load categories:', error);
    }
}

async function loadHistory() {
    const loadingMessage = document.getElementById('loadingMessage');
    const errorMessage = document.getElementById('errorMessage');
    const historyTable = document.getElementById('historyTable');
    const refreshSpinner = document.getElementById('refreshSpinner');

    loadingMessage.classList.remove('d-none');
    errorMessage.classList.add('d-none');
    historyTable.classList.add('d-none');
    refreshSpinner.classList.remove('d-none');

    const category = document.getElementById('categoryFilter').value;
    const status = document.getElementById('statusFilter').value;
    const search = document.getElementById('searchInput').value.trim();

    try {
        const params = new URLSearchParams();
        if (category) params.append('category', category);
        if (status) params.append('status', status);
        if (search) params.append('search', search);
        params.append('limit', '1000');

        const response = await fetch(`/api/upload-history?${params.toString()}`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        if (data.success) {
            historyItems = data.items || [];
            displayHistory(historyItems);
            loadingMessage.classList.add('d-none');
            historyTable.classList.remove('d-none');
        } else {
            throw new Error(data.error || 'Failed to load upload history');
        }
    } catch (error) {
        loadingMessage.classList.add('d-none');
        errorMessage.innerHTML = `
            <div class="d-flex align-items-center">
                <strong class="me-2">✗</strong>
                <span>Error loading upload history: ${error.message}</span>
            </div>
            <button class="btn btn-sm btn-outline-danger mt-2" onclick="loadHistory()">Retry</button>
        `;
        errorMessage.classList.remove('d-none');
    } finally {
        refreshSpinner.classList.add('d-none');
    }
}

function displayHistory(items) {
    const tbody = document.getElementById('historyTableBody');
    const count = document.getElementById('historyCount');
    tbody.innerHTML = '';

    if (items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No uploads found</td></tr>';
        count.textContent = '0 uploads';
        return;
    }

    items.forEach(item => {
        const row = document.createElement('tr');
        const statusBadge = formatStatusBadge(item.processing_status);
        const filename = item.filename || (item.s3_key ? item.s3_key.split('/').pop() : 'Unknown');
        const category = item.category || 'Unknown';
        const attempts = item.processing_attempts || 0;
        const lastProcessed = item.last_processed_at ? formatDate(item.last_processed_at) : '—';
        const uploadedAt = item.uploaded_at ? formatDate(item.uploaded_at) : '—';

        row.innerHTML = `
            <td><small>${uploadedAt}</small></td>
            <td><code>${escapeHtml(filename)}</code></td>
            <td><span class="badge bg-primary">${escapeHtml(formatCategoryName(category))}</span></td>
            <td><code class="text-muted small">${escapeHtml(item.s3_key || '')}</code></td>
            <td>${statusBadge}</td>
            <td>${attempts}</td>
            <td><small>${lastProcessed}</small></td>
            <td>
                <div class="d-flex align-items-center gap-2">
                    <button class="btn btn-sm btn-primary" onclick="processHistoryFile('${escapeHtml(item.s3_key)}', '${escapeHtml(category)}', '${escapeHtml(filename)}')">
                        ${item.processing_status === PROCESSING_STATUS.COMPLETE ? 'Reprocess' : 'Process'}
                    </button>
                    ${item.processing_status === PROCESSING_STATUS.COMPLETE ? `<a class="btn btn-sm btn-outline-secondary" href="/processed-data?category=${encodeURIComponent(category)}">View Data</a>` : ''}
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });

    count.textContent = `${items.length} upload${items.length !== 1 ? 's' : ''}`;
}

function formatStatusBadge(status) {
    if (status === PROCESSING_STATUS.PENDING) {
        return '<span class="badge bg-secondary">Pending</span>';
    }
    if (status === PROCESSING_STATUS.COMPLETE) {
        return '<span class="badge bg-success">Complete</span>';
    }
    if (status === PROCESSING_STATUS.FAILED) {
        return '<span class="badge bg-danger">Failed</span>';
    }
    return '<span class="badge bg-warning text-dark">Processing</span>';
}

async function processHistoryFile(s3Key, category, filename) {
    const confirmed = confirm(
        `Process "${filename}" with AI?\n\n` +
        `Category: ${formatCategoryName(category)}\n\n` +
        `This will extract and store structured data in MongoDB.`
    );

    if (!confirmed) return;

    try {
        const response = await fetch('/api/process-file', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ s3_key: s3Key, category: category })
        });

        const data = await response.json();
        if (data.success) {
            showSuccessMessage(`Processed "${filename}" successfully`);
            loadHistory();
        } else {
            // Build detailed error message
            const errorMsg = data.error || 'Failed to process file';
            const errors = data.errors || [];
            let fullErrorMsg = errorMsg;

            if (errors.length > 0) {
                fullErrorMsg += '\n\nDetails:\n' + errors.map((e, i) => `${i + 1}. ${e}`).join('\n');
            }

            throw new Error(fullErrorMsg);
        }
    } catch (error) {
        alert(`Error processing file:\n\n${error.message}`);
    }
}
