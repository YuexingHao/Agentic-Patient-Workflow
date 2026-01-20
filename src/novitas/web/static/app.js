/**
 * Novitas V2 - Health Feed Dashboard JavaScript
 * Handles API calls, rendering, and UI interactions
 */

const API_BASE = '';
const USER_ID = 'sample-user-1';

// State
let allCards = [];
let currentFilter = 'all';
let chatMessages = [];
let isListening = false;
let recognition = null;
let currentProviderSuggestions = [];

// ============================================================================
// API Functions
// ============================================================================

async function fetchFeed() {
    try {
        const response = await fetch(`${API_BASE}/feed/${USER_ID}`);
        if (!response.ok) throw new Error('Failed to fetch feed');
        return await response.json();
    } catch (error) {
        console.error('Error fetching feed:', error);
        return [];
    }
}

async function fetchUserProfile() {
    try {
        const response = await fetch(`${API_BASE}/users/${USER_ID}`);
        if (!response.ok) throw new Error('Failed to fetch user');
        return await response.json();
    } catch (error) {
        console.error('Error fetching user:', error);
        return null;
    }
}

async function searchProviders(specialty, state, city) {
    const params = new URLSearchParams();
    if (specialty) params.append('specialty', specialty);
    if (state) params.append('state', state);
    if (city) params.append('city', city);
    params.append('limit', '20');

    try {
        const response = await fetch(`${API_BASE}/providers/search?${params}`);
        if (!response.ok) throw new Error('Failed to search providers');
        return await response.json();
    } catch (error) {
        console.error('Error searching providers:', error);
        return [];
    }
}

async function sendChatMessage(message) {
    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: USER_ID, message })
        });
        if (!response.ok) throw new Error('Failed to send message');
        return await response.json();
    } catch (error) {
        console.error('Error sending chat message:', error);
        // Fallback to simulated response if API not available
        return simulateConciergeResponse(message);
    }
}

// Simulated concierge agent response (until full backend implementation)
function simulateConciergeResponse(message) {
    const lowerMessage = message.toLowerCase();

    // Check for knee pain / orthopedic related queries
    if (lowerMessage.includes('knee') || lowerMessage.includes('orthopedic')) {
        return {
            response: "That sounds like it could be a potential meniscus or ligament issue. Running puts stress on your knees, and pain during activity often indicates inflammation or a minor injury. I'd recommend seeing an orthopedic specialist. Let me find some in-network options for you.",
            providers: [
                { name: "Dr. Sarah Chen", specialty: "Orthopedic Surgery", distance: "2.3 mi", rating: "4.9", npi: "1234567890" },
                { name: "Dr. Michael Rodriguez", specialty: "Sports Medicine", distance: "3.1 mi", rating: "4.8", npi: "0987654321" },
                { name: "Dr. Jennifer Park", specialty: "Orthopedic Surgery", distance: "4.5 mi", rating: "4.7", npi: "1122334455" }
            ],
            action: "book_appointment"
        };
    }

    // Check for deductible/insurance queries
    if (lowerMessage.includes('deductible') || lowerMessage.includes('insurance')) {
        return {
            response: "Based on your insurance plan (Blue Shield Gold PPO), you've met $1,200 of your $2,000 annual deductible. That means you have $800 remaining before your plan covers 90% of most services. Your preventive care visits are covered at 100% regardless of deductible.",
            providers: null,
            action: null
        };
    }

    // Check for specialist queries  
    if (lowerMessage.includes('specialist') || lowerMessage.includes('find') || lowerMessage.includes('doctor')) {
        return {
            response: "I'd be happy to help you find a specialist. Based on your location and insurance network, I've found several highly-rated providers nearby. You can select one to learn more or book an appointment.",
            providers: [
                { name: "Dr. Emily Watson", specialty: "Internal Medicine", distance: "1.5 mi", rating: "4.9", npi: "5544332211" },
                { name: "Dr. James Liu", specialty: "Family Medicine", distance: "2.0 mi", rating: "4.8", npi: "6677889900" }
            ],
            action: "book_appointment"
        };
    }

    // Default response
    return {
        response: "I understand you're asking about your health. Could you tell me more about what specific symptoms you're experiencing, or what type of care you're looking for? I can help you find providers, understand your insurance benefits, or answer questions about your health record.",
        providers: null,
        action: null
    };
}

// ============================================================================
// Rendering Functions
// ============================================================================

