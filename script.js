// ============================================
// CONFIGURATION
// ============================================

const API_BASE = 'http://localhost:8000/api/v1/requirements';

let apiStatus = 'Checking...';

// ============================================
// UTILITY FUNCTIONS
// ============================================

function showOutput(elementId, data, isError = false) {
    const element = document.getElementById(elementId);
    element.classList.remove('hidden');
    if (isError) {
        element.innerHTML = `<span class="text-red-400">❌ ${data}</span>`;
        element.style.color = '#f87171';
    } else {
        const formatted = typeof data === 'object' ? JSON.stringify(data, null, 2) : data;
        element.innerHTML = formatted;
        element.style.color = '#cdd6f4';
    }
}

function getIds(inputId) {
    const value = document.getElementById(inputId).value.trim();
    return value ? value.split(',').map(id => id.trim()) : [];
}

// ============================================
// API CHECK
// ============================================

async function checkAPI() {
    try {
        const response = await fetch('http://localhost:8000/health');
        if (response.ok) {
            apiStatus = 'Online ✅';
            document.getElementById('apiStatusText').textContent = '● Online';
            document.getElementById('apiStatusText').className = 'text-2xl font-bold text-green-600';
        } else {
            apiStatus = 'Offline ❌';
            document.getElementById('apiStatusText').textContent = '● Offline';
            document.getElementById('apiStatusText').className = 'text-2xl font-bold text-red-600';
        }
    } catch (e) {
        apiStatus = 'Offline ❌';
        document.getElementById('apiStatusText').textContent = '● Offline';
        document.getElementById('apiStatusText').className = 'text-2xl font-bold text-red-600';
    }
}

// ============================================
// TAB SWITCHING
// ============================================

function switchTab(tabId) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
    
    // Show selected tab
    document.getElementById(`tab-${tabId}`).classList.remove('hidden');
    
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('tab-active', 'tab-inactive');
        btn.classList.add('tab-inactive');
    });
    const activeBtn = document.querySelector(`[data-tab="${tabId}"]`);
    if (activeBtn) {
        activeBtn.classList.remove('tab-inactive');
        activeBtn.classList.add('tab-active');
    }
}

// Initialize first tab
document.addEventListener('DOMContentLoaded', () => {
    checkAPI();
    // Set default active tab
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.add('tab-inactive');
    });
    const firstBtn = document.querySelector('[data-tab="requirements"]');
    if (firstBtn) {
        firstBtn.classList.remove('tab-inactive');
        firstBtn.classList.add('tab-active');
    }
});

// ============================================
// FEATURE 1: REQUIREMENTS GENERATION
// ============================================

