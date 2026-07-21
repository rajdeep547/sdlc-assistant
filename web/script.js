// ============================================
// CONFIGURATION
// ============================================

const API_BASE = 'http://localhost:8000/api/v1/requirements';
const PROJECT_API = 'http://localhost:8000/api/v1/projects';

let apiStatus = 'Checking...';
let currentUMLCode = '';
let currentUMLType = '';
let currentProjectId = '';

// ============================================
// UTILITY FUNCTIONS
// ============================================

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatAcceptanceCriteria(criteria) {
    if (!criteria) return null;
    
    // If it's already an array
    if (Array.isArray(criteria)) {
        return criteria.length > 0 ? criteria : null;
    }
    
    // If it's a string, try to parse it
    if (typeof criteria === 'string') {
        // Try JSON parse
        try {
            const parsed = JSON.parse(criteria);
            if (Array.isArray(parsed) && parsed.length > 0) {
                return parsed;
            }
        } catch (e) {}
        
        // Try to clean string like "['item1', 'item2']"
        if (criteria.startsWith('[') || criteria.startsWith('{')) {
            try {
                const cleaned = criteria.replace(/'/g, '"');
                const parsed = JSON.parse(cleaned);
                if (Array.isArray(parsed) && parsed.length > 0) {
                    return parsed;
                }
            } catch (e2) {}
        }
        
        // If it's a comma-separated string
        if (criteria.includes(',')) {
            const items = criteria.split(',').map(s => s.trim()).filter(Boolean);
            if (items.length > 0) {
                return items;
            }
        }
        
        // Single string
        if (criteria.trim()) {
            return [criteria.trim()];
        }
    }
    
    return null;
}

function showOutput(elementId, data, isError = false) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    element.classList.remove('hidden');
    element.innerHTML = '';
    element.style.color = '#cdd6f4';
    
    if (isError) {
        element.innerHTML = `<span style="color: #f87171;">❌ ${data}</span>`;
        return;
    }
    
    let displayText = '';
    
    if (typeof data === 'object' && data !== null) {
        try {
            displayText = JSON.stringify(data, null, 2);
        } catch (e) {
            displayText = String(data);
        }
    } else if (typeof data === 'string') {
        try {
            const parsed = JSON.parse(data);
            displayText = JSON.stringify(parsed, null, 2);
        } catch (e) {
            displayText = data;
        }
    } else {
        displayText = String(data);
    }
    
    const pre = document.createElement('pre');
    pre.textContent = displayText;
    pre.style.whiteSpace = 'pre-wrap';
    pre.style.wordWrap = 'break-word';
    pre.style.margin = '0';
    pre.style.fontFamily = 'inherit';
    pre.style.fontSize = '13px';
    pre.style.lineHeight = '1.6';
    element.appendChild(pre);
}

function getIds(inputId) {
    const element = document.getElementById(inputId);
    if (!element) return [];
    const value = element.value.trim();
    return value ? value.split(',').map(id => id.trim()).filter(id => id) : [];
}

function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    element.classList.remove('hidden');
    element.innerHTML = '<span style="color: #9ca3af;">⏳ Loading...</span>';
}

function showNotification(message, type = 'info') {
    const colors = {
        success: '#22c55e',
        error: '#ef4444',
        info: '#3b82f6'
    };
    
    document.querySelectorAll('.notification').forEach(el => el.remove());
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 24px;
        right: 24px;
        padding: 14px 24px;
        border-radius: 14px;
        color: white;
        font-weight: 600;
        font-size: 14px;
        z-index: 1000;
        max-width: 420px;
        background: ${colors[type] || colors.info};
        box-shadow: 0 20px 60px rgba(0,0,0,0.15);
        animation: slideInRight 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275);
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'fadeOutRight 0.4s ease forwards';
        setTimeout(() => notification.remove(), 300);
    }, 4000);
}

