// ============================================
// CONFIGURATION
// ============================================

const API_BASE = '/api/v1/requirements';
const PROJECTS_BASE = '/api/v1/projects';

let apiStatus = 'Checking...';
let currentProjectId = localStorage.getItem('current_project_id') || '';
let projectsCache = [];
let projectModalMode = 'create';

// ============================================
// PROJECTS
// ============================================

function getCurrentProject() {
    return projectsCache.find(p => p.id === currentProjectId) || null;
}

async function loadProjects() {
    try {
        const response = await fetch(`${PROJECTS_BASE}/`);
        projectsCache = response.ok ? await response.json() : [];
    } catch (e) {
        projectsCache = [];
    }

    const select = document.getElementById('projectSelect');
    select.innerHTML = '<option value="">All Projects (unscoped)</option>';
    projectsCache.forEach(p => {
        const opt = document.createElement('option');
        opt.value = p.id;
        opt.textContent = `${p.name} (${p.requirement_count})`;
        select.appendChild(opt);
    });
    document.getElementById('statProjectCount').textContent = projectsCache.length;

    if (currentProjectId && !projectsCache.some(p => p.id === currentProjectId)) {
        currentProjectId = '';
        localStorage.removeItem('current_project_id');
    }
    select.value = currentProjectId;
    onProjectChange(false);
}

function onProjectChange(reload = true) {
    currentProjectId = document.getElementById('projectSelect').value;
    if (currentProjectId) {
        localStorage.setItem('current_project_id', currentProjectId);
    } else {
        localStorage.removeItem('current_project_id');
    }

    const project = getCurrentProject();
    document.getElementById('editProjectBtn').disabled = !project;
    document.getElementById('deleteProjectBtn').disabled = !project;
    document.getElementById('projectDescText').textContent = project ? (project.description || '') : 'Select or create a project to keep its requirements separate from other projects.';
    document.getElementById('reqListProjectLabel').textContent = project ? `— ${project.name}` : '— all projects';

    if (reload) {
        loadProjectRequirements();
    }
}

function openProjectModal(mode) {
    projectModalMode = mode;
    const project = mode === 'edit' ? getCurrentProject() : null;
    if (mode === 'edit' && !project) return;

    document.getElementById('projectModalTitle').textContent = mode === 'edit' ? 'Edit Project' : 'New Project';
    document.getElementById('projectNameInput').value = project ? project.name : '';
    document.getElementById('projectDescInput').value = project ? (project.description || '') : '';
    document.getElementById('projectModalError').classList.add('hidden');
    document.getElementById('projectModal').classList.remove('hidden');
}

function closeProjectModal() {
    document.getElementById('projectModal').classList.add('hidden');
}

async function saveProject() {
    const name = document.getElementById('projectNameInput').value.trim();
    const description = document.getElementById('projectDescInput').value.trim();
    const errorEl = document.getElementById('projectModalError');
    errorEl.classList.add('hidden');

    if (!name) {
        errorEl.textContent = 'Project name is required.';
        errorEl.classList.remove('hidden');
        return;
    }

    const isEdit = projectModalMode === 'edit';
    const url = isEdit ? `${PROJECTS_BASE}/${currentProjectId}` : `${PROJECTS_BASE}/`;
    const method = isEdit ? 'PATCH' : 'POST';

    try {
        const response = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, description }),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Failed to save project');
        }
        closeProjectModal();
        currentProjectId = data.id;
        await loadProjects();
    } catch (e) {
        errorEl.textContent = e.message;
        errorEl.classList.remove('hidden');
    }
}

async function deleteCurrentProject() {
    const project = getCurrentProject();
    if (!project) return;
    if (!confirm(`Delete project "${project.name}"? Its requirements will be kept but unassigned.`)) return;

    try {
        const response = await fetch(`${PROJECTS_BASE}/${project.id}`, { method: 'DELETE' });
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || 'Failed to delete project');
        }
        currentProjectId = '';
        await loadProjects();
    } catch (e) {
        alert(e.message);
    }
}

let reqListCache = [];