function renderCards(cards) {
    const container = document.getElementById('cards-container');

    if (cards.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>No recommendations found. Try a different filter.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = cards.map(card => renderCard(card)).join('');
}

function renderCard(card) {
    const typeLabels = {
        'price_arbitrage': '💰 Cost Savings',
        'benefit_discovery': '🎁 Unused Benefit',
        'error_detection': '⚠️ Billing Alert',
        'preventive_care': '📅 Preventive Care'
    };

    const priorityLabels = {
        'urgent': 'Urgent',
        'high': 'High Priority',
        'medium': 'Medium',
        'low': 'Suggestion'
    };

    const savingsHtml = card.potential_savings
        ? `<span class="card-savings">Save $${card.potential_savings.toLocaleString()}</span>`
        : '';

    return `
        <article class="recommendation-card" data-card-id="${card.card_id}">
            <div class="card-header ${card.card_type}">
                ${typeLabels[card.card_type] || card.card_type}
            </div>
            <div class="card-body">
                <div class="card-icon">${card.icon || '📋'}</div>
                <h3 class="card-title">${escapeHtml(card.title)}</h3>
                <p class="card-description">${escapeHtml(card.description)}</p>
                <div class="card-footer">
                    <span class="card-priority">
                        <span class="priority-dot ${card.priority}"></span>
                        ${priorityLabels[card.priority]}
                    </span>
                    ${savingsHtml}
                </div>
            </div>
        </article>
    `;
}

function renderProviders(providers) {
    const container = document.getElementById('providers-results');

    if (providers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>No providers found. Try adjusting your search criteria.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = providers.map(provider => `
        <div class="provider-card">
            <div class="provider-name">${escapeHtml(provider.name)}</div>
            <div class="provider-specialty">${escapeHtml(provider.specialty || 'General')}</div>
            ${provider.address ? `
                <div class="provider-address">
                    ${escapeHtml(provider.address.address_1)}<br>
                    ${escapeHtml(provider.address.city)}, ${escapeHtml(provider.address.state)} ${escapeHtml(provider.address.postal_code)}
                </div>
                ${provider.address.telephone_number ? `
                    <div class="provider-phone">📞 ${escapeHtml(provider.address.telephone_number)}</div>
                ` : ''}
            ` : ''}
        </div>
    `).join('');
}

function renderProfile(user) {
    const container = document.getElementById('profile-content');

    if (!user) {
        container.innerHTML = '<p class="empty-state">Failed to load profile</p>';
        return;
    }

    container.innerHTML = `
        <div class="profile-section">
            <h3>Personal Info</h3>
            <div class="profile-value">${escapeHtml(user.name)}</div>
            <p>${user.age} years old • ${user.gender}</p>
            <p>ZIP: ${user.zip_code}</p>
        </div>
        <div class="profile-section">
            <h3>Insurance</h3>
            <div class="profile-value">${escapeHtml(user.insurance?.plan_name || 'No insurance')}</div>
            <p>${escapeHtml(user.insurance?.carrier || '')}</p>
            <p>Deductible met: $${user.insurance?.deductible_met?.toLocaleString() || 0}</p>
        </div>
        <div class="profile-section">
            <h3>Medical Record</h3>
            <p>${user.medical_record?.conditions || 0} Active Conditions</p>
            <p>${user.medical_record?.medications || 0} Medications</p>
            <p>${user.medical_record?.allergies || 0} Allergies</p>
        </div>
        <div class="profile-section">
            <h3>Claims History</h3>
            <div class="profile-value">${user.claims_count || 0} claims</div>
            <p>Last physical: ${user.medical_record?.last_physical || 'Unknown'}</p>
        </div>
    `;
}

function updateStats(cards) {
    const counts = { urgent: 0, high: 0, medium: 0, low: 0 };
    cards.forEach(card => {
        if (counts.hasOwnProperty(card.priority)) {
            counts[card.priority]++;
        }
    });

    document.getElementById('stat-urgent').textContent = counts.urgent;
    document.getElementById('stat-high').textContent = counts.high;
    document.getElementById('stat-medium').textContent = counts.medium;
    document.getElementById('stat-low').textContent = counts.low;

    // Total savings
    const totalSavings = cards.reduce((sum, card) => sum + (card.potential_savings || 0), 0);
    document.getElementById('total-savings').textContent = `$${totalSavings.toLocaleString()}`;
}

// ============================================================================
// Chat Functions
// ============================================================================

function renderChatMessage(message, role = 'user') {
    const container = document.getElementById('chat-messages');

    // Remove welcome message on first message
    const welcome = container.querySelector('.chat-welcome');
    if (welcome) welcome.remove();

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    messageDiv.textContent = message;
    container.appendChild(messageDiv);

    container.scrollTop = container.scrollHeight;
}

function showTypingIndicator() {
    const container = document.getElementById('chat-messages');
    const typing = document.createElement('div');
    typing.className = 'message assistant message-typing';
    typing.id = 'typing-indicator';
    typing.innerHTML = `
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
    `;
    container.appendChild(typing);
    container.scrollTop = container.scrollHeight;
}

function hideTypingIndicator() {
    const typing = document.getElementById('typing-indicator');
    if (typing) typing.remove();
}

function updateGuidancePanel(providers) {
    const content = document.getElementById('guidance-content');
    const voiceExec = document.getElementById('voice-execution');

    if (!providers || providers.length === 0) {
        content.innerHTML = '<p class="guidance-empty">Provider recommendations and booking options will appear here based on your conversation.</p>';
        voiceExec.style.display = 'none';
        return;
    }

    currentProviderSuggestions = providers;

    content.innerHTML = providers.map((provider, index) => `
        <div class="guidance-provider" data-index="${index}">
            <div class="guidance-provider-name">${escapeHtml(provider.name)}</div>
            <div class="guidance-provider-specialty">${escapeHtml(provider.specialty)}</div>
            <div class="guidance-provider-meta">
                <span>📍 ${provider.distance}</span>
                <span>⭐ ${provider.rating}</span>
            </div>
            <div class="guidance-provider-action">
                <button class="btn-book" data-provider-index="${index}">Book Appointment</button>
            </div>
        </div>
    `).join('');

    // Show voice execution option
    voiceExec.style.display = 'block';
}

async function handleChatSubmit() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();

    if (!message) return;

    // Clear input
    input.value = '';

    // Add user message to chat
    renderChatMessage(message, 'user');
    chatMessages.push({ role: 'user', content: message });

    // Show typing indicator
    showTypingIndicator();

    // Get response from concierge agent
    const response = await sendChatMessage(message);

    // Hide typing and show response
    hideTypingIndicator();
    renderChatMessage(response.response, 'assistant');
    chatMessages.push({ role: 'assistant', content: response.response });

    // Update guidance panel with provider suggestions
    if (response.providers) {
        updateGuidancePanel(response.providers);
    }
}

function handleQuickPrompt(prompt) {
    document.getElementById('chat-input').value = prompt;
    handleChatSubmit();
}

// Voice Input
function initVoiceRecognition() {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        console.log('Speech recognition not supported');
        return null;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognizer = new SpeechRecognition();
    recognizer.continuous = false;
    recognizer.interimResults = false;
    recognizer.lang = 'en-US';

    recognizer.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        document.getElementById('chat-input').value = transcript;
        stopListening();
        // Auto-submit after voice input
        setTimeout(() => handleChatSubmit(), 300);
    };

    recognizer.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        stopListening();
    };

    recognizer.onend = () => {
        stopListening();
    };

    return recognizer;
}

