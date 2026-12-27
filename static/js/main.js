/**
 * Main Client-Side Logic for GovDoc AI Verifier
 */
document.addEventListener('DOMContentLoaded', () => {
    initUploadDropZone();
});

function initUploadDropZone() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const dropZonePrompt = document.getElementById('dropZonePrompt');
    const filePreviewContainer = document.getElementById('filePreviewContainer');
    const previewImage = document.getElementById('previewImage');
    const pdfIconPreview = document.getElementById('pdfIconPreview');
    const fileInfoBadge = document.getElementById('fileInfoBadge');
    const btnRemoveFile = document.getElementById('btnRemoveFile');
    const uploadForm = document.getElementById('uploadForm');
    const scanProgressBox = document.getElementById('scanProgressBox');
    const scanProgressBar = document.getElementById('scanProgressBar');
    const scanStatusText = document.getElementById('scanStatusText');
    const scanPercent = document.getElementById('scanPercent');
    const btnSubmitVerify = document.getElementById('btnSubmitVerify');

    if (!dropZone || !fileInput) return;

    // Drag & Drop Highlighting
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.add('dragover');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.remove('dragover');
        }, false);
    });

    // Drop files
    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files && files.length > 0) {
            fileInput.files = files;
            handleSelectedFile(files[0]);
        }
    });

    // File input change
    fileInput.addEventListener('change', function() {
        if (this.files && this.files.length > 0) {
            handleSelectedFile(this.files[0]);
        }
    });

    function handleSelectedFile(file) {
        // Validate extension
        const allowedExts = ['jpg', 'jpeg', 'png', 'pdf'];
        const ext = file.name.split('.').pop().toLowerCase();

        if (!allowedExts.includes(ext)) {
            alert(`Unsupported file format (.${ext}). Please upload JPG, PNG, or PDF.`);
            fileInput.value = '';
            return;
        }

        // Validate size (16 MB limit)
        if (file.size > 16 * 1024 * 1024) {
            alert('File exceeds 16 MB limit. Please select a smaller file.');
            fileInput.value = '';
            return;
        }

        const sizeKb = Math.round(file.size / 1024);
        fileInfoBadge.textContent = `${file.name} (${sizeKb} KB)`;

        if (ext === 'pdf') {
            previewImage.classList.add('d-none');
            pdfIconPreview.classList.remove('d-none');
        } else {
            pdfIconPreview.classList.add('d-none');
            previewImage.classList.remove('d-none');
            const reader = new FileReader();
            reader.onload = (e) => {
                previewImage.src = e.target.result;
            };
            reader.readAsDataURL(file);
        }

        dropZonePrompt.classList.add('d-none');
        filePreviewContainer.classList.remove('d-none');
    }

    // Remove file button
    if (btnRemoveFile) {
        btnRemoveFile.addEventListener('click', (e) => {
            e.stopPropagation();
            fileInput.value = '';
            previewImage.src = '';
            dropZonePrompt.classList.remove('d-none');
            filePreviewContainer.classList.add('d-none');
        });
    }

    // Form submission animation
    if (uploadForm) {
        uploadForm.addEventListener('submit', function() {
            if (!fileInput.files || fileInput.files.length === 0) return;

            btnSubmitVerify.disabled = true;
            btnSubmitVerify.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Analyzing Document...';
            scanProgressBox.classList.remove('d-none');

            // Simulated step progression for smooth UX
            let progress = 15;
            const steps = [
                { p: 30, text: 'Scanning resolution & noise variance...' },
                { p: 55, text: 'Performing Error Level Analysis (ELA)...' },
                { p: 75, text: 'Parsing OCR text & verifying checksum...' },
                { p: 90, text: 'Inquiring ML Classifier & scoring risks...' }
            ];

            let stepIdx = 0;
            const interval = setInterval(() => {
                if (stepIdx < steps.length) {
                    scanProgressBar.style.width = steps[stepIdx].p + '%';
                    scanPercent.textContent = steps[stepIdx].p + '%';
                    scanStatusText.innerHTML = `<i class="bi bi-cpu animate-spin me-1"></i> ${steps[stepIdx].text}`;
                    stepIdx++;
                } else {
                    clearInterval(interval);
                }
            }, 700);
        });
    }
}
