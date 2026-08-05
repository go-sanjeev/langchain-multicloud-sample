const API_BASE_URL = 'http://127.0.0.1:8000';
let sessionId = null;

// DOM Elements
const messagesContainer = document.getElementById('messagesContainer');
const welcomeContainer = document.getElementById('welcomeContainer');
const chatForm = document.getElementById('chatForm');
const chatInput = document.getElementById('chatInput');
const activePlatformBadge = document.getElementById('activePlatformBadge');
const activeModelValue = document.getElementById('activeModelValue');
const connectionStatus = document.getElementById('connectionStatus');
const connectionStatusText = document.getElementById('connectionStatusText');
const clearChatBtn = document.getElementById('clearChatBtn');
const sendBtn = document.getElementById('sendBtn');

// Initialize on page load
window.addEventListener('DOMContentLoaded', () => {
    checkBackendHealth();
    chatForm.addEventListener('submit', handleFormSubmit);
    clearChatBtn.addEventListener('click', resetSession);
});

/**
 * Checks backend health and updates the status panel.
 */
async function checkBackendHealth() {
    try {
        updateConnectionStatus('pending', 'Connecting to backend...');
        const response = await fetch(`${API_BASE_URL}/health`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        
        // Update connection status UI
        updateConnectionStatus('online', 'Connected to backend');
        
        // Update active platform and model info safely
        activePlatformBadge.textContent = data.platform;
        activeModelValue.textContent = data.configured_model;
    } catch (error) {
        console.error('Failed to connect to backend service:', error);
        updateConnectionStatus('offline', 'Backend unreachable');
        activePlatformBadge.textContent = 'Disconnected';
        activeModelValue.textContent = 'None';
    }
}

/**
 * Updates status indicator styles and message text.
 */
function updateConnectionStatus(status, text) {
    connectionStatusText.textContent = text;
    connectionStatus.className = 'status-indicator'; // clear classes
    
    if (status === 'online') {
        connectionStatus.classList.add('online');
    } else if (status === 'offline') {
        connectionStatus.classList.add('offline');
    }
}

/**
 * Creates and appends a message bubble safely without innerHTML.
 */
function appendMessage(sender, text) {
    // Hide welcome container on first message
    if (welcomeContainer && welcomeContainer.style.display !== 'none') {
        welcomeContainer.style.display = 'none';
    }

    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', sender);

    const avatarDiv = document.createElement('div');
    avatarDiv.classList.add('avatar');
    avatarDiv.textContent = sender === 'user' ? 'U' : 'AI';

    const bubbleDiv = document.createElement('div');
    bubbleDiv.classList.add('bubble');
    bubbleDiv.textContent = text;

    messageDiv.appendChild(avatarDiv);
    messageDiv.appendChild(bubbleDiv);
    messagesContainer.appendChild(messageDiv);
    
    // Auto-scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Appends a typing indicator.
 */
function appendTypingIndicator() {
    const indicatorDiv = document.createElement('div');
    indicatorDiv.id = 'typingIndicator';
    indicatorDiv.classList.add('message', 'ai');

    const avatarDiv = document.createElement('div');
    avatarDiv.classList.add('avatar');
    avatarDiv.textContent = 'AI';

    const bubbleDiv = document.createElement('div');
    bubbleDiv.classList.add('bubble');
    
    const typingContainer = document.createElement('div');
    typingContainer.classList.add('typing-indicator');
    
    for (let i = 0; i < 3; i++) {
        const dot = document.createElement('div');
        dot.classList.add('typing-dot');
        typingContainer.appendChild(dot);
    }
    
    bubbleDiv.appendChild(typingContainer);
    indicatorDiv.appendChild(avatarDiv);
    indicatorDiv.appendChild(bubbleDiv);
    messagesContainer.appendChild(indicatorDiv);
    
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Removes the typing indicator if it exists.
 */
function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

/**
 * Form submit handler for user chats.
 */
async function handleFormSubmit(event) {
    event.preventDefault();
    const queryText = chatInput.value.trim();
    if (!queryText) return;

    // Echo user message
    appendMessage('user', queryText);
    chatInput.value = '';
    
    // Disable inputs during processing
    setFormLoading(true);
    appendTypingIndicator();

    try {
        const response = await fetch(`${API_BASE_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: queryText,
                session_id: sessionId
            })
        });

        removeTypingIndicator();

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || `Server returned error status: ${response.status}`);
        }

        const data = await response.json();
        
        // Save session context
        sessionId = data.session_id;
        
        // Show AI agent output
        appendMessage('ai', data.response);
    } catch (error) {
        removeTypingIndicator();
        console.error('Error sending query:', error);
        appendMessage('ai', `System Error: ${error.message}. Please verify the backend logs and credentials.`);
    } finally {
        setFormLoading(false);
    }
}

/**
 * Toggles disabled state of input and send button.
 */
function setFormLoading(isLoading) {
    chatInput.disabled = isLoading;
    sendBtn.disabled = isLoading;
    if (!isLoading) {
        chatInput.focus();
    }
}

/**
 * Resets local session state and clears chat history.
 */
function resetSession() {
    // Safe cleaning method
    messagesContainer.replaceChildren();
    
    // Reset welcome view
    if (welcomeContainer) {
        welcomeContainer.style.display = 'flex';
        messagesContainer.appendChild(welcomeContainer);
    }
    
    sessionId = null;
    chatInput.value = '';
    setFormLoading(false);
}