function startListening() {
    if (!recognition) {
        recognition = initVoiceRecognition();
    }

    if (recognition) {
        isListening = true;
        document.getElementById('voice-btn').classList.add('listening');
        recognition.start();
    }
}

function stopListening() {
    isListening = false;
    document.getElementById('voice-btn').classList.remove('listening');
    if (recognition) {
        try { recognition.stop(); } catch (e) { }
    }
}

function toggleVoiceInput() {
    if (isListening) {
        stopListening();
    } else {
        startListening();
    }
}

// Voice Execution
function approveVoiceCall() {
    const voiceExec = document.getElementById('voice-execution');
    voiceExec.innerHTML = `
        <div class="call-status active">
            <span class="call-status-icon">📞</span>
            <div class="call-status-text">
                <div class="call-status-title">Calling provider...</div>
                <div class="call-status-subtitle">Booking appointment with ${currentProviderSuggestions[0]?.name || 'provider'}</div>
            </div>
        </div>
    `;

    // Simulate call completion
    setTimeout(() => {
        voiceExec.innerHTML = `
            <div class="call-status active">
                <span class="call-status-icon">✅</span>
                <div class="call-status-text">
                    <div class="call-status-title">Appointment Booked!</div>
                    <div class="call-status-subtitle">Thursday, Feb 20 at 2:30 PM with ${currentProviderSuggestions[0]?.name || 'provider'}</div>
                </div>
            </div>
        `;

        // Add confirmation to chat
        renderChatMessage(`Great news! I've booked your appointment with ${currentProviderSuggestions[0]?.name || 'the provider'} for Thursday, February 20th at 2:30 PM. You'll receive a confirmation email shortly.`, 'assistant');
    }, 2500);
}

function declineVoiceCall() {
    document.getElementById('voice-execution').style.display = 'none';
    renderChatMessage("No problem! Let me know if you'd like to choose a different provider or book at another time.", 'assistant');
}

// ============================================================================
// Event Handlers
// ============================================================================

