/**
 * Novitas Pro - Health Dashboard Application
 * Investor-ready frontend with real authentication and LLM chat
 */

// ============================================
// Configuration
// ============================================
const API_BASE = '';
const STORAGE_TOKEN_KEY = 'novitas_token';
const STORAGE_USER_KEY = 'novitas_user';

// ============================================
// State Management
// ============================================
const state = {
    token: localStorage.getItem(STORAGE_TOKEN_KEY),
    user: JSON.parse(localStorage.getItem(STORAGE_USER_KEY) || 'null'),
    currentView: 'feed',
    currentSessionId: null,
    chatSessions: [],
    cards: [],
    isLoading: false
};

// ============================================
// DOM Elements
// ============================================
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => document.querySelectorAll(selector);

// ============================================
// Authentication
// ============================================
async function login(email, password) {
    const response = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Login failed');
    }

    const data = await response.json();
    state.token = data.access_token;
    localStorage.setItem(STORAGE_TOKEN_KEY, data.access_token);

    // Fetch user info
    await fetchCurrentUser();
    return data;
}

async function register(email, password, firstName, lastName) {
    const response = await fetch(`${API_BASE}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            email,
            password,
            first_name: firstName,
            last_name: lastName
        })
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Registration failed');
    }

    return await response.json();
}

async function fetchCurrentUser() {
    const response = await fetchWithAuth('/auth/me');
    if (response.ok) {
        state.user = await response.json();
        localStorage.setItem(STORAGE_USER_KEY, JSON.stringify(state.user));
        updateUserUI();
    }
}

function logout() {
    state.token = null;
    state.user = null;
    localStorage.removeItem(STORAGE_TOKEN_KEY);
    localStorage.removeItem(STORAGE_USER_KEY);
    showAuthModal();
}

async function fetchWithAuth(url, options = {}) {
    const headers = {
        ...options.headers,
        'Authorization': `Bearer ${state.token}`
    };
    return fetch(`${API_BASE}${url}`, { ...options, headers });
}

// ============================================
// Auth UI
// ============================================
function showAuthModal() {
    $('#auth-overlay').classList.remove('hidden');
    $('#app').style.opacity = '0.3';
}

function hideAuthModal() {
    $('#auth-overlay').classList.add('hidden');
    $('#app').style.opacity = '1';
}

function showLoginForm() {
    $('#login-form').classList.remove('hidden');
    $('#register-form').classList.add('hidden');
    $('#auth-title').textContent = 'Welcome Back';
    $('#auth-subtitle').textContent = 'Sign in to your health dashboard';
}

function showRegisterForm() {
    $('#login-form').classList.add('hidden');
    $('#register-form').classList.remove('hidden');
    $('#auth-title').textContent = 'Create Account';
    $('#auth-subtitle').textContent = 'Start your health journey with Novitas';
}

function showAuthError(message) {
    const errorEl = $('#auth-error');
    errorEl.textContent = message;
    errorEl.classList.remove('hidden');
    setTimeout(() => errorEl.classList.add('hidden'), 5000);
}

function initAuthHandlers() {
    // Login form
    $('#login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = $('#login-btn');
        const btnText = btn.querySelector('.btn-text');
        const btnLoader = btn.querySelector('.btn-loader');

        btn.disabled = true;
        btnText.classList.add('hidden');
        btnLoader.classList.remove('hidden');

        try {
            await login(
                $('#login-email').value,
                $('#login-password').value
            );
            hideAuthModal();
            initApp();
        } catch (error) {
            showAuthError(error.message);
        } finally {
            btn.disabled = false;
            btnText.classList.remove('hidden');
            btnLoader.classList.add('hidden');
        }
    });

    // Register form
    $('#register-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = $('#register-btn');
        const btnText = btn.querySelector('.btn-text');
        const btnLoader = btn.querySelector('.btn-loader');

        btn.disabled = true;
        btnText.classList.add('hidden');
        btnLoader.classList.remove('hidden');

        try {
            await register(
                $('#register-email').value,
                $('#register-password').value,
                $('#register-first').value,
                $('#register-last').value
            );
            // Auto-login after registration
            await login(
                $('#register-email').value,
                $('#register-password').value
            );
            hideAuthModal();
            initApp();
        } catch (error) {
            showAuthError(error.message);
        } finally {
            btn.disabled = false;
            btnText.classList.remove('hidden');
            btnLoader.classList.add('hidden');
        }
    });

    // Toggle forms
    $('#show-register').addEventListener('click', (e) => {
        e.preventDefault();
        showRegisterForm();
    });

    $('#show-login').addEventListener('click', (e) => {
        e.preventDefault();
        showLoginForm();
    });

    // Logout
    $('#logout-btn').addEventListener('click', logout);
}

// ============================================
// Navigation
// ============================================
function initNavigation() {
    $$('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const view = item.dataset.view;
            switchView(view);
        });
    });
}

function switchView(viewName) {
    // Update nav
    $$('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.view === viewName);
    });

    // Update views
    $$('.view').forEach(view => {
        view.classList.toggle('active', view.id === `${viewName}-view`);
    });

    // Update header
    const titles = {
        feed: ['Health Feed', 'Personalized recommendations based on your health profile'],
        chat: ['Health Concierge', 'Your AI-powered health assistant'],
        providers: ['Find Providers', 'Search for healthcare providers near you'],
        profile: ['Your Profile', 'Manage your account and health information']
    };

    const [title, subtitle] = titles[viewName] || ['', ''];
    $('#page-title').textContent = title;
    $('#page-subtitle').textContent = subtitle;

    state.currentView = viewName;

    // Load view-specific data
    if (viewName === 'chat' && state.chatSessions.length === 0) {
        loadChatSessions();
    }
}

// ============================================
// User UI Updates
// ============================================
function updateUserUI() {
    if (state.user) {
        const name = `${state.user.first_name} ${state.user.last_name}`;
        $('#user-name').textContent = name;
        $('#profile-name').textContent = name;
        $('#profile-email').textContent = state.user.email;

        // Profile created date
        if (state.user.created_at) {
            const date = new Date(state.user.created_at);
            $('#profile-created').textContent = date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        }
    }
}

// ============================================
// Feed / Cards
// ============================================
async function loadFeed() {
    const container = $('#cards-container');
    container.innerHTML = `
        <div class="loading">
            <div class="spinner"></div>
            <p>Analyzing your health data...</p>
        </div>
    `;

    try {
        // Use test user for now (can be replaced with authenticated user)
        const response = await fetch(`${API_BASE}/feed/test`);
        if (!response.ok) throw new Error('Failed to load feed');

        state.cards = await response.json();
        renderCards(state.cards);
        updateStats(state.cards);
    } catch (error) {
        container.innerHTML = `
            <div class="empty-state">
                <p>Unable to load recommendations. Please try again.</p>
            </div>
        `;
    }
}

function renderCards(cards) {
    const container = $('#cards-container');

    if (cards.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>No recommendations at this time. Check back later!</p>
            </div>
        `;
        return;
    }

    container.innerHTML = cards.map(card => `
        <div class="card ${card.priority}" data-type="${card.card_type}" data-id="${card.card_id}">
            <div class="card-header">
                <span class="card-icon">${card.icon}</span>
                <div>
                    <h3 class="card-title">${card.title}</h3>
                    <span class="card-type">${card.card_type.replace('_', ' ')}</span>
                </div>
            </div>
            <p class="card-description">${card.description}</p>
            ${card.potential_savings ? `
                <div class="card-savings">
                    <span>💰</span>
                    <span>Save $${card.potential_savings.toFixed(2)}</span>
                </div>
            ` : ''}
        </div>
    `).join('');

    // Card click handlers
    $$('.card').forEach(card => {
        card.addEventListener('click', () => {
            const cardData = state.cards.find(c => c.card_id === card.dataset.id);
            if (cardData) showCardModal(cardData);
        });
    });
}

