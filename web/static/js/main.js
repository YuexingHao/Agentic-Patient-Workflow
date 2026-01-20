/**
 * Main JavaScript file for Novitas Data Processing Pipeline Web Interface
 * Contains shared utility functions
 */

const PROCESSING_STATUS = {
    PENDING: 'pending',
    PROCESSING: 'processing',
    COMPLETE: 'complete',
    FAILED: 'failed',
};

const REVIEW_STATUS = {
    PENDING: 'pending',
    IN_REVIEW: 'in_review',
    APPROVED: 'approved',
    REJECTED: 'rejected',
    NEEDS_REVIEW: 'needs_review',
};

/**
 * Format file size in bytes to human-readable format
 * @param {number} bytes - File size in bytes
 * @returns {string} Formatted file size
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

/**
 * Escape HTML to prevent XSS attacks
 * @param {string} text - Text to escape
 * @returns {string} Escaped HTML
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Format date to locale string
 * @param {string} dateString - ISO date string
 * @returns {string} Formatted date
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString();
}

/**
 * Debounce function for search inputs
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in milliseconds
 * @returns {Function} Debounced function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Format category name from kebab-case to Title Case
 * @param {string} category - Category name in kebab-case (e.g., "medical-dictionaries")
 * @returns {string} Formatted category name (e.g., "Medical Dictionaries")
 */
function formatCategoryName(category) {
    if (!category) return 'Unknown';
    // Convert kebab-case to Title Case
    return category
        .split('-')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
}

/**
 * Format message text for safe HTML display.
 * @param {string} message - Message to format
 * @param {boolean} escape - Escape HTML before formatting
 * @returns {string} HTML-safe message with line breaks
 */
function formatMessageForHtml(message, escape = true) {
    const text = message == null ? '' : String(message);
    const safeText = escape ? escapeHtml(text) : text;
    return safeText.replace(/\n/g, '<br>');
}

/**
 * Show a success toast-style notification.
 * @param {string} message - Message to display
 * @param {Object} options - Display options
 * @param {boolean} options.escape - Escape HTML content
 * @param {number} options.autoDismissMs - Auto-dismiss delay in ms (0 disables)
 */
function showSuccessMessage(message, { escape = true, autoDismissMs = 3000 } = {}) {
    const successDiv = document.createElement('div');
    successDiv.className = 'alert alert-success alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3';
    successDiv.style.zIndex = '9999';
    successDiv.innerHTML = `
        <strong>✓</strong> ${formatMessageForHtml(message, escape)}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    document.body.appendChild(successDiv);

    if (autoDismissMs > 0) {
        setTimeout(() => {
            if (successDiv.parentNode) {
                const bsAlert = new bootstrap.Alert(successDiv);
                bsAlert.close();
            }
        }, autoDismissMs);
    }
}