async function loadProjectRequirements() {
    const listEl = document.getElementById('reqList');
    listEl.innerHTML = '<div class="p-3 text-gray-400">Loading...</div>';
    try {
        const url = currentProjectId ? `${API_BASE}/?project_id=${currentProjectId}` : `${API_BASE}/`;
        const response = await fetch(url);
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Failed to load requirements');

        reqListCache = data;

        if (!data.length) {
            listEl.innerHTML = '<div class="p-3 text-gray-400">No requirements saved yet.</div>';
            return;
        }

        listEl.innerHTML = data.map(req => `
            <div class="p-3 flex items-start justify-between gap-3">
                <div class="min-w-0">
                    <p class="font-medium text-gray-800 truncate">${req.title}</p>
                    <p class="text-gray-500 text-xs">${req.category} · ${req.priority} · ${req.status}</p>
                </div>
                <div class="flex items-center gap-2 shrink-0">
                    <code class="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded cursor-pointer" title="Click to copy ID" onclick="navigator.clipboard.writeText('${req.id}')">${req.id.slice(0, 8)}</code>
                    <button onclick="openReqModal('edit', '${req.id}')" title="Edit" class="text-blue-600 hover:text-blue-800"><i class="fas fa-pen"></i></button>
                    <button onclick="deleteRequirementItem('${req.id}')" title="Delete" class="text-red-600 hover:text-red-800"><i class="fas fa-trash"></i></button>
                </div>
            </div>
        `).join('');
    } catch (e) {
        listEl.innerHTML = `<div class="p-3 text-red-500">${e.message}</div>`;
    }
}

// ============================================
// REQUIREMENT ADD / EDIT
// ============================================

let reqModalMode = 'create';
let reqModalEditId = null;

function openReqModal(mode, reqId = null) {
    reqModalMode = mode;
    reqModalEditId = reqId;
    const req = mode === 'edit' ? reqListCache.find(r => r.id === reqId) : null;
    if (mode === 'edit' && !req) return;

    document.getElementById('reqModalTitle').textContent = mode === 'edit' ? 'Edit Requirement' : 'Add Requirement';
    document.getElementById('reqModalTitleInput').value = req ? req.title : '';
    document.getElementById('reqModalDescInput').value = req ? req.description : '';
    document.getElementById('reqModalCategoryInput').value = req ? req.category : 'functional';
    document.getElementById('reqModalPriorityInput').value = req ? req.priority : 'medium';
    document.getElementById('reqModalStatusInput').value = req ? req.status : 'draft';
    document.getElementById('reqModalEffortInput').value = req ? req.estimated_effort : 'M';
    document.getElementById('reqModalCriteriaInput').value = req ? (req.acceptance_criteria || []).join('\n') : '';
    document.getElementById('reqModalError').classList.add('hidden');
    document.getElementById('reqModal').classList.remove('hidden');
}

function closeReqModal() {
    document.getElementById('reqModal').classList.add('hidden');
}

async function saveRequirementModal() {
    const title = document.getElementById('reqModalTitleInput').value.trim();
    const description = document.getElementById('reqModalDescInput').value.trim();
    const category = document.getElementById('reqModalCategoryInput').value;
    const priority = document.getElementById('reqModalPriorityInput').value;
    const reqStatus = document.getElementById('reqModalStatusInput').value;
    const estimated_effort = document.getElementById('reqModalEffortInput').value;
    const acceptance_criteria = document.getElementById('reqModalCriteriaInput').value
        .split('\n').map(s => s.trim()).filter(Boolean);

    const errorEl = document.getElementById('reqModalError');
    errorEl.classList.add('hidden');

    if (!title || !description) {
        errorEl.textContent = 'Title and description are required.';
        errorEl.classList.remove('hidden');
        return;
    }
    if (reqModalMode === 'create' && !currentProjectId) {
        errorEl.textContent = 'Please select or create a project first.';
        errorEl.classList.remove('hidden');
        return;
    }

    const isEdit = reqModalMode === 'edit';
    const url = isEdit ? `${API_BASE}/${reqModalEditId}` : `${API_BASE}/`;
    const method = isEdit ? 'PATCH' : 'POST';
    const body = isEdit
        ? { title, description, category, priority, status: reqStatus, estimated_effort, acceptance_criteria }
        : { title, description, category, priority, status: reqStatus, estimated_effort, acceptance_criteria, project_id: currentProjectId || null };

    try {
        const response = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Failed to save requirement');
        }
        closeReqModal();
        await loadProjects();
        loadProjectRequirements();
    } catch (e) {
        errorEl.textContent = e.message;
        errorEl.classList.remove('hidden');
    }
}