function updateStats(cards) {
    const counts = { urgent: 0, high: 0, medium: 0, low: 0 };
    let totalSavings = 0;

    cards.forEach(card => {
        counts[card.priority] = (counts[card.priority] || 0) + 1;
        totalSavings += card.potential_savings || 0;
    });

    $('#stat-urgent').textContent = counts.urgent;
    $('#stat-high').textContent = counts.high;
    $('#stat-medium').textContent = counts.medium;
    $('#stat-low').textContent = counts.low;
    $('#total-savings').textContent = `$${totalSavings.toFixed(0)}`;
}

function initFilterTabs() {
    $$('.filter-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            $$('.filter-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            const filter = tab.dataset.filter;
            const filtered = filter === 'all'
                ? state.cards
                : state.cards.filter(c => c.card_type === filter);

            renderCards(filtered);
        });
    });
}

function showCardModal(card) {
    const modal = $('#card-modal');
    const body = $('#modal-body');

    body.innerHTML = `
        <div class="modal-card">
            <div class="card-header">
                <span class="card-icon" style="font-size: 3rem;">${card.icon}</span>
                <div>
                    <h2 class="card-title">${card.title}</h2>
                    <span class="card-type">${card.card_type.replace('_', ' ')}</span>
                </div>
            </div>
            <p class="card-description" style="margin: 24px 0; font-size: 1.05rem;">${card.description}</p>
            ${card.potential_savings ? `
                <div class="card-savings" style="font-size: 1.2rem;">
                    <span>💰</span>
                    <span>Potential savings: $${card.potential_savings.toFixed(2)}</span>
                </div>
            ` : ''}
            ${card.actions && card.actions.length > 0 ? `
                <div style="margin-top: 24px; display: flex; gap: 12px; flex-wrap: wrap;">
                    ${card.actions.map(action => `
                        <button class="btn-primary">${action.label}</button>
                    `).join('')}
                </div>
            ` : ''}
        </div>
    `;

    modal.classList.add('active');
}