// Add animation styles if not already present
if (!document.getElementById('notification-styles')) {
    const style = document.createElement('style');
    style.id = 'notification-styles';
    style.textContent = `
        @keyframes slideInRight {
            from { transform: translateX(100px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes fadeOutRight {
            to { transform: translateX(100px); opacity: 0; }
        }
    `;
    document.head.appendChild(style);
}

// ============================================
// API CHECK
// ============================================

async function checkAPI() {
    const statusText = document.getElementById('apiStatusText');
    const statusText2 = document.getElementById('apiStatusText2');
    const statusDot = document.getElementById('statusDot');
    
    try {
        const response = await fetch('http://localhost:8000/health');
        if (response.ok) {
            apiStatus = 'Online';
            if (statusText) statusText.textContent = 'Online';
            if (statusText2) { statusText2.textContent = '● Online'; statusText2.className = 'text-2xl font-bold text-green-600'; }
            if (statusDot) { statusDot.className = 'status-dot online'; }
        } else {
            apiStatus = 'Offline';
            if (statusText) statusText.textContent = 'Offline';
            if (statusText2) { statusText2.textContent = '● Offline'; statusText2.className = 'text-2xl font-bold text-red-600'; }
            if (statusDot) { statusDot.className = 'status-dot offline'; }
        }
    } catch (e) {
        apiStatus = 'Offline';
        if (statusText) statusText.textContent = 'Offline';
        if (statusText2) { statusText2.textContent = '● Offline'; statusText2.className = 'text-2xl font-bold text-red-600'; }
        if (statusDot) { statusDot.className = 'status-dot offline'; }
    }
}

// ============================================
// TAB SWITCHING
// ============================================

function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
    const targetTab = document.getElementById(`tab-${tabId}`);
    if (targetTab) targetTab.classList.remove('hidden');
    
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('tab-active', 'tab-inactive');
        btn.classList.add('tab-inactive');
    });
    const activeBtn = document.querySelector(`[data-tab="${tabId}"]`);
    if (activeBtn) {
        activeBtn.classList.remove('tab-inactive');
        activeBtn.classList.add('tab-active');
    }
    
    if (tabId === 'requirements') {
        loadProjects();
        loadRequirements();
    }
}

// ============================================
// PROJECT MANAGEMENT
// ============================================

async function loadProjects() {
    try {
        const response = await fetch(`${PROJECT_API}/`);
        const projects = await response.json();
        
        const statProjects = document.getElementById('statProjects');
        if (statProjects) statProjects.textContent = projects.length;
        
        const selector = document.getElementById('projectSelector');
        if (!selector) return;
        
        selector.innerHTML = '<option value="">-- Select a project --</option>';
        projects.forEach(p => {
            const option = document.createElement('option');
            option.value = p.id;
            const stats = p.stats || { total: 0, completion_rate: 0 };
            option.textContent = `${p.name} (${stats.total || 0} reqs)`;
            if (p.id === currentProjectId) {
                option.selected = true;
            }
            selector.appendChild(option);
        });
        
        const display = document.getElementById('currentProjectDisplay');
        if (currentProjectId) {
            const current = projects.find(p => p.id === currentProjectId);
            if (current) {
                display.classList.remove('hidden');
                const nameEl = document.getElementById('currentProjectName');
                const statsEl = document.getElementById('currentProjectStats');
                if (nameEl) nameEl.textContent = current.name;
                if (statsEl) {
                    const stats = current.stats || { total: 0, completion_rate: 0 };
                    statsEl.textContent = `${stats.total || 0} requirements, ${Math.round(stats.completion_rate || 0)}% complete`;
                }
            }
        } else {
            display.classList.add('hidden');
        }
        
        return projects;
    } catch (e) {
        console.error('Error loading projects:', e);
        return [];
    }
}