async function generateRequirements() {
    const description = document.getElementById('reqDescription').value.trim();
    if (!description) {
        showOutput('reqOutput', 'Please enter a project description.', true);
        return;
    }

    try {
        showOutput('reqOutput', '⏳ Generating requirements...');
        const response = await fetch(`${API_BASE}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ project_description: description })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('reqOutput', data);
        } else {
            showOutput('reqOutput', data.detail || 'Error generating requirements', true);
        }
    } catch (e) {
        showOutput('reqOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 2: USER STORIES
// ============================================

async function generateStories() {
    const ids = getIds('storyReqIds');
    if (!ids.length) {
        showOutput('storyOutput', 'Please enter requirement IDs.', true);
        return;
    }

    try {
        showOutput('storyOutput', '⏳ Generating stories...');
        const response = await fetch(`${API_BASE}/stories/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(ids)
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('storyOutput', data);
        } else {
            showOutput('storyOutput', data.detail || 'Error generating stories', true);
        }
    } catch (e) {
        showOutput('storyOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 3: UML DIAGRAMS
// ============================================

async function generateUML(type) {
    const ids = getIds('umlReqIds');
    if (!ids.length) {
        showOutput('umlOutput', 'Please enter requirement IDs.', true);
        return;
    }

    const endpoints = {
        'class': '/uml/class-diagram',
        'sequence': '/uml/sequence-diagram',
        'use-case': '/uml/use-case-diagram'
    };

    try {
        showOutput('umlOutput', `⏳ Generating ${type} diagram...`);
        const response = await fetch(`${API_BASE}${endpoints[type]}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ requirement_ids: ids })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('umlOutput', data);
        } else {
            showOutput('umlOutput', data.detail || `Error generating ${type} diagram`, true);
        }
    } catch (e) {
        showOutput('umlOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 4: SPRINT PLANNING
// ============================================

async function createSprint() {
    const name = document.getElementById('sprintName').value.trim();
    const goal = document.getElementById('sprintGoal').value.trim();
    const start = document.getElementById('sprintStart').value;
    const end = document.getElementById('sprintEnd').value;
    const storyIds = getIds('sprintStoryIds');

    if (!name || !start || !end) {
        showOutput('sprintOutput', 'Please fill in name, start date, and end date.', true);
        return;
    }

    try {
        showOutput('sprintOutput', '⏳ Creating sprint...');
        const response = await fetch(`${API_BASE}/sprints`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                goal,
                start_date: start,
                end_date: end,
                story_ids: storyIds
            })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('sprintOutput', data);
        } else {
            showOutput('sprintOutput', data.detail || 'Error creating sprint', true);
        }
    } catch (e) {
        showOutput('sprintOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 5: BACKEND API
// ============================================

async function generateAPI() {
    const ids = getIds('apiReqIds');
    if (!ids.length) {
        showOutput('apiOutput', 'Please enter requirement IDs.', true);
        return;
    }

    try {
        showOutput('apiOutput', '⏳ Generating API...');
        const response = await fetch(`${API_BASE}/generate-api`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ requirement_ids: ids })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('apiOutput', data);
        } else {
            showOutput('apiOutput', data.detail || 'Error generating API', true);
        }
    } catch (e) {
        showOutput('apiOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 6: FRONTEND COMPONENTS
// ============================================

async function generateFrontend() {
    const ids = getIds('frontendReqIds');
    if (!ids.length) {
        showOutput('frontendOutput', 'Please enter requirement IDs.', true);
        return;
    }

    try {
        showOutput('frontendOutput', '⏳ Generating frontend components...');
        const response = await fetch(`${API_BASE}/generate-frontend`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ requirement_ids: ids })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('frontendOutput', data);
        } else {
            showOutput('frontendOutput', data.detail || 'Error generating frontend', true);
        }
    } catch (e) {
        showOutput('frontendOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 7: PR REVIEW
// ============================================

async function reviewPR() {
    const title = document.getElementById('prTitle').value.trim();
    const description = document.getElementById('prDescription').value.trim();
    const changes = document.getElementById('prChanges').value.trim();

    if (!title || !description || !changes) {
        showOutput('prOutput', 'Please fill in all PR fields.', true);
        return;
    }

    try {
        showOutput('prOutput', '⏳ Reviewing PR...');
        const response = await fetch(`${API_BASE}/pr-review`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description, changes })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('prOutput', data);
        } else {
            showOutput('prOutput', data.detail || 'Error reviewing PR', true);
        }
    } catch (e) {
        showOutput('prOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 8: DOCUMENTATION
// ============================================

async function generateReadme() {
    const name = document.getElementById('docName').value.trim();
    const description = document.getElementById('docDesc').value.trim();
    const features = document.getElementById('docFeatures').value.split(',').map(s => s.trim()).filter(Boolean);
    const techStack = document.getElementById('docTech').value.split(',').map(s => s.trim()).filter(Boolean);

    if (!name) {
        showOutput('docsOutput', 'Please enter a project name.', true);
        return;
    }

    try {
        showOutput('docsOutput', '⏳ Generating README...');
        const response = await fetch(`${API_BASE}/docs/readme`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, description, features, tech_stack: techStack })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('docsOutput', data.readme || data);
        } else {
            showOutput('docsOutput', data.detail || 'Error generating README', true);
        }
    } catch (e) {
        showOutput('docsOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 9: TEST GENERATION
// ============================================

async function generateTests() {
    const ids = getIds('testReqIds');
    if (!ids.length) {
        showOutput('testsOutput', 'Please enter requirement IDs.', true);
        return;
    }

    try {
        showOutput('testsOutput', '⏳ Generating tests...');
        const response = await fetch(`${API_BASE}/tests/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ requirement_ids: ids })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('testsOutput', data);
        } else {
            showOutput('testsOutput', data.detail || 'Error generating tests', true);
        }
    } catch (e) {
        showOutput('testsOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 10: TRACKING
// ============================================

async function getOverview() {
    try {
        showOutput('trackingOutput', '⏳ Fetching overview...');
        const response = await fetch(`${API_BASE}/tracking/overview`);
        const data = await response.json();
        if (response.ok) {
            showOutput('trackingOutput', data);
        } else {
            showOutput('trackingOutput', data.detail || 'Error fetching overview', true);
        }
    } catch (e) {
        showOutput('trackingOutput', `Error: ${e.message}`, true);
    }
}

async function getVelocity() {
    try {
        showOutput('trackingOutput', '⏳ Fetching velocity...');
        const response = await fetch(`${API_BASE}/tracking/velocity`);
        const data = await response.json();
        if (response.ok) {
            showOutput('trackingOutput', data);
        } else {
            showOutput('trackingOutput', data.detail || 'Error fetching velocity', true);
        }
    } catch (e) {
        showOutput('trackingOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 11: RAG CHATBOT
// ============================================

async function askChat() {
    const question = document.getElementById('chatQuestion').value.trim();
    if (!question) {
        showOutput('chatOutput', 'Please enter a question.', true);
        return;
    }

    try {
        showOutput('chatOutput', '⏳ Thinking...');
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('chatOutput', data.answer || data);
        } else {
            showOutput('chatOutput', data.detail || 'Error asking question', true);
        }
    } catch (e) {
        showOutput('chatOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// FEATURE 12: INTEGRATIONS
// ============================================

async function sendSlack() {
    const message = document.getElementById('slackMessage').value.trim();
    const channel = document.getElementById('slackChannel').value.trim();

    if (!message) {
        showOutput('slackOutput', 'Please enter a message.', true);
        return;
    }

    try {
        showOutput('slackOutput', '⏳ Sending to Slack...');
        const response = await fetch(`${API_BASE}/integrations/slack`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, channel })
        });
        const data = await response.json();
        showOutput('slackOutput', data);
    } catch (e) {
        showOutput('slackOutput', `Error: ${e.message}`, true);
    }
}

async function postPRComment() {
    const repo = document.getElementById('ghRepo').value.trim();
    const prNumber = parseInt(document.getElementById('ghPrNumber').value);
    const comment = document.getElementById('ghComment').value.trim();

    if (!repo || !prNumber || !comment) {
        showOutput('ghOutput', 'Please fill in all fields.', true);
        return;
    }

    try {
        showOutput('ghOutput', '⏳ Posting comment...');
        const response = await fetch(`${API_BASE}/integrations/github/pr-comment`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repo, pr_number: prNumber, comment })
        });
        const data = await response.json();
        showOutput('ghOutput', data);
    } catch (e) {
        showOutput('ghOutput', `Error: ${e.message}`, true);
    }
}

// ============================================
// KEYBOARD SHORTCUTS
// ============================================

document.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'Enter') {
        const activeTab = document.querySelector('.tab-content:not(.hidden)');
        if (activeTab) {
            const button = activeTab.querySelector('button[onclick]');
            if (button) {
                const funcName = button.getAttribute('onclick').replace('()', '');
                window[funcName]();
            }
        }
    }
});

console.log('🚀 AI SDLC Assistant loaded!');
console.log('📋 Press Ctrl+Enter to execute the current tab\'s action.');