// ============================================
// Chat
// ============================================
async function loadChatSessions() {
    try {
        const response = await fetchWithAuth('/chat/sessions');
        if (response.ok) {
            state.chatSessions = await response.json();
            renderChatSessions();
        }
    } catch (error) {
        console.error('Failed to load chat sessions:', error);
    }
}

function renderChatSessions() {
    const container = $('#chat-history-list');

    if (state.chatSessions.length === 0) {
        container.innerHTML = '<div class="empty-history">Start a new conversation</div>';
        return;
    }

    container.innerHTML = state.chatSessions.map(session => `
        <div class="chat-history-item ${session.id === state.currentSessionId ? 'active' : ''}" 
             data-id="${session.id}">
            <h4>${session.title}</h4>
            <time>${new Date(session.updated_at).toLocaleDateString()}</time>
        </div>
    `).join('');

    // Click handlers
    $$('.chat-history-item').forEach(item => {
        item.addEventListener('click', () => {
            loadChatSession(item.dataset.id);
        });
    });
}

async function loadChatSession(sessionId) {
    state.currentSessionId = sessionId;
    renderChatSessions();

    try {
        const response = await fetchWithAuth(`/chat/sessions/${sessionId}`);
        if (response.ok) {
            const data = await response.json();
            renderChatMessages(data.messages);
        }
    } catch (error) {
        console.error('Failed to load chat session:', error);
    }
}

function renderChatMessages(messages) {
    const container = $('#chat-messages');

    if (messages.length === 0) {
        showChatWelcome();
        return;
    }

    container.innerHTML = messages.map(msg => `
        <div class="message ${msg.role}">
            <div class="message-avatar">
                ${msg.role === 'user' ? '👤' : '🧠'}
            </div>
            <div class="message-content">
                ${formatMessage(msg.content)}
            </div>
        </div>
    `).join('');

    container.scrollTop = container.scrollHeight;
}

function formatMessage(content) {
    // Basic markdown-like formatting
    return content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/\n/g, '<br>');
}

function showChatWelcome() {
    const container = $('#chat-messages');
    container.innerHTML = `
        <div class="chat-welcome">
            <div class="welcome-icon">🧠</div>
            <h2>Your AI Health Concierge</h2>
            <p>I'm here to help you navigate your healthcare journey. Ask me about symptoms, finding providers, understanding your insurance, or preparing for appointments.</p>
            <div class="quick-prompts">
                <button class="quick-prompt" data-prompt="I've been having headaches lately">
                    🤕 "I've been having headaches lately"
                </button>
                <button class="quick-prompt" data-prompt="Find me a dermatologist nearby">
                    🏥 Find a specialist
                </button>
                <button class="quick-prompt" data-prompt="What preventive care should I get this year?">
                    📅 Preventive care check
                </button>
            </div>
        </div>
    `;

    // Rebind quick prompt handlers
    $$('.quick-prompt').forEach(btn => {
        btn.addEventListener('click', () => {
            $('#chat-input').value = btn.dataset.prompt;
            sendMessage();
        });
    });
}