async function createProject() {
    const nameInput = document.getElementById('newProjectName');
    const descInput = document.getElementById('newProjectDesc');
    
    const name = nameInput ? nameInput.value.trim() : '';
    const description = descInput ? descInput.value.trim() : '';
    
    if (!name) {
        showNotification('Please enter a project name.', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${PROJECT_API}/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, description })
        });
        
        if (response.ok) {
            showNotification('✅ Project created!', 'success');
            if (nameInput) nameInput.value = '';
            if (descInput) descInput.value = '';
            await loadProjects();
            const projects = await loadProjects();
            if (projects.length > 0) {
                currentProjectId = projects[projects.length - 1].id;
                const selector = document.getElementById('projectSelector');
                if (selector) selector.value = currentProjectId;
                await switchProject();
            }
        } else {
            const data = await response.json();
            showNotification('❌ Failed: ' + (data.detail || 'Unknown error'), 'error');
        }
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

async function switchProject() {
    const selector = document.getElementById('projectSelector');
    if (!selector) return;
    
    currentProjectId = selector.value;
    
    if (currentProjectId) {
        localStorage.setItem('currentProjectId', currentProjectId);
        await loadProjects();
        loadRequirements();
    } else {
        const display = document.getElementById('currentProjectDisplay');
        if (display) display.classList.add('hidden');
        const list = document.getElementById('requirementsList');
        if (list) list.innerHTML = '<p class="text-gray-500 text-sm">Select a project to view requirements...</p>';
    }
}

