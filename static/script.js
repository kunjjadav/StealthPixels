document.addEventListener('DOMContentLoaded', () => {
    // Tab Switching Logic
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            // Remove active classes
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            // Add active class to clicked
            btn.classList.add('active');
            const targetId = btn.getAttribute('data-tab');
            document.getElementById(targetId).classList.add('active');
            
            // Hide result areas on tab switch
            document.querySelectorAll('.result-area').forEach(el => el.style.display = 'none');
            
            // Reset forms
            document.getElementById('encodeForm').reset();
            document.getElementById('decodeForm').reset();
            
            // Reset image previews
            document.querySelectorAll('.image-preview').forEach(img => img.style.display = 'none');
            document.querySelectorAll('.upload-area').forEach(area => {
                area.classList.remove('has-file');
                area.querySelector('p').innerHTML = `Drag & Drop an image here or <span class="highlight">Browse</span>`;
            });
        });
    });

    // File Upload Drag & Drop and Click logic
    setupUploadArea('encodeUploadArea', 'encodeImage', 'encodePreview');
    setupUploadArea('decodeUploadArea', 'decodeImage', 'decodePreview');

    function setupUploadArea(areaId, inputId, previewId) {
        const area = document.getElementById(areaId);
        const input = document.getElementById(inputId);
        const preview = document.getElementById(previewId);

        area.addEventListener('click', () => input.click());

        area.addEventListener('dragover', (e) => {
            e.preventDefault();
            area.classList.add('dragover');
        });

        area.addEventListener('dragleave', () => {
            area.classList.remove('dragover');
        });

        area.addEventListener('drop', (e) => {
            e.preventDefault();
            area.classList.remove('dragover');
            
            if (e.dataTransfer.files.length) {
                input.files = e.dataTransfer.files;
                handleFileSelect(input.files[0], area, preview);
            }
        });

        input.addEventListener('change', () => {
            if (input.files.length) {
                handleFileSelect(input.files[0], area, preview);
            }
        });
    }

    function handleFileSelect(file, area, preview) {
        if (!file.type.startsWith('image/')) {
            showToast('Please select a valid image file.', 'error');
            return;
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            preview.src = e.target.result;
            preview.style.display = 'block';
            area.classList.add('has-file');
            
            // SECURITY MITIGATION: Use textContent to prevent DOM XSS via malicious filenames
            const p = area.querySelector('p.highlight') || area.querySelector('p');
            p.innerHTML = '<span class="highlight"></span> selected';
            p.querySelector('.highlight').textContent = file.name;
        };
        reader.readAsDataURL(file);
    }

    // Encoding Submission
    document.getElementById('encodeForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const fileInput = document.getElementById('encodeImage');
        const messageInput = document.getElementById('secretMessage');
        const btn = document.getElementById('encodeSubmitBtn');
        const resultArea = document.getElementById('encodeResult');
        const downloadLink = document.getElementById('downloadLink');

        if (!fileInput.files.length) {
            showToast('Please select an image first.', 'error');
            return;
        }

        setLoading(btn, true);
        resultArea.style.display = 'none';

        const formData = new FormData();
        formData.append('image', fileInput.files[0]);
        formData.append('message', messageInput.value);
        
        const passwordInput = document.getElementById('encodePassword');
        if (passwordInput && passwordInput.value.trim() !== '') {
            formData.append('password', passwordInput.value);
        }

        try {
            const response = await fetch('/api/encode', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to encode');
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            
            // Extract filename from headers if possible, otherwise use default
            const disposition = response.headers.get('Content-Disposition');
            let filename = 'secret_image.png';
            if (disposition && disposition.indexOf('attachment') !== -1) {
                const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                const matches = filenameRegex.exec(disposition);
                if (matches != null && matches[1]) { 
                    filename = matches[1].replace(/['"]/g, '');
                }
            }

            downloadLink.href = url;
            downloadLink.download = filename;
            
            resultArea.style.display = 'block';
            showToast('Message embedded successfully!', 'success');
            
        } catch (error) {
            showToast(error.message, 'error');
        } finally {
            setLoading(btn, false);
        }
    });

    // Decoding Submission
    document.getElementById('decodeForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const fileInput = document.getElementById('decodeImage');
        const btn = document.getElementById('decodeSubmitBtn');
        const resultArea = document.getElementById('decodeResult');
        const extractedText = document.getElementById('extractedText');

        if (!fileInput.files.length) {
            showToast('Please select an image first.', 'error');
            return;
        }

        setLoading(btn, true);
        resultArea.style.display = 'none';

        const formData = new FormData();
        formData.append('image', fileInput.files[0]);
        
        const passwordInput = document.getElementById('decodePassword');
        if (passwordInput && passwordInput.value.trim() !== '') {
            formData.append('password', passwordInput.value);
        }

        try {
            const response = await fetch('/api/decode', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to decode');
            }

            const data = await response.json();
            
            if(!data.message || data.message.length === 0) {
                 extractedText.textContent = "No message found or message is empty.";
                 extractedText.style.color = "var(--text-muted)";
            } else {
                 extractedText.textContent = data.message;
                 extractedText.style.color = "var(--success)";
            }
           
            resultArea.style.display = 'block';
            showToast('Image analyzed successfully!', 'success');
            
        } catch (error) {
            showToast(error.message, 'error');
        } finally {
            setLoading(btn, false);
        }
    });

    // Copy to clipboard
    document.getElementById('copyBtn').addEventListener('click', () => {
        const text = document.getElementById('extractedText').innerText;
        navigator.clipboard.writeText(text).then(() => {
            showToast('Copied to clipboard!', 'success');
            
            // Feedback animation
            const icon = document.querySelector('#copyBtn i');
            icon.className = 'ri-check-line';
            setTimeout(() => {
                icon.className = 'ri-clipboard-line';
            }, 2000);
        });
    });

    // UI Helpers
    function setLoading(btn, isLoading) {
        const textArea = btn.querySelector('.btn-text');
        const icon = btn.querySelector('.btn-icon');
        const loader = btn.querySelector('.loader');

        if (isLoading) {
            textArea.style.opacity = '0.5';
            icon.style.display = 'none';
            loader.style.display = 'block';
            btn.disabled = true;
        } else {
            textArea.style.opacity = '1';
            icon.style.display = 'inline-block';
            loader.style.display = 'none';
            btn.disabled = false;
        }
    }

    function showToast(message, type = 'success') {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.className = `toast show ${type}`;
        
        setTimeout(() => {
            toast.classList.remove('show');
        }, 3000);
    }
});
