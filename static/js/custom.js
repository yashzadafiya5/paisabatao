// expense_tracker/static/js/custom.js

const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;

// Helper to get CSRF token
function getCSRFToken(name = 'csrftoken') {
    return document.cookie
        .split('; ')
        .find(row => row.startsWith(name + '='))
        ?.split('=')[1] || '';
}

// Function to start speech recording
function startRecording() {
    const transcriptInput = document.getElementById("transcript");
    const msgBox = document.getElementById("msg"); // Get the message box

    if (!SpeechRec) {
        transcriptInput.value = "Speech Recognition not supported in your browser.";
        if (msgBox) {
            msgBox.className = 'alert alert-danger';
            msgBox.textContent = "❌ Browser does not support Web Speech API. Please use Chrome or Edge.";
        }
        Swal.fire({
            icon: 'error',
            title: 'Browser Not Supported',
            text: 'Your browser does not support Web Speech API. Please use Chrome or Edge.',
            confirmButtonColor: '#F44336',
            customClass: {
                popup: 'swal-custom-popup',
                title: 'swal-custom-title',
                content: 'swal-custom-content'
            }
        });
        return;
    }

    const recognition = new SpeechRec();
    const langSelect = document.getElementById("langSelect");
    recognition.lang = langSelect ? langSelect.value : 'en-IN'; // Use selected language, fallback to en-IN
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    transcriptInput.value = "Listening...";
    transcriptInput.style.borderColor = 'var(--primary-accent)'; // Accent border during listening
    if (msgBox) {
        msgBox.className = 'alert alert-info';
        msgBox.textContent = 'Listening for your command...';
    }


    recognition.onresult = (e) => {
        const transcript = e.results[0][0].transcript.trim();
        transcriptInput.value = transcript;
        transcriptInput.style.borderColor = 'var(--border-color)'; // Reset border
        sendToBackend(transcript, window.location.pathname.includes('dashboard'));
    };

    recognition.onspeechend = () => {
        recognition.stop();
        transcriptInput.style.borderColor = 'var(--border-color)'; // Reset border
        if (msgBox && msgBox.textContent === 'Listening for your command...') {
            msgBox.className = 'alert alert-info';
            msgBox.textContent = 'Speech recognition ended. No command received.';
        }
    };

    recognition.onerror = (event) => {
        transcriptInput.value = `Error: ${event.error}`;
        transcriptInput.style.borderColor = 'var(--danger-color)'; // Error border
        if (msgBox) {
            msgBox.className = 'alert alert-danger';
            msgBox.textContent = `Error during speech recognition: ${event.error}`;
        }
        console.error('Speech recognition error:', event);
        Swal.fire({
            icon: 'error',
            title: 'Speech Error',
            text: 'Could not recognize speech. Please ensure microphone is active and permissions are granted. Error: ' + event.error,
            confirmButtonColor: '#F44336',
            customClass: {
                popup: 'swal-custom-popup',
                title: 'swal-custom-title',
                content: 'swal-custom-content'
            }
        });
    };

    recognition.start();
}

