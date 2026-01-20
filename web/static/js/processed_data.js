let allData = [];
let currentPage = 1;
let totalPages = 1;
let pageSize = 20;

document.addEventListener('DOMContentLoaded', function() {
    loadCategories();
});

const debounceSearch = debounce(() => {
    currentPage = 1; // Reset to first page on search
    loadData();
}, 500);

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

async function loadData() {
    const loadingMessage = document.getElementById('loadingMessage');
    const errorMessage = document.getElementById('errorMessage');
    const dataTable = document.getElementById('dataTable');
    const refreshSpinner = document.getElementById('refreshSpinner');

    loadingMessage.classList.remove('d-none');
    errorMessage.classList.add('d-none');
    dataTable.classList.add('d-none');
    refreshSpinner.classList.remove('d-none');

    const category = document.getElementById('categoryFilter').value;
    const primaryType = document.getElementById('primaryTypeFilter').value;
    const contentCategory = document.getElementById('contentCategoryFilter').value;
    const search = document.getElementById('searchInput').value.trim();

    if (!category) {
        loadingMessage.classList.add('d-none');
        dataTable.classList.add('d-none');
        errorMessage.className = 'alert alert-info';
        errorMessage.innerHTML = `
            <div class="d-flex align-items-center">
                <strong class="me-2">ℹ</strong>
                <span>Select a category to load processed data.</span>
            </div>
        `;
        errorMessage.classList.remove('d-none');
        document.getElementById('exportBtn').disabled = true;
        refreshSpinner.classList.add('d-none');
        return;
    }

    try {
        const params = new URLSearchParams({
            page: currentPage,
            page_size: pageSize,
        });

        if (category) params.append('category', category);
        if (primaryType) params.append('primary_type', primaryType);
        if (contentCategory) params.append('content_category', contentCategory);
        if (search) params.append('search', search);

        const response = await fetch(`/api/processed-data?${params.toString()}`);

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();

        if (data.success) {
            allData = data.items || [];
            totalPages = data.total_pages || 1;
            displayData(allData, data.total || allData.length);
            updatePagination();
            loadingMessage.classList.add('d-none');
            dataTable.classList.remove('d-none');

            // Update export button
            document.getElementById('exportBtn').disabled = data.total === 0;

            // Update content category filter options based on available data
            updateContentCategoryFilter(data.content_categories || []);
        } else {
            throw new Error(data.error || 'Failed to load data');
        }
    } catch (error) {
        loadingMessage.classList.add('d-none');
        errorMessage.className = 'alert alert-danger';
        errorMessage.innerHTML = `
            <div class="d-flex align-items-center">
                <strong class="me-2">✗</strong>
                <span>Error loading data: ${error.message}</span>
            </div>
            <button class="btn btn-sm btn-outline-danger mt-2" onclick="loadData()">Retry</button>
        `;
        errorMessage.classList.remove('d-none');
    } finally {
        refreshSpinner.classList.add('d-none');
    }
}

function updateContentCategoryFilter(categories) {
    const filter = document.getElementById('contentCategoryFilter');
    const currentValue = filter.value;

    // Clear existing options except "All Categories"
    filter.innerHTML = '<option value="">All Categories</option>';

    // Add unique categories
    const uniqueCategories = [...new Set(categories)].sort();
    uniqueCategories.forEach(cat => {
        const option = document.createElement('option');
        option.value = cat;
        option.textContent = formatContentCategoryName(cat);
        filter.appendChild(option);
    });

    // Restore previous selection if it still exists
    if (currentValue && uniqueCategories.includes(currentValue)) {
        filter.value = currentValue;
    }
}