async function editProject() {
    const selector = document.getElementById('projectSelector');
    if (!selector) return;
    
    const projectId = selector.value;
    
    if (!projectId) {
        showNotification('Please select a project first.', 'error');
        return;
    }
    
    const newName = prompt('Enter new project name:');
    if (newName === null) return;
    if (!newName.trim()) {
        showNotification('Project name cannot be empty.', 'error');
        return;
    }
    const newDesc = prompt('Enter new description (optional):') || '';
    
    try {
        const response = await fetch(`${PROJECT_API}/${projectId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: newName.trim(), description: newDesc })
        });
        
        if (response.ok) {
            showNotification('✅ Project updated!', 'success');
            await loadProjects();
        } else {
            const data = await response.json();
            showNotification('❌ Failed: ' + (data.detail || 'Unknown error'), 'error');
        }
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

async function deleteProject() {
    const selector = document.getElementById('projectSelector');
    if (!selector) return;
    
    const projectId = selector.value;
    
    if (!projectId) {
        showNotification('Please select a project first.', 'error');
        return;
    }
    
    if (!confirm('⚠️ Are you sure you want to delete this project and ALL its requirements? This cannot be undone!')) return;
    
    try {
        const response = await fetch(`${PROJECT_API}/${projectId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            showNotification('✅ Project deleted!', 'success');
            currentProjectId = '';
            localStorage.removeItem('currentProjectId');
            await loadProjects();
            loadRequirements();
        } else {
            const data = await response.json();
            showNotification('❌ Failed: ' + (data.detail || 'Unknown error'), 'error');
        }
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

// ============================================
// REQUIREMENTS MANAGEMENT
// ============================================

async function loadRequirements() {
    const container = document.getElementById('requirementsList');
    if (!container) return;
    
    if (!currentProjectId) {
        container.innerHTML = '<p class="text-gray-500 text-sm">Select a project to view requirements...</p>';
        return;
    }
    
    try {
        const response = await fetch(`${PROJECT_API}/${currentProjectId}/requirements`);
        const data = await response.json();
        
        if (response.ok && data.length > 0) {
            const statReqs = document.getElementById('statRequirements');
            const statImpl = document.getElementById('statImplemented');
            if (statReqs) statReqs.textContent = data.length;
            const implemented = data.filter(r => r.status === 'implemented').length;
            if (statImpl) statImpl.textContent = implemented;
            
            container.innerHTML = data.map(req => {
                // Format acceptance criteria properly
                let criteriaHtml = '';
                const formattedCriteria = formatAcceptanceCriteria(req.acceptance_criteria);
                
                if (formattedCriteria && Array.isArray(formattedCriteria) && formattedCriteria.length > 0) {
                    criteriaHtml = `
                        <div class="mt-1">
                            <span class="text-xs text-gray-500">Acceptance Criteria:</span>
                            <ul class="list-disc list-inside text-xs text-gray-600">
                                ${formattedCriteria.map(c => `<li>${escapeHtml(String(c))}</li>`).join('')}
                            </ul>
                        </div>
                    `;
                }
                
                return `
                    <div class="req-card border rounded-lg p-3 bg-white hover:shadow-md transition" data-id="${req.id}">
                        <div class="flex justify-between items-start">
                            <div class="flex-1">
                                <div class="flex items-center gap-2 flex-wrap">
                                    <span class="font-semibold text-gray-800">${escapeHtml(req.title)}</span>
                                    <span class="category-badge category-${req.category}">${req.category}</span>
                                    <span class="category-badge priority-${req.priority}">${req.priority}</span>
                                    <span class="category-badge bg-gray-200 text-gray-700">${req.estimated_effort || 'M'}</span>
                                    <span class="category-badge status-${req.status}">${req.status}</span>
                                </div>
                                <p class="text-sm text-gray-600 mt-1">${escapeHtml(req.description)}</p>
                                ${criteriaHtml}
                            </div>
                            <div class="flex gap-1 ml-2 flex-shrink-0">
                                <button onclick="editRequirement('${req.id}')" class="text-blue-600 hover:text-blue-800 p-1 text-sm" title="Edit">
                                    <i class="fas fa-edit"></i>
                                </button>
                                <button onclick="deleteRequirement('${req.id}')" class="text-red-600 hover:text-red-800 p-1 text-sm" title="Delete">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                        <div id="edit-form-${req.id}" class="edit-form hidden">
                            <div class="grid grid-cols-1 md:grid-cols-2 gap-2">
                                <input id="edit-title-${req.id}" type="text" value="${escapeHtml(req.title)}" class="border rounded-lg p-2 text-sm" />
                                <input id="edit-category-${req.id}" type="text" value="${req.category}" class="border rounded-lg p-2 text-sm" />
                                <input id="edit-priority-${req.id}" type="text" value="${req.priority}" class="border rounded-lg p-2 text-sm" />
                                <input id="edit-effort-${req.id}" type="text" value="${req.estimated_effort || 'M'}" class="border rounded-lg p-2 text-sm" />
                            </div>
                            <textarea id="edit-desc-${req.id}" rows="2" class="w-full border rounded-lg p-2 mt-2 text-sm">${escapeHtml(req.description)}</textarea>
                            <input id="edit-criteria-${req.id}" type="text" value="${Array.isArray(req.acceptance_criteria) ? req.acceptance_criteria.join(', ') : typeof req.acceptance_criteria === 'string' ? req.acceptance_criteria : ''}" class="w-full border rounded-lg p-2 mt-2 text-sm" placeholder="Acceptance criteria (comma separated)" />
                            <input id="edit-status-${req.id}" type="text" value="${req.status}" class="w-full border rounded-lg p-2 mt-2 text-sm" placeholder="Status (draft, review, approved, implemented, rejected)" />
                            <div class="mt-2 flex gap-2">
                                <button onclick="updateRequirement('${req.id}')" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-1 rounded-lg text-sm transition">
                                    <i class="fas fa-save mr-1"></i>Save
                                </button>
                                <button onclick="closeEditForm('${req.id}')" class="bg-gray-400 hover:bg-gray-500 text-white px-4 py-1 rounded-lg text-sm transition">
                                    Cancel
                                </button>
                            </div>
                        </div>
                    </div>
                `;
            }).join('');
        } else {
            container.innerHTML = '<p class="text-gray-500 text-sm">No requirements found for this project. Generate or add some!</p>';
        }
    } catch (e) {
        console.error('Error loading requirements:', e);
        container.innerHTML = '<p class="text-red-500 text-sm">Failed to load requirements.</p>';
    }
}

function closeEditForm(id) {
    const form = document.getElementById(`edit-form-${id}`);
    if (form) {
        form.classList.add('hidden');
    }
}

async function createRequirement() {
    const title = document.getElementById('newReqTitle');
    const description = document.getElementById('newReqDescription');
    const category = document.getElementById('newReqCategory');
    const priority = document.getElementById('newReqPriority');
    const effort = document.getElementById('newReqEffort');
    const criteria = document.getElementById('newReqCriteria');
    
    if (!title || !description) {
        showNotification('Please enter at least title and description.', 'error');
        return;
    }
    
    const titleVal = title.value.trim();
    const descVal = description.value.trim();
    
    if (!titleVal || !descVal) {
        showNotification('Please enter at least title and description.', 'error');
        return;
    }

    if (!currentProjectId) {
        showNotification('Please select a project first.', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                project_description: `Requirement: ${titleVal}. Description: ${descVal}. Category: ${category ? category.value.trim() || 'functional' : 'functional'}. Priority: ${priority ? priority.value.trim() || 'medium' : 'medium'}. Acceptance criteria: ${criteria ? criteria.value.split(',').map(s => s.trim()).filter(Boolean).join(', ') : ''}. Effort: ${effort ? effort.value.trim() || 'M' : 'M'}.`,
                project_id: currentProjectId
            })
        });
        
        const data = await response.json();
        if (response.ok) {
            showNotification('✅ Requirement added successfully!', 'success');
            if (title) title.value = '';
            if (description) description.value = '';
            if (category) category.value = '';
            if (priority) priority.value = '';
            if (effort) effort.value = '';
            if (criteria) criteria.value = '';
            loadRequirements();
            loadProjects();
        } else {
            showNotification('❌ Failed: ' + (data.detail || 'Unknown error'), 'error');
        }
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

function editRequirement(id) {
    const form = document.getElementById(`edit-form-${id}`);
    if (form) {
        form.classList.toggle('hidden');
    }
}

async function updateRequirement(id) {
    const title = document.getElementById(`edit-title-${id}`);
    const description = document.getElementById(`edit-desc-${id}`);
    const category = document.getElementById(`edit-category-${id}`);
    const priority = document.getElementById(`edit-priority-${id}`);
    const effort = document.getElementById(`edit-effort-${id}`);
    const criteria = document.getElementById(`edit-criteria-${id}`);
    const status = document.getElementById(`edit-status-${id}`);
    
    if (!title || !description) {
        showNotification('Title and description are required.', 'error');
        return;
    }
    
    const titleVal = title.value.trim();
    const descVal = description.value.trim();
    
    if (!titleVal || !descVal) {
        showNotification('Title and description are required.', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/${id}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                title: titleVal,
                description: descVal,
                category: category ? category.value.trim() || 'functional' : 'functional',
                priority: priority ? priority.value.trim() || 'medium' : 'medium',
                estimated_effort: effort ? effort.value.trim() || 'M' : 'M',
                acceptance_criteria: criteria ? criteria.value.split(',').map(s => s.trim()).filter(Boolean) : [],
                status: status ? status.value.trim() || 'draft' : 'draft'
            })
        });
        
        if (response.ok) {
            showNotification('✅ Requirement updated!', 'success');
            const form = document.getElementById(`edit-form-${id}`);
            if (form) form.classList.add('hidden');
            loadRequirements();
            loadProjects();
        } else {
            const data = await response.json();
            showNotification('❌ Failed: ' + (data.detail || 'Unknown error'), 'error');
        }
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

async function deleteRequirement(id) {
    if (!confirm('Delete this requirement?')) return;
    
    try {
        const response = await fetch(`${API_BASE}/${id}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            showNotification('✅ Requirement deleted!', 'success');
            loadRequirements();
            loadProjects();
        } else {
            const data = await response.json();
            showNotification('❌ Failed to delete.', 'error');
        }
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

async function clearAllRequirements() {
    if (!currentProjectId) {
        showNotification('Please select a project first.', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${PROJECT_API}/${currentProjectId}/requirements`);
        const data = await response.json();
        
        if (!response.ok || data.length === 0) {
            showNotification('No requirements to clear.', 'info');
            return;
        }
        
        if (!confirm(`⚠️ Delete ALL ${data.length} requirements from this project? This cannot be undone!`)) return;
        
        showNotification('⏳ Deleting...', 'info');
        
        let deleted = 0;
        for (const req of data) {
            const deleteResponse = await fetch(`${API_BASE}/${req.id}`, { method: 'DELETE' });
            if (deleteResponse.ok) deleted++;
        }
        
        showNotification(`✅ Deleted ${deleted} requirements!`, 'success');
        loadRequirements();
        loadProjects();
        
    } catch (e) {
        showNotification('❌ Error: ' + e.message, 'error');
    }
}

// ============================================
// FEATURE 1: GENERATE REQUIREMENTS
// ============================================

async function generateRequirements() {
    const description = document.getElementById('reqDescription');
    if (!description) return;
    
    const descVal = description.value.trim();
    if (!descVal) {
        showOutput('reqOutput', 'Please enter a project description.', true);
        return;
    }

    if (!currentProjectId) {
        showOutput('reqOutput', 'Please select a project first.', true);
        return;
    }

    try {
        showLoading('reqOutput');
        const response = await fetch(`${API_BASE}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                project_description: descVal,
                project_id: currentProjectId
            })
        });
        const data = await response.json();
        if (response.ok) {
            showOutput('reqOutput', data);
            loadRequirements();
            loadProjects();
            showNotification(`✅ ${data.length} requirements generated!`, 'success');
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
        showLoading('storyOutput');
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
// FEATURE 3: UML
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
        showLoading('umlOutput');
        
        const response = await fetch(`${API_BASE}${endpoints[type]}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ requirement_ids: ids })
        });
        const data = await response.json();
        
        if (response.ok && data.plantuml_code) {
            currentUMLCode = data.plantuml_code;
            currentUMLType = type;
            showCodeWithDownloadOptions();
            showNotification(`✅ ${type} diagram generated!`, 'success');
        } else {
            showOutput('umlOutput', data.detail || `Error generating ${type} diagram`, true);
        }
    } catch (e) {
        showOutput('umlOutput', `Error: ${e.message}`, true);
    }
}