// Function to send transcript/query to backend APIs
function sendToBackend(transcript, isDashboard = false) {
    const url = isDashboard ? '/api/voice-dashboard/' : '/api/voice-transcribe/';
    const msgBox = document.getElementById("msg"); // Common message box
    const totalCard = document.getElementById('totalCard'); // Dashboard total card
    const totalAmountElement = document.getElementById('totalAmount'); // Element inside total card
    const expenseTableBody = document.getElementById("expenseTable"); // Table body
    const transactionHistorySection = document.querySelector('.section-card.p-0'); // The whole transaction history section


    if (msgBox) {
        msgBox.className = 'alert alert-info';
        msgBox.textContent = 'Processing command...';
    } // Hide total card on new command

    fetch(url, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCSRFToken(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                transcript
            })
        })
        .then(res => {
            if (!res.ok) {
                // Check if response is JSON, if not, parse as text for generic error
                return res.json().catch(() => res.text().then(text => ({message: text || 'An unknown error occurred'})));
            }
            return res.json();
        })
        .then(data => {
            if (msgBox) {
                msgBox.className = `alert alert-${data.success !== false ? 'success' : 'danger'}`;
                msgBox.textContent = data.message;
            }

            // Specific logic for home page (voice_transcribe_api)
            if (!isDashboard) {
                if (data.success) {
                    Swal.fire({
                        title: '✅ Transaction Saved!',
                        text: data.message, // Use the message from backend
                        icon: 'success',
                        timer: 2000,
                        timerProgressBar: true,
                        allowOutsideClick: false,
                        customClass: {
                            popup: 'swal-custom-popup',
                            title: 'swal-custom-title',
                            content: 'swal-custom-content'
                        }
                    }).then(() => {
                         // Optionally, if your home page shows a recent transactions table,
                         // you could refresh it here via another AJAX call.
                         // For now, it just shows a success message.
                    });
                } else {
                    Swal.fire({
                        title: 'Error!',
                        text: data.message,
                        icon: 'error',
                        timer: 4000,
                        timerProgressBar: true,
                        showCloseButton: true,
                        showConfirmButton: false,
                        customClass: {
                            popup: 'swal-custom-popup',
                            title: 'swal-custom-title',
                            content: 'swal-custom-content'
                        }
                    });
                }
            }
            // Specific logic for dashboard (voice_dashboard_api)
            else {
                if (data.is_total_query) {
                    if (totalCard && totalAmountElement) {
                        totalAmountElement.textContent = `₹${data.total_amount ? data.total_amount.toFixed(2) : '0.00'}`;
                        totalCard.style.display = 'block';
                    }
                    if (expenseTableBody) { // Clear table if only total is shown
                         expenseTableBody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">Total displayed above. Use filters to see transactions.</td></tr>`;
                    }
                    // SCROLL TO TOTAL CARD FOR TOTAL QUERIES
                    if (totalCard) {
                        totalCard.scrollIntoView({ behavior: "smooth", block: "start" });
                    }
                    
                } else {
                    
                    if (expenseTableBody && data.html) {
                        expenseTableBody.innerHTML = data.html;
                    }
                    if (totalCard) totalCard.style.display = 'none'; // Ensure total card is hidden

                    // SCROLL TO TRANSACTION HISTORY TABLE FOR TRANSACTION QUERIES
                    if (transactionHistorySection) {
                        transactionHistorySection.scrollIntoView({ behavior: "smooth", block: "start" });
                    }
                }
            }
        })
        .catch(error => {
            console.error('Fetch error:', error);
            if (msgBox) {
                msgBox.className = 'alert alert-danger';
                msgBox.textContent = "❌ Error processing request.";
            }
            Swal.fire({
                title: 'Error!',
                text: "Something went wrong while communicating with the server. Please check your network.",
                icon: 'error',
                timer: 4000,
                timerProgressBar: true,
                showCloseButton: true,
                showConfirmButton: false,
                customClass: {
                    popup: 'swal-custom-popup',
                    title: 'swal-custom-title',
                    content: 'swal-custom-content'
                }
            });
        });
}

// Function for manual search on dashboard
function searchFromBox() {
    const query = document.getElementById("manualSearch").value.trim();
    if (query) {
        sendToBackend(query, true); // Always dashboard API for manual search box
    } else {
        const msgBox = document.getElementById("msg");
        if (msgBox) {
            msgBox.className = 'alert alert-warning';
            msgBox.textContent = 'Please enter a command to search.';
        }
        Swal.fire({
            icon: 'warning',
            title: 'Empty Command',
            text: 'Please type something in the search box.',
            confirmButtonColor: '#FFC107',
            customClass: {
                popup: 'swal-custom-popup',
                title: 'swal-custom-title',
                content: 'swal-custom-content'
            }
        });
    }
}

// Function to set form fields from quick add categories (Home page)
function setCategory(category, mode) {
    document.getElementById('categorySelect').value = category;
    document.getElementById('modeSelect').value = mode;
    // Scroll to form for better UX
    const formSection = document.getElementById("manualForm");
    if (formSection) {
        formSection.scrollIntoView({ behavior: "smooth", block: "start" });
    }
}