async function sendMessage() {
    const input = $('#chat-input');
    const message = input.value.trim();

    if (!message || state.isLoading) return;

    // Clear input
    input.value = '';
    state.isLoading = true;
    $('#send-btn').disabled = true;

    // Show user message immediately
    appendMessage('user', message);

    // Show typing indicator
    showTypingIndicator();

    try {
        const response = await fetchWithAuth('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                session_id: state.currentSessionId
            })
        });

        if (!response.ok) {
            throw new Error('Chat request failed');
        }

        const data = await response.json();

        // Update session ID if new session
        if (!state.currentSessionId) {
            state.currentSessionId = data.session_id;
            loadChatSessions();
        }

        // Remove typing indicator and show response
        hideTypingIndicator();
        appendMessage('assistant', data.response.content);

    } catch (error) {
        hideTypingIndicator();
        appendMessage('assistant', "I'm sorry, I encountered an error. Please try again.");
        console.error('Chat error:', error);
    } finally {
        state.isLoading = false;
        $('#send-btn').disabled = false;
    }
}

function appendMessage(role, content) {
    // Remove welcome screen if present
    const welcome = $('#chat-messages .chat-welcome');
    if (welcome) welcome.remove();

    const container = $('#chat-messages');
    const div = document.createElement('div');
    div.className = `message ${role}`;
    div.innerHTML = `
        <div class="message-avatar">
            ${role === 'user' ? '👤' : '🧠'}
        </div>
        <div class="message-content">
            ${formatMessage(content)}
        </div>
    `;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function showTypingIndicator() {
    const container = $('#chat-messages');
    const div = document.createElement('div');
    div.className = 'message assistant typing';
    div.innerHTML = `
        <div class="message-avatar">🧠</div>
        <div class="message-content">
            <div class="typing-indicator">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function hideTypingIndicator() {
    const typing = $('#chat-messages .typing');
    if (typing) typing.remove();
}

function initChatHandlers() {
    // Send button
    $('#send-btn').addEventListener('click', sendMessage);

    // Enter key
    $('#chat-input').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // New chat button
    $('#new-chat-btn').addEventListener('click', () => {
        state.currentSessionId = null;
        showChatWelcome();
        renderChatSessions();
    });

    // Quick prompts
    $$('.quick-prompt').forEach(btn => {
        btn.addEventListener('click', () => {
            $('#chat-input').value = btn.dataset.prompt;
            sendMessage();
        });
    });

    // Voice button (basic implementation)
    const voiceBtn = $('#voice-btn');
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;

        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            $('#chat-input').value = transcript;
            voiceBtn.classList.remove('recording');
        };

        recognition.onerror = () => {
            voiceBtn.classList.remove('recording');
        };

        recognition.onend = () => {
            voiceBtn.classList.remove('recording');
        };

        voiceBtn.addEventListener('click', () => {
            if (voiceBtn.classList.contains('recording')) {
                recognition.stop();
            } else {
                recognition.start();
                voiceBtn.classList.add('recording');
            }
        });
    } else {
        voiceBtn.style.display = 'none';
    }
}

// ============================================
// Providers
// ============================================
async function searchProviders() {
    const specialty = $('#specialty').value;
    const state_code = $('#state').value;
    const city = $('#city').value;

    const container = $('#providers-results');
    container.innerHTML = `
        <div class="loading">
            <div class="spinner"></div>
            <p>Searching providers...</p>
        </div>
    `;

    try {
        const params = new URLSearchParams();
        if (specialty) params.append('specialty', specialty);
        if (state_code) params.append('state', state_code.toUpperCase());
        if (city) params.append('city', city);

        const response = await fetch(`${API_BASE}/providers/search?${params}`);
        if (!response.ok) throw new Error('Search failed');

        const providers = await response.json();
        renderProviders(providers);
    } catch (error) {
        container.innerHTML = `
            <div class="empty-state">
                <p>Search failed. Please try again.</p>
            </div>
        `;
    }
}

function renderProviders(providers) {
    const container = $('#providers-results');

    if (providers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>No providers found. Try adjusting your search criteria.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = providers.map(p => `
        <div class="provider-card">
            <h3 class="provider-name">${p.name}</h3>
            ${p.specialty ? `<p class="provider-specialty">${p.specialty}</p>` : ''}
            ${p.address ? `
                <p class="provider-address">
                    📍 ${p.address.city}, ${p.address.state} ${p.address.postal_code}
                    ${p.address.telephone_number ? `<br>📞 ${p.address.telephone_number}` : ''}
                </p>
            ` : ''}
        </div>
    `).join('');
}

function initProviderSearch() {
    $('#search-providers').addEventListener('click', searchProviders);

    // Enter key in search fields
    ['#specialty', '#state', '#city'].forEach(selector => {
        $(selector).addEventListener('keypress', (e) => {
            if (e.key === 'Enter') searchProviders();
        });
    });
}

// ============================================
// Modal
// ============================================
function initModal() {
    const modal = $('#card-modal');

    $('#modal-close').addEventListener('click', () => {
        modal.classList.remove('active');
    });

    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            modal.classList.remove('active');
        }
    });
}

// ============================================
// Initialize App
// ============================================
function initApp() {
    updateUserUI();
    loadFeed();
    initChatHandlers();
}

// ============================================
// Main Entry Point
// ============================================
document.addEventListener('DOMContentLoaded', () => {
    initAuthHandlers();
    initNavigation();
    initFilterTabs();
    initProviderSearch();
    initModal();

    // Check if user is authenticated
    if (state.token && state.user) {
        hideAuthModal();
        initApp();
    } else if (state.token) {
        // Token exists but no user - try to fetch
        fetchCurrentUser()
            .then(() => {
                if (state.user) {
                    hideAuthModal();
                    initApp();
                } else {
                    showAuthModal();
                }
            })
            .catch(() => {
                logout();
            });
    } else {
        showAuthModal();
    }
});

// ============================================
// Health Profile
// ============================================

async function loadHealthProfile() {
    try {
        const response = await fetchWithAuth('/health/profile');
        if (!response.ok) return;
        
        const profile = await response.json();
        renderHealthProfile(profile);
    } catch (error) {
        console.error('Failed to load health profile:', error);
    }
}

function renderHealthProfile(profile) {
    const record = profile.medical_record || {};
    
    // Render conditions
    renderTagList('conditions-list', record.conditions || [], 'condition');
    
    // Render medications
    renderTagList('medications-list', record.medications || [], 'medication');
    
    // Render allergies
    renderTagList('allergies-list', record.allergies || [], 'allergy');
    
    // Render symptoms
    renderTagList('symptoms-list', record.symptoms || [], 'symptom');
    
    // Render notes
    renderNotes(record.notes || []);
    
    // Render insurance
    renderInsurance(profile.insurance || {});
}

function renderTagList(containerId, items, tagClass) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    if (items.length === 0) {
        container.innerHTML = `<span class="empty-text">None recorded</span>`;
        return;
    }
    
    container.innerHTML = items.map(item => 
        `<span class="tag ${tagClass}">${item}</span>`
    ).join('');
}

function renderNotes(notes) {
    const container = document.getElementById('notes-list');
    if (!container) return;
    
    if (notes.length === 0) {
        container.innerHTML = `<span class="empty-text">No notes yet</span>`;
        return;
    }
    
    container.innerHTML = notes.slice(-5).reverse().map(note => `
        <div class="note-item">
            <p>${note.text}</p>
            <time>${new Date(note.created_at).toLocaleDateString()}</time>
        </div>
    `).join('');
}

function renderInsurance(insurance) {
    const container = document.getElementById('insurance-info');
    if (!container) return;
    
    if (!insurance.plan_name) {
        container.innerHTML = `<p class="empty-text">No insurance info added</p>`;
        return;
    }
    
    container.innerHTML = `
        <div class="profile-field">
            <span class="field-label">Plan</span>
            <span class="field-value">${insurance.plan_name}</span>
        </div>
        ${insurance.carrier ? `
        <div class="profile-field">
            <span class="field-label">Carrier</span>
            <span class="field-value">${insurance.carrier}</span>
        </div>
        ` : ''}
        ${insurance.deductible ? `
        <div class="profile-field">
            <span class="field-label">Deductible</span>
            <span class="field-value">$${insurance.deductible}</span>
        </div>
        ` : ''}
    `;
}

async function addHealthNote() {
    const input = document.getElementById('new-note');
    const note = input.value.trim();
    
    if (!note) return;
    
    try {
        const response = await fetchWithAuth('/health/medical-record/note', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ note, category: 'general' })
        });
        
        if (response.ok) {
            input.value = '';
            loadHealthProfile(); // Reload to show new note
        }
    } catch (error) {
        console.error('Failed to add note:', error);
    }
}

// Initialize note button handler
document.addEventListener('DOMContentLoaded', () => {
    const addNoteBtn = document.getElementById('add-note-btn');
    if (addNoteBtn) {
        addNoteBtn.addEventListener('click', addHealthNote);
    }
    
    const noteInput = document.getElementById('new-note');
    if (noteInput) {
        noteInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') addHealthNote();
        });
    }
});

// Load health profile when switching to profile view
const originalSwitchView = switchView;
switchView = function(viewName) {
    originalSwitchView(viewName);
    if (viewName === 'profile') {
        loadHealthProfile();
    }
};