function showCodeWithDownloadOptions() {
    const output = document.getElementById('umlOutput');
    if (!output) return;
    
    output.classList.remove('hidden');
    output.innerHTML = `
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin:10px 0;">
            <button onclick="copyUMLCodeAndOpen()" style="background:linear-gradient(135deg,#8b5cf6,#7c3aed);color:white;padding:8px 18px;border-radius:10px;border:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;font-weight:600;font-size:13px;">
                <i class="fas fa-copy"></i> Copy & Open PlantUML
            </button>
            <button onclick="copyUMLCode()" style="background:linear-gradient(135deg,#6b7280,#4b5563);color:white;padding:8px 18px;border-radius:10px;border:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;font-weight:600;font-size:13px;">
                <i class="fas fa-copy"></i> Copy Code Only
            </button>
            <button onclick="openPlantUMLWebsite()" style="background:linear-gradient(135deg,#3b82f6,#2563eb);color:white;padding:8px 18px;border-radius:10px;border:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;font-weight:600;font-size:13px;">
                <i class="fas fa-external-link-alt"></i> Open PlantUML Website
            </button>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <span style="color:#9ca3af;font-size:14px;">📋 PlantUML Code</span>
            <span style="color:#6b7280;font-size:12px;">${currentUMLType || 'Diagram'} | ${currentUMLCode ? currentUMLCode.length : 0} chars</span>
        </div>
        <pre style="white-space:pre-wrap;word-wrap:break-word;margin:0;">${currentUMLCode || 'No code generated'}</pre>
    `;
}

