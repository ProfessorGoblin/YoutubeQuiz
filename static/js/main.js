// Main JavaScript file for YouTube Quiz Generator

document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Initialize form validation
    initializeFormValidation();
    
    // Initialize UI enhancements
    initializeUIEnhancements();
    
    // Initialize loading states
    initializeLoadingStates();
    
    // Initialize tooltips and popovers
    initializeBootstrapComponents();
}

function initializeFormValidation() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            form.classList.add('was-validated');
        });
    });
    
    // YouTube URL validation
    const youtubeInput = document.querySelector('input[name="youtube_url"]');
    if (youtubeInput) {
        youtubeInput.addEventListener('input', function() {
            validateYouTubeURL(this);
        });
    }
}

function validateYouTubeURL(input) {
    const url = input.value;
    const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+/;
    
    if (url && !youtubeRegex.test(url)) {
        input.setCustomValidity('Please enter a valid YouTube URL');
        input.classList.add('is-invalid');
    } else {
        input.setCustomValidity('');
        input.classList.remove('is-invalid');
        if (url) {
            input.classList.add('is-valid');
        }
    }
}

function initializeUIEnhancements() {
    // Add smooth scrolling
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add hover effects to cards
    const cards = document.querySelectorAll('.feature-card, .question-card, .video-info-card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Processing mode selection enhancement
    const processingModeInputs = document.querySelectorAll('input[name="processing_mode"]');
    processingModeInputs.forEach(input => {
        input.addEventListener('change', function() {
            // Remove active class from all labels
            processingModeInputs.forEach(inp => {
                inp.nextElementSibling.classList.remove('active');
            });
            
            // Add active class to selected label
            if (this.checked) {
                this.nextElementSibling.classList.add('active');
            }
        });
    });
}

function initializeLoadingStates() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            const submitButton = form.querySelector('button[type="submit"]');
            if (submitButton) {
                showLoadingState(submitButton);
            }
        });
    });
}

function showLoadingState(button) {
    const originalText = button.innerHTML;
    const loadingText = button.dataset.loading || 'Processing...';
    
    button.innerHTML = `
        <span class="loading-spinner me-2"></span>
        ${loadingText}
    `;
    button.disabled = true;
    
    // Store original text for potential restoration
    button.dataset.originalText = originalText;
}

function hideLoadingState(button) {
    if (button.dataset.originalText) {
        button.innerHTML = button.dataset.originalText;
        button.disabled = false;
    }
}

function initializeBootstrapComponents() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
}

// Utility functions
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showAlert('Copied to clipboard!', 'success');
    }).catch(function(err) {
        console.error('Could not copy text: ', err);
        showAlert('Failed to copy to clipboard', 'danger');
    });
}

// Quiz-specific functionality
function initializeQuizFeatures() {
    // Auto-save quiz progress
    const quizForm = document.getElementById('quizForm');
    if (quizForm) {
        saveQuizProgress(quizForm);
        loadQuizProgress(quizForm);
    }
    
    // Add keyboard navigation
    addKeyboardNavigation();
    
    // Add time tracking
    startTimeTracking();
}

function saveQuizProgress(form) {
    const inputs = form.querySelectorAll('input[type="radio"]');
    inputs.forEach(input => {
        input.addEventListener('change', function() {
            const formData = new FormData(form);
            const progressData = {};
            
            for (let [key, value] of formData.entries()) {
                progressData[key] = value;
            }
            
            localStorage.setItem('quizProgress', JSON.stringify(progressData));
        });
    });
}

function loadQuizProgress(form) {
    const savedProgress = localStorage.getItem('quizProgress');
    if (savedProgress) {
        const progressData = JSON.parse(savedProgress);
        
        for (let [key, value] of Object.entries(progressData)) {
            const input = form.querySelector(`input[name="${key}"][value="${value}"]`);
            if (input) {
                input.checked = true;
            }
        }
    }
}

function addKeyboardNavigation() {
    document.addEventListener('keydown', function(event) {
        const currentQuestion = document.querySelector('.question-card:focus-within');
        if (!currentQuestion) return;
        
        const options = currentQuestion.querySelectorAll('input[type="radio"]');
        const currentOption = currentQuestion.querySelector('input[type="radio"]:checked');
        
        if (event.key >= '1' && event.key <= '4') {
            const optionIndex = parseInt(event.key) - 1;
            if (options[optionIndex]) {
                options[optionIndex].checked = true;
                options[optionIndex].dispatchEvent(new Event('change'));
            }
        }
    });
}

function startTimeTracking() {
    const startTime = Date.now();
    
    window.addEventListener('beforeunload', function() {
        const endTime = Date.now();
        const timeSpent = Math.round((endTime - startTime) / 1000);
        localStorage.setItem('quizTimeSpent', timeSpent);
    });
}

// Results page functionality
function initializeResultsFeatures() {
    animateResults();
    generateShareableLink();
    setupPrintFunctionality();
}

function animateResults() {
    const resultCards = document.querySelectorAll('.question-result-card');
    
    // Intersection Observer for scroll animations
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                setTimeout(() => {
                    entry.target.classList.add('slide-in');
                }, index * 100);
            }
        });
    }, {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    });
    
    resultCards.forEach(card => {
        observer.observe(card);
    });
}

function generateShareableLink() {
    const shareButton = document.getElementById('shareResults');
    if (shareButton) {
        shareButton.addEventListener('click', function() {
            const url = window.location.href;
            copyToClipboard(url);
        });
    }
}

function setupPrintFunctionality() {
    const printButton = document.getElementById('printResults');
    if (printButton) {
        printButton.addEventListener('click', function() {
            window.print();
        });
    }
}

// Error handling
window.addEventListener('error', function(event) {
    console.error('JavaScript Error:', event.error);
    // Could send error reports to analytics service
});

// Performance monitoring
window.addEventListener('load', function() {
    const loadTime = performance.now();
    console.log(`Page loaded in ${loadTime.toFixed(2)}ms`);
});

// Export functions for use in other scripts
window.QuizApp = {
    showAlert,
    copyToClipboard,
    showLoadingState,
    hideLoadingState,
    initializeQuizFeatures,
    initializeResultsFeatures
};