// DOM Content Loaded Handler
document.addEventListener("DOMContentLoaded", () => {
    AOS.init({
        duration: 700, /* Slightly faster */
        once: true,
        disable: 'mobile'
    });

    // Language Persistence Logic
    const langSelect = document.getElementById("langSelect");
    if (langSelect) {
        const savedLang = localStorage.getItem("selectedLang") || 'en-IN'; // Default to en-IN
        langSelect.value = savedLang;

        langSelect.addEventListener("change", () => {
            const selectedLang = langSelect.value;
            localStorage.setItem("selectedLang", selectedLang);
            console.log('Language changed to:', selectedLang);
            Swal.fire({
                icon: 'info',
                title: 'Language Changed',
                text: `App language set to ${langSelect.options[langSelect.selectedIndex].text}`,
                showConfirmButton: false,
                timer: 1500,
                timerProgressBar: true,
                customClass: {
                    popup: 'swal-custom-popup',
                    title: 'swal-custom-title',
                    content: 'swal-custom-content'
                }
            });
        });
    }

    // Dashboard Filter Form AJAX Submission
    const filterForm = document.getElementById('filterForm');
    if (filterForm) {
        filterForm.addEventListener('submit', e => {
            e.preventDefault();

            const params = new URLSearchParams(new FormData(filterForm)).toString();
            const msgBox = document.getElementById("msg");
            const totalCard = document.getElementById('totalCard'); // Hide total card on filter
            const transactionHistorySection = document.querySelector('.section-card.p-0'); // The whole transaction history section


            if (msgBox) {
                msgBox.className = 'alert alert-info';
                msgBox.textContent = 'Applying filters...';
            }
            if (totalCard) totalCard.style.display = 'none'; // Hide total card
            const submitBtn = filterForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.textContent = "Filtering...";
            fetch(`/filter-expenses-api/?${params}`, {
                method: 'GET',
                headers: { 'X-Requested-With': 'XMLHttpRequest' } // Indicate AJAX request
            })
            .then(res => res.json())
            .then(data => {
                document.getElementById('expenseTable').innerHTML = data.html;
                submitBtn.disabled = false;
                submitBtn.textContent = "Apply Filters";
                if (msgBox) {
                    msgBox.className = 'alert alert-success';
                    msgBox.textContent = data.message;
                }
                // SCROLL TO TRANSACTION HISTORY TABLE AFTER APPLYING FILTERS
                if (transactionHistorySection) {
                    transactionHistorySection.scrollIntoView({ behavior: "smooth", block: "start" });
                }
            })
            .catch(err => {
                console.error('Filter error:', err);
                if (msgBox) {
                    msgBox.className = 'alert alert-danger';
                    msgBox.textContent = "❌ Failed to filter data!";
                }
                Swal.fire({
                    icon: 'error',
                    title: 'Filter Error',
                    text: 'Could not apply filters. Please try again.',
                    confirmButtonColor: '#F44336',
                    customClass: {
                        popup: 'swal-custom-popup',
                        title: 'swal-custom-title',
                        content: 'swal-custom-content'
                    }
                });
            });
        });

        // Set initial filter values from URL on page load (for dashboard filters)
        const urlParams = new URLSearchParams(window.location.search);
        document.getElementById('start_date').value = urlParams.get('start_date') || '';
        document.getElementById('end_date').value = urlParams.get('end_date') || '';
        document.getElementById('category').value = urlParams.get('category') || '';
        document.getElementById('mode').value = urlParams.get('mode') || '';
        document.getElementById('type').value = urlParams.get('type') || '';
    }

    // Manual Form Submission Success (Home Page)
    const manualFormElement = document.getElementById('manualForm');
    if (manualFormElement) {
        const form = manualFormElement.querySelector('form');
        form.addEventListener('submit', function(event) {
            // Django's messages framework handles the actual success/error,
            // so we don't need a Swal.fire here for success for manual submission,
            // unless you want an *additional* client-side pop-up.
            // The existing backend `messages.success` will render in the template.
        });
    }
});