function copyUMLCodeAndOpen() {
    if (!currentUMLCode) {
        showNotification('❌ No code to copy. Generate a diagram first.', 'error');
        return;
    }
    
    navigator.clipboard.writeText(currentUMLCode)
        .then(() => {
            window.open('https://www.plantuml.com/plantuml/uml/', '_blank');
            showNotification('✅ Code copied! Paste it on PlantUML website.', 'success');
        })
        .catch(() => {
            const textarea = document.createElement('textarea');
            textarea.value = currentUMLCode;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);
            window.open('https://www.plantuml.com/plantuml/uml/', '_blank');
            showNotification('✅ Code copied! Paste it on PlantUML website.', 'success');
        });
}

function copyUMLCode() {
    if (!currentUMLCode) {
        showNotification('❌ No code to copy.', 'error');
        return;
    }
    
    navigator.clipboard.writeText(currentUMLCode)
        .then(() => showNotification('✅ Code copied!', 'success'))
        .catch(() => {
            const textarea = document.createElement('textarea');
            textarea.value = currentUMLCode;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);
            showNotification('✅ Code copied!', 'success');
        });
}

function openPlantUMLWebsite() {
    if (currentUMLCode) {
        const encoded = encodeURIComponent(currentUMLCode);
        window.open(`https://www.plantuml.com/plantuml/uml/${encoded}`, '_blank');
    } else {
        window.open('https://www.plantuml.com/plantuml/uml/', '_blank');
    }
    showNotification('✅ PlantUML opened!', 'info');
}