async function deleteRequirementItem(reqId) {
    const req = reqListCache.find(r => r.id === reqId);
    if (!confirm(`Delete requirement "${req ? req.title : reqId}"? This also deletes its user stories.`)) return;

    try {
        const response = await fetch(`${API_BASE}/${reqId}`, { method: 'DELETE' });
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || 'Failed to delete requirement');
        }
        await loadProjects();
        loadProjectRequirements();
    } catch (e) {
        alert(e.message);
    }
}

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
    const headerEl = document.getElementById('apiStatusHeader');
    try {
        const response = await fetch('/health');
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
    if (headerEl) headerEl.textContent = apiStatus;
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

    if (tabId === 'sprint') {
        loadSprints();
    }
}

// Initialize first tab
document.addEventListener('DOMContentLoaded', () => {
    checkAPI();
    loadProjects();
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
    if (!currentProjectId) {
        showOutput('reqOutput', 'Please select or create a project first, so these requirements don\'t get mixed with others.', true);
        return;
    }

    try {
        showOutput('reqOutput', '⏳ Generating requirements...');
        const response = await fetch(`${API_BASE}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ project_description: description, project_id: currentProjectId })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('reqOutput', data);
            await loadProjects();
            loadProjectRequirements();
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
            body: JSON.stringify({ requirement_ids: ids })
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

    document.getElementById('umlDiagramWrap').classList.add('hidden');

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
            renderUMLDiagram(data.plantuml_code);
        } else {
            showOutput('umlOutput', data.detail || `Error generating ${type} diagram`, true);
        }
    } catch (e) {
        showOutput('umlOutput', `Error: ${e.message}`, true);
    }
}

function renderUMLDiagram(plantumlCode) {
    const encoded = encodeURIComponent(plantumlCode);
    const svgUrl = `${API_BASE}/uml/render?code=${encoded}&format=svg`;
    const pngUrl = `${API_BASE}/uml/render?code=${encoded}&format=png`;

    document.getElementById('umlDiagramImg').src = svgUrl;
    document.getElementById('umlDownloadSvg').href = `${svgUrl}&download=true`;
    document.getElementById('umlDownloadPng').href = `${pngUrl}&download=true`;
    document.getElementById('umlDiagramWrap').classList.remove('hidden');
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
            loadSprints();
        } else {
            showOutput('sprintOutput', data.detail || 'Error creating sprint', true);
        }
    } catch (e) {
        showOutput('sprintOutput', `Error: ${e.message}`, true);
    }
}

const SPRINT_STATUSES = ['planned', 'active', 'completed', 'cancelled'];

async function loadSprints() {
    const listEl = document.getElementById('sprintList');
    listEl.innerHTML = '<div class="p-3 text-gray-400">Loading...</div>';
    try {
        const response = await fetch(`${API_BASE}/sprints`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Failed to load sprints');

        if (!data.length) {
            listEl.innerHTML = '<div class="p-3 text-gray-400">No sprints created yet.</div>';
            return;
        }

        listEl.innerHTML = data.map(sprint => `
            <div class="p-3 flex items-center justify-between gap-3">
                <div class="min-w-0">
                    <p class="font-medium text-gray-800 truncate">${sprint.name}</p>
                    <p class="text-gray-500 text-xs">${sprint.start_date.slice(0, 10)} → ${sprint.end_date.slice(0, 10)} · ${sprint.items_count} item(s)${sprint.goal ? ' · ' + sprint.goal : ''}</p>
                </div>
                <select onchange="updateSprintStatus('${sprint.id}', this.value)" class="border rounded-lg p-1.5 text-xs shrink-0">
                    ${SPRINT_STATUSES.map(s => `<option value="${s}" ${s === sprint.status ? 'selected' : ''}>${s}</option>`).join('')}
                </select>
            </div>
        `).join('');
    } catch (e) {
        listEl.innerHTML = `<div class="p-3 text-red-500">${e.message}</div>`;
    }
}

async function updateSprintStatus(sprintId, newStatus) {
    try {
        const response = await fetch(`${API_BASE}/sprints/${sprintId}/status`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: newStatus }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Failed to update sprint status');
        loadSprints();
    } catch (e) {
        alert(e.message);
        loadSprints();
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