function setupEventListeners() {
    // Navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', async (e) => {
            e.preventDefault();
            const view = item.dataset.view;

            // Update active nav
            document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
            item.classList.add('active');

            // Show view
            document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
            document.getElementById(`${view}-view`).classList.add('active');

            // Update title
            const titles = {
                feed: ['Health Feed', 'Personalized recommendations based on your health profile'],
                chat: ['Health Concierge', 'Ask questions and get personalized guidance'],
                providers: ['Find Providers', 'Search for healthcare providers in your area'],
                profile: ['Your Profile', 'View and manage your health information']
            };
            document.getElementById('page-title').textContent = titles[view][0];
            document.getElementById('page-subtitle').textContent = titles[view][1];

            // Load data if needed
            if (view === 'profile') {
                const user = await fetchUserProfile();
                renderProfile(user);
            }
        });
    });

    // Filter tabs
    document.querySelectorAll('.filter-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            const filter = tab.dataset.filter;
            currentFilter = filter;

            // Update active tab
            document.querySelectorAll('.filter-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            // Filter cards
            const filteredCards = filter === 'all'
                ? allCards
                : allCards.filter(card => card.card_type === filter);
            renderCards(filteredCards);
        });
    });

    // Provider search
    document.getElementById('search-providers').addEventListener('click', async () => {
        const specialty = document.getElementById('specialty').value;
        const state = document.getElementById('state').value.toUpperCase();
        const city = document.getElementById('city').value;

        document.getElementById('providers-results').innerHTML = `
            <div class="loading">
                <div class="spinner"></div>
                <p>Searching providers...</p>
            </div>
        `;

        const providers = await searchProviders(specialty, state, city);
        renderProviders(providers);
    });

    // Card click - show modal
    document.getElementById('cards-container').addEventListener('click', (e) => {
        const card = e.target.closest('.recommendation-card');
        if (card) {
            const cardId = card.dataset.cardId;
            const cardData = allCards.find(c => c.card_id === cardId);
            if (cardData) {
                showModal(cardData);
            }
        }
    });

    // Modal close
    document.getElementById('modal-close').addEventListener('click', hideModal);
    document.getElementById('card-modal').addEventListener('click', (e) => {
        if (e.target === e.currentTarget) hideModal();
    });

    // Chat input
    document.getElementById('chat-input').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            handleChatSubmit();
        }
    });

    document.getElementById('send-btn').addEventListener('click', handleChatSubmit);

    // Voice input
    document.getElementById('voice-btn').addEventListener('click', toggleVoiceInput);

    // Quick prompts
    document.querySelectorAll('.quick-prompt').forEach(btn => {
        btn.addEventListener('click', () => {
            handleQuickPrompt(btn.dataset.prompt);
        });
    });

    // Voice execution approval
    document.getElementById('approve-call').addEventListener('click', approveVoiceCall);
    document.getElementById('decline-call').addEventListener('click', declineVoiceCall);

    // Book button in guidance panel
    document.getElementById('guidance-content').addEventListener('click', (e) => {
        const btn = e.target.closest('.btn-book');
        if (btn) {
            const index = parseInt(btn.dataset.providerIndex);
            const provider = currentProviderSuggestions[index];
            if (provider) {
                renderChatMessage(`I'd like to book an appointment with ${provider.name}.`, 'user');
                document.getElementById('voice-execution').style.display = 'block';
            }
        }
    });
}

function showModal(card) {
    const modal = document.getElementById('card-modal');
    const body = document.getElementById('modal-body');

    const actionsHtml = card.actions?.map(action => `
        <button class="btn-primary" style="margin-right: 8px; margin-bottom: 8px;">
            ${escapeHtml(action.label)}
        </button>
    `).join('') || '';

    body.innerHTML = `
        <h2 style="margin-bottom: 16px;">${escapeHtml(card.title)}</h2>
        <p style="color: var(--text-secondary); margin-bottom: 24px; line-height: 1.8;">
            ${escapeHtml(card.description)}
        </p>
        ${card.potential_savings ? `
            <div style="background: var(--card-price); padding: 16px; border-radius: var(--radius-md); margin-bottom: 24px;">
                <span style="opacity: 0.9;">Potential Savings</span>
                <div style="font-size: 32px; font-weight: 700;">$${card.potential_savings.toLocaleString()}</div>
            </div>
        ` : ''}
        <div style="margin-top: 24px;">
            ${actionsHtml}
        </div>
    `;

    modal.classList.add('active');
}

function hideModal() {
    document.getElementById('card-modal').classList.remove('active');
}

// ============================================================================
// Utilities
// ============================================================================

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================================================
// Initialization
// ============================================================================

async function init() {
    setupEventListeners();

    // Fetch user info
    const user = await fetchUserProfile();
    if (user) {
        document.getElementById('user-name').textContent = user.name;
    }

    // Fetch feed
    allCards = await fetchFeed();
    updateStats(allCards);
    renderCards(allCards);

    // Initialize voice recognition
    recognition = initVoiceRecognition();
}

// Start the app
document.addEventListener('DOMContentLoaded', init);
