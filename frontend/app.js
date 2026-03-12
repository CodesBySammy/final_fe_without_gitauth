document.addEventListener('DOMContentLoaded', () => {
    
    // --- 3D Tilt Effect ---
    const card = document.getElementById('mainCard');
    const container = document.querySelector('.container');

    // Only apply tilt on desktop devices (non-touch)
    if (window.matchMedia("(pointer: fine)").matches) {
        container.addEventListener('mousemove', (e) => {
            const rect = card.getBoundingClientRect();
            // Calculate mouse position relative to card center (-1 to 1)
            const x = (e.clientX - rect.left - rect.width / 2) / (rect.width / 2);
            const y = (e.clientY - rect.top - rect.height / 2) / (rect.height / 2);
            
            // Adjust sensitivity here (max rotation in degrees)
            const maxTilt = 8;
            
            // Apply transform
            card.style.transform = `rotateY(${x * maxTilt}deg) rotateX(${-y * maxTilt}deg)`;
        });

        container.addEventListener('mouseleave', () => {
            // Reset position softly
            card.style.transition = 'transform 0.5s cubic-bezier(0.23, 1, 0.32, 1)';
            card.style.transform = 'rotateY(0deg) rotateX(0deg)';
            
            // Remove transition so it tracks mouse instantly again
            setTimeout(() => {
                card.style.transition = 'transform 0.1s ease';
            }, 500);
        });
    }

    // --- Form Handling ---
    const form = document.getElementById('repoForm');
    const urlInput = document.getElementById('repoUrl');
    const submitBtn = document.getElementById('submitBtn');
    const btnText = submitBtn.querySelector('.btn-text');
    const btnIcon = submitBtn.querySelector('.btn-icon');
    const btnLoader = submitBtn.querySelector('.btn-loader');
    
    const statusBox = document.getElementById('statusMessage');
    const statusText = document.getElementById('statusText');
    const statusIcon = statusBox.querySelector('.status-icon');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const url = urlInput.value.trim();

        if (!url) return;

        // UI Loading State
        setLoadingState(true);
        hideStatus();

        try {
            // Determine backend URL
            // If running on Vercel, it uses the NEXT_PUBLIC or relative path if backend is same domain.
            // But since backend is separate (Render/Ngrok), we construct absolute URL.
            // For now, assume relative if served together, or hardcode your backend URL if deploying frontend to Vercel.
            // We use /api/register-repo since we mounted frontend on FastAPI for local dev.
            const response = await fetch('/api/register-repo', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ repo_url: url })
            });

            const data = await response.json();

            if (response.ok) {
                showStatus('success', data.message || `Successfully connected to repository!`);
                urlInput.value = ''; // Clear input on success
            } else {
                showStatus('error', data.detail || 'Failed to connect. Please check the URL and try again.');
            }
        } catch (error) {
            console.error('Registration error:', error);
            showStatus('error', 'Network error. Please ensure the backend server is running.');
        } finally {
            setLoadingState(false);
        }
    });

    // --- Helpers ---
    function setLoadingState(isLoading) {
        urlInput.disabled = isLoading;
        submitBtn.disabled = isLoading;
        
        if (isLoading) {
            btnText.classList.add('text-hidden');
            btnIcon.style.opacity = '0';
            btnLoader.classList.remove('loader-hidden');
        } else {
            btnText.classList.remove('text-hidden');
            btnIcon.style.opacity = '1';
            btnLoader.classList.add('loader-hidden');
        }
    }

    function showStatus(type, message) {
        statusBox.className = `status-message ${type}`;
        statusText.textContent = message;
        
        // Update SVG icon based on type
        if (type === 'success') {
            statusIcon.setAttribute('data-feather', 'check-circle');
        } else {
            statusIcon.setAttribute('data-feather', 'alert-circle');
        }
        feather.replace(); // re-render the single icon
    }

    function hideStatus() {
        statusBox.classList.add('hidden');
    }
});