function displayData(items, totalCount) {
    const tbody = document.getElementById('dataTableBody');
    const dataCount = document.getElementById('dataCount');

    tbody.innerHTML = '';

    if (items.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="text-center text-muted">No processed data found</td></tr>';
        dataCount.textContent = '0 items';
        return;
    }

    items.forEach(item => {
        const row = document.createElement('tr');
        const itemId = item._id || 'N/A';
        const category = item.upload_category || 'Unknown';
        const primaryType = item.primary_type || 'Unknown';
        const contentCategory = item.content_category || 'Unknown';
        const sourceFile = item.source_file ? item.source_file.split('/').pop() : 'Unknown';
        const processedAt = item.metadata?.processed_at || 'Unknown';
        const reviewStatus = item.review?.status || REVIEW_STATUS.PENDING;
        const hasValidationErrors = item.validation_errors && item.validation_errors.length > 0;
        const hasDuplicates = item.duplicate_info && item.duplicate_info.duplicate_count > 0;

        // Extract key fields for display (first few non-metadata fields)
        const keyFields = getKeyFields(item);

        // Review status badge
        let reviewBadge = '';
        if (reviewStatus === REVIEW_STATUS.APPROVED) {
            reviewBadge = '<span class="badge bg-success">Approved</span>';
        } else if (reviewStatus === REVIEW_STATUS.REJECTED) {
            reviewBadge = '<span class="badge bg-danger">Rejected</span>';
        } else if (reviewStatus === REVIEW_STATUS.IN_REVIEW) {
            reviewBadge = '<span class="badge bg-info">In Review</span>';
        } else if (reviewStatus === REVIEW_STATUS.NEEDS_REVIEW) {
            reviewBadge = '<span class="badge bg-warning text-dark">Needs Review</span>';
        } else {
            reviewBadge = '<span class="badge bg-secondary">Pending</span>';
        }

        // Add warning badges for issues
        let issueBadges = '';
        if (hasValidationErrors) {
            issueBadges += '<span class="badge bg-danger ms-1" title="Validation errors">⚠</span>';
        }
        if (hasDuplicates) {
            issueBadges += '<span class="badge bg-warning text-dark ms-1" title="Potential duplicates">🔍</span>';
        }

        row.innerHTML = `
            <td>
                <input type="checkbox" class="item-checkbox" value="${escapeHtml(itemId)}" onchange="updateExportButton()">
            </td>
            <td><code class="text-muted small">${escapeHtml(itemId.substring(0, 8))}...</code></td>
            <td><span class="badge bg-primary">${escapeHtml(formatCategoryName(category))}</span></td>
            <td><span class="badge bg-info">${escapeHtml(formatPrimaryType(primaryType))}</span></td>
            <td><span class="badge bg-secondary">${escapeHtml(formatContentCategoryName(contentCategory))}</span></td>
            <td><code class="text-muted small">${escapeHtml(sourceFile)}</code></td>
            <td><small>${keyFields}</small></td>
            <td>${reviewBadge}${issueBadges}</td>
            <td><small>${formatDate(processedAt)}</small></td>
            <td>
                <div class="btn-group" role="group">
                    <button class="btn btn-sm btn-outline-primary" onclick="showDetails('${escapeHtml(itemId)}')" title="View details">
                        View
                    </button>
                    <button class="btn btn-sm btn-outline-success" onclick="updateReviewStatus('${escapeHtml(itemId)}', REVIEW_STATUS.APPROVED)" title="Approve">
                        ✓
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="updateReviewStatus('${escapeHtml(itemId)}', REVIEW_STATUS.REJECTED)" title="Reject">
                        ✗
                    </button>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });

    // Update count using the total the API returned so the table reflects
    // the real number of matching documents, not just the current page size.
    const total = typeof totalCount === 'number' && totalCount >= 0 ? totalCount : items.length;
    dataCount.textContent = `Showing ${items.length} of ${total} items`;
}

function getKeyFields(item) {
    // Extract a few key fields to display in the table
    const fields = [];
    const excludeFields = ['_id', 'source_file', 'upload_category', 'primary_type', 'secondary_type', 'content_category', 'metadata'];

    for (const [key, value] of Object.entries(item)) {
        if (excludeFields.includes(key)) continue;
        if (value && typeof value !== 'object') {
            const displayValue = String(value).substring(0, 30);
            fields.push(`${key}: ${displayValue}${String(value).length > 30 ? '...' : ''}`);
            if (fields.length >= 2) break;
        }
    }

    return fields.length > 0 ? fields.join(', ') : 'No key fields';
}

function updatePagination() {
    const pagination = document.getElementById('pagination');
    pagination.innerHTML = '';

    if (totalPages <= 1) return;

    // Previous button
    const prevLi = document.createElement('li');
    prevLi.className = `page-item ${currentPage === 1 ? 'disabled' : ''}`;
    prevLi.innerHTML = `<a class="page-link" href="#" onclick="changePage(${currentPage - 1}); return false;">Previous</a>`;
    pagination.appendChild(prevLi);

    // Page numbers
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);

    if (startPage > 1) {
        const firstLi = document.createElement('li');
        firstLi.className = 'page-item';
        firstLi.innerHTML = `<a class="page-link" href="#" onclick="changePage(1); return false;">1</a>`;
        pagination.appendChild(firstLi);
        if (startPage > 2) {
            const ellipsis = document.createElement('li');
            ellipsis.className = 'page-item disabled';
            ellipsis.innerHTML = '<span class="page-link">...</span>';
            pagination.appendChild(ellipsis);
        }
    }

    for (let i = startPage; i <= endPage; i++) {
        const li = document.createElement('li');
        li.className = `page-item ${i === currentPage ? 'active' : ''}`;
        li.innerHTML = `<a class="page-link" href="#" onclick="changePage(${i}); return false;">${i}</a>`;
        pagination.appendChild(li);
    }

    if (endPage < totalPages) {
        if (endPage < totalPages - 1) {
            const ellipsis = document.createElement('li');
            ellipsis.className = 'page-item disabled';
            ellipsis.innerHTML = '<span class="page-link">...</span>';
            pagination.appendChild(ellipsis);
        }
        const lastLi = document.createElement('li');
        lastLi.className = 'page-item';
        lastLi.innerHTML = `<a class="page-link" href="#" onclick="changePage(${totalPages}); return false;">${totalPages}</a>`;
        pagination.appendChild(lastLi);
    }

    // Next button
    const nextLi = document.createElement('li');
    nextLi.className = `page-item ${currentPage === totalPages ? 'disabled' : ''}`;
    nextLi.innerHTML = `<a class="page-link" href="#" onclick="changePage(${currentPage + 1}); return false;">Next</a>`;
    pagination.appendChild(nextLi);
}

function changePage(page) {
    if (page < 1 || page > totalPages) return;
    currentPage = page;
    loadData();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function toggleSelectAll() {
    const selectAll = document.getElementById('selectAll');
    const checkboxes = document.querySelectorAll('.item-checkbox');
    checkboxes.forEach(cb => cb.checked = selectAll.checked);
    updateExportButton();
}

function updateExportButton() {
    const checked = document.querySelectorAll('.item-checkbox:checked');
    const exportBtn = document.getElementById('exportBtn');
    exportBtn.disabled = checked.length === 0;
}

async function showDetails(itemId) {
    try {
        const response = await fetch(`/api/processed-data/${itemId}`);
        const data = await response.json();

        if (data.success && data.item) {
            const modalBody = document.getElementById('detailModalBody');
            modalBody.innerHTML = formatItemDetails(data.item);

            const modal = new bootstrap.Modal(document.getElementById('detailModal'));
            modal.show();
        } else {
            alert('Failed to load item details');
        }
    } catch (error) {
        alert(`Error loading details: ${error.message}`);
    }
}

function formatItemDetails(item) {
    let html = '<div class="row">';

    // Review section
    html += '<div class="col-12 mb-3">';
    html += '<h6>Review Status</h6>';
    const reviewStatus = item.review?.status || REVIEW_STATUS.PENDING;
    html += `<p>Status: <strong>${reviewStatus}</strong></p>`;
    if (item.review?.reviewed_by) {
        html += `<p>Reviewed by: ${escapeHtml(item.review.reviewed_by)}</p>`;
    }
    if (item.review?.comments && item.review.comments.length > 0) {
        html += '<h6>Comments</h6><ul>';
        item.review.comments.forEach(comment => {
            html += `<li><small>${escapeHtml(comment.comment)} - ${formatDate(comment.added_at)}</small></li>`;
        });
        html += '</ul>';
    }
    html += '<button class="btn btn-sm btn-primary" onclick="addComment(\'' + escapeHtml(item._id) + '\')">Add Comment</button>';
    html += '</div>';

    // Validation errors
    if (item.validation_errors && item.validation_errors.length > 0) {
        html += '<div class="col-12 mb-3">';
        html += '<h6 class="text-danger">Validation Errors</h6><ul>';
        item.validation_errors.forEach(error => {
            html += `<li class="text-danger"><small>${escapeHtml(error)}</small></li>`;
        });
        html += '</ul></div>';
    }

    // Duplicate info
    if (item.duplicate_info && item.duplicate_info.duplicate_count > 0) {
        html += '<div class="col-12 mb-3">';
        html += '<h6 class="text-warning">Potential Duplicates</h6>';
        html += `<p><small>Found ${item.duplicate_info.duplicate_count} potential duplicate(s)</small></p>`;
        html += '</div>';
    }

    // Full data
    html += '<div class="col-12"><h6>Full Data</h6><pre class="bg-light p-3 rounded"><code>';
    html += JSON.stringify(item, null, 2);
    html += '</code></pre></div>';
    html += '</div>';
    return html;
}

async function updateReviewStatus(itemId, status) {
    const reviewedBy = prompt('Enter your name (optional):') || 'User';

    try {
        const response = await fetch(`/api/processed-data/${itemId}/review`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                status: status,
                reviewed_by: reviewedBy
            })
        });

        const data = await response.json();

        if (data.success) {
            showSuccessMessage(`Item ${status} successfully`);
            loadData(); // Reload to show updated status
        } else {
            alert('Failed to update review status: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        alert('Error updating review status: ' + error.message);
    }
}

async function addComment(itemId) {
    const comment = prompt('Enter your comment:');
    if (!comment) return;

    const addedBy = prompt('Enter your name (optional):') || 'User';

    try {
        const response = await fetch(`/api/processed-data/${itemId}/comment`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                comment: comment,
                added_by: addedBy
            })
        });

        const data = await response.json();

        if (data.success) {
            showSuccessMessage('Comment added successfully');
            // Refresh details if modal is open
            const modal = bootstrap.Modal.getInstance(document.getElementById('detailModal'));
            if (modal && modal._isShown) {
                showDetails(itemId); // Reload details
            }
        } else {
            alert('Failed to add comment: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        alert('Error adding comment: ' + error.message);
    }
}

async function exportData() {
    const checked = document.querySelectorAll('.item-checkbox:checked');
    if (checked.length === 0) {
        alert('Please select items to export');
        return;
    }

    const format = prompt('Export format:\n1. CSV\n2. JSON\n\nEnter 1 or 2:', '1');
    if (!format) return;

    const itemIds = Array.from(checked).map(cb => cb.value);
    const category = document.getElementById('categoryFilter').value;
    if (!category) {
        alert('Please select a category before exporting');
        return;
    }

    try {
        const params = new URLSearchParams({
            format: format === '1' ? 'csv' : 'json',
            category: category,
        });

        // Add item IDs if specific items are selected
        if (itemIds.length < 100) { // Only send IDs if reasonable number
            itemIds.forEach(id => params.append('ids', id));
        }

        // Add current filters
        const primaryType = document.getElementById('primaryTypeFilter').value;
        const contentCategory = document.getElementById('contentCategoryFilter').value;
        const search = document.getElementById('searchInput').value.trim();

        if (primaryType) params.append('primary_type', primaryType);
        if (contentCategory) params.append('content_category', contentCategory);
        if (search) params.append('search', search);

        window.location.href = `/api/processed-data/export?${params.toString()}`;
    } catch (error) {
        alert(`Export failed: ${error.message}`);
    }
}

function formatPrimaryType(type) {
    const types = {
        'structured': 'Structured',
        'unstructured_text': 'Unstructured Text',
        'semi_structured': 'Semi-Structured'
    };
    return types[type] || type;
}

function formatContentCategoryName(category) {
    if (!category) return 'Unknown';
    return category.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
}
