document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('uploadForm');
    const uploadBtn = document.getElementById('uploadBtn');
    const uploadSpinner = document.getElementById('uploadSpinner');
    const uploadMessage = document.getElementById('uploadMessage');

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const formData = new FormData(form);
        const fileInput = document.getElementById('file');

        if (!fileInput.files[0]) {
            showMessage('Please select a file to upload.', 'danger', false);
            return;
        }

        // Validate file size client-side (100MB limit)
        const file = fileInput.files[0];
        const maxSize = 100 * 1024 * 1024; // 100MB
        if (file.size > maxSize) {
            showMessage(`File size (${formatFileSize(file.size)}) exceeds maximum allowed size of 100MB.`, 'danger', false);
            return;
        }

        // Disable button and show spinner
        uploadBtn.disabled = true;
        uploadSpinner.classList.remove('d-none');
        uploadMessage.innerHTML = '';

        // Show initial progress message (will be replaced by success/error)
        uploadMessage.innerHTML = `
            <div class="alert alert-info d-flex align-items-center" role="alert">
                <div class="spinner-border spinner-border-sm me-2" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <span>Uploading file... Please wait.</span>
            </div>
        `;

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            let data;
            try {
                data = await response.json();
            } catch (jsonError) {
                // Response is not JSON
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                } else {
                    throw new Error('Invalid response from server');
                }
            }

            if (data.success) {
                const successMsg = `File "${file.name}" uploaded successfully! S3 Key: <code>${data.s3_key}</code>`;
                showMessage(successMsg, 'success');
                form.reset();
            } else {
                // Clear the "Uploading..." message first
                uploadMessage.innerHTML = '';
                const errorMsg = data.message || 'Unknown error occurred during upload';
                showMessage(`Upload failed: ${errorMsg}`, 'danger', false);
            }
        } catch (error) {
            // Clear the "Uploading..." message first
            uploadMessage.innerHTML = '';

            // Handle network errors, JSON parse errors, etc.
            let errorMessage = error.message;
            if (error instanceof TypeError && error.message.includes('fetch')) {
                errorMessage = 'Network error: Could not connect to server. Please check your internet connection and try again.';
            } else if (error.name === 'AbortError') {
                errorMessage = 'Upload was cancelled or timed out. Please try again.';
            }
            showMessage(`Error: ${errorMessage}`, 'danger', false);
        } finally {
            uploadBtn.disabled = false;
            uploadSpinner.classList.add('d-none');
        }
    });

    function showMessage(message, type, autoDismiss = true) {
        let alertClass, icon;
        if (type === 'success') {
            alertClass = 'alert-success';
            icon = '✓';
        } else {
            alertClass = 'alert-danger';
            icon = '✗';
        }

        uploadMessage.innerHTML = `
            <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
                <strong>${icon}</strong> ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
            </div>
        `;

        // Auto-dismiss success messages after 5 seconds
        if (autoDismiss && type === 'success') {
            setTimeout(() => {
                const alert = uploadMessage.querySelector('.alert');
                if (alert) {
                    const bsAlert = new bootstrap.Alert(alert);
                    bsAlert.close();
                }
            }, 5000);
        }

        // Scroll to message for better visibility
        uploadMessage.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    const useSampleBtn = document.getElementById('useSampleFileBtn');
    const fileInput = document.getElementById('file');

    if (useSampleBtn && fileInput) {
        useSampleBtn.addEventListener('click', async function(e) {
            e.preventDefault();

            try {
                const response = await fetch('/sandbox-data');
                if (!response.ok) {
                    throw new Error(`Server responded with status ${response.status}`);
                }

                const blob = await response.blob();
                const sampleFile = new File([blob], 'sample_clinical_data.json', { type: 'application/json' });
                const dataTransfer = new DataTransfer();
                dataTransfer.items.add(sampleFile);
                fileInput.files = dataTransfer.files;

                showMessage('Sample dataset is selected. You can now test the upload.', 'success', false);
            } catch (error) {
                showMessage(`Could not load sample data: ${error.message}`, 'danger', false);
            }
        });
    }
});