// ============================================
// FEATURE 4: SPRINT
// ============================================

async function createSprint() {
    const name = document.getElementById('sprintName');
    const goal = document.getElementById('sprintGoal');
    const start = document.getElementById('sprintStart');
    const end = document.getElementById('sprintEnd');
    const storyIds = getIds('sprintStoryIds');

    if (!name || !start || !end) {
        showOutput('sprintOutput', 'Please fill in name, start date, and end date.', true);
        return;
    }
    
    const nameVal = name.value.trim();
    const goalVal = goal ? goal.value.trim() : '';
    const startVal = start.value;
    const endVal = end.value;

    if (!nameVal || !startVal || !endVal) {
        showOutput('sprintOutput', 'Please fill in name, start date, and end date.', true);
        return;
    }

    try {
        showLoading('sprintOutput');
        const response = await fetch(`${API_BASE}/sprints`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: nameVal,
                goal: goalVal,
                start_date: startVal,
                end_date: endVal,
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
        showLoading('apiOutput');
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
// FEATURE 6: FRONTEND
// ============================================

async function generateFrontend() {
    const ids = getIds('frontendReqIds');
    if (!ids.length) {
        showOutput('frontendOutput', 'Please enter requirement IDs.', true);
        return;
    }

    try {
        showLoading('frontendOutput');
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
    const title = document.getElementById('prTitle');
    const description = document.getElementById('prDescription');
    const changes = document.getElementById('prChanges');
    
    if (!title || !description || !changes) {
        showOutput('prOutput', 'Please fill in all PR fields.', true);
        return;
    }
    
    const titleVal = title.value.trim();
    const descVal = description.value.trim();
    const changesVal = changes.value.trim();

    if (!titleVal || !descVal || !changesVal) {
        showOutput('prOutput', 'Please fill in all PR fields.', true);
        return;
    }

    try {
        showLoading('prOutput');
        const response = await fetch(`${API_BASE}/pr-review`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: titleVal, description: descVal, changes: changesVal })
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
// FEATURE 8: DOCS
// ============================================

async function generateReadme() {
    const name = document.getElementById('docName');
    const description = document.getElementById('docDesc');
    const features = document.getElementById('docFeatures');
    const techStack = document.getElementById('docTech');
    
    if (!name) {
        showOutput('docsOutput', 'Please enter a project name.', true);
        return;
    }
    
    const nameVal = name.value.trim();
    const descVal = description ? description.value.trim() : '';
    const featuresVal = features ? features.value.split(',').map(s => s.trim()).filter(Boolean) : [];
    const techVal = techStack ? techStack.value.split(',').map(s => s.trim()).filter(Boolean) : [];

    if (!nameVal) {
        showOutput('docsOutput', 'Please enter a project name.', true);
        return;
    }

    try {
        showLoading('docsOutput');
        const response = await fetch(`${API_BASE}/docs/readme`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: nameVal, description: descVal, features: featuresVal, tech_stack: techVal })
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
// FEATURE 9: TESTS
// ============================================

async function generateTests() {
    const ids = getIds('testReqIds');
    if (!ids.length) {
        showOutput('testsOutput', 'Please enter requirement IDs.', true);
        return;
    }

    try {
        showLoading('testsOutput');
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
        showLoading('trackingOutput');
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
        showLoading('trackingOutput');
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
// FEATURE 11: CHAT
// ============================================

async function askChat() {
    const question = document.getElementById('chatQuestion');
    if (!question) {
        showOutput('chatOutput', 'Please enter a question.', true);
        return;
    }
    
    const questionVal = question.value.trim();
    if (!questionVal) {
        showOutput('chatOutput', 'Please enter a question.', true);
        return;
    }

    try {
        showLoading('chatOutput');
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: questionVal })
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
    const message = document.getElementById('slackMessage');
    const channel = document.getElementById('slackChannel');
    
    if (!message) {
        showOutput('slackOutput', 'Please enter a message.', true);
        return;
    }
    
    const messageVal = message.value.trim();
    const channelVal = channel ? channel.value.trim() : '';

    if (!messageVal) {
        showOutput('slackOutput', 'Please enter a message.', true);
        return;
    }

    try {
        showLoading('slackOutput');
        const response = await fetch(`${API_BASE}/integrations/slack`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: messageVal, channel: channelVal })
        });
        const data = await response.json();
        showOutput('slackOutput', data);
    } catch (e) {
        showOutput('slackOutput', `Error: ${e.message}`, true);
    }
}

async function postPRComment() {
    const repo = document.getElementById('ghRepo');
    const prNumber = document.getElementById('ghPrNumber');
    const comment = document.getElementById('ghComment');
    
    if (!repo || !prNumber || !comment) {
        showOutput('ghOutput', 'Please fill in all fields.', true);
        return;
    }
    
    const repoVal = repo.value.trim();
    const prNum = parseInt(prNumber.value);
    const commentVal = comment.value.trim();

    if (!repoVal || !prNum || !commentVal) {
        showOutput('ghOutput', 'Please fill in all fields.', true);
        return;
    }

    try {
        showLoading('ghOutput');
        const response = await fetch(`${API_BASE}/integrations/github/pr-comment`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repo: repoVal, pr_number: prNum, comment: commentVal })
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
                if (typeof window[funcName] === 'function') {
                    window[funcName]();
                }
            }
        }
    }
});

// ============================================
// INITIALIZATION
// ============================================

document.addEventListener('DOMContentLoaded', async () => {
    checkAPI();
    
    const savedProject = localStorage.getItem('currentProjectId');
    if (savedProject) {
        currentProjectId = savedProject;
    }
    
    await loadProjects();
    
    if (currentProjectId) {
        const selector = document.getElementById('projectSelector');
        if (selector) selector.value = currentProjectId;
        await loadRequirements();
    }
    
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.add('tab-inactive');
    });
    const firstBtn = document.querySelector('[data-tab="requirements"]');
    if (firstBtn) {
        firstBtn.classList.remove('tab-inactive');
        firstBtn.classList.add('tab-active');
    }
});

console.log('🚀 AI SDLC Assistant v2.0 loaded!');
console.log('📋 Press Ctrl+Enter to execute the current tab\'s action.');
console.log('📡 API URL:', API_BASE);