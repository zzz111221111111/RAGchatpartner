/**
 * RAG 智能客服 — 前端交互逻辑
 * 功能: SSE 流式聊天 / 文件上传 / 文档管理 / 会话切换
 */

// ============ State ============
const state = {
    currentSessionId: 'user_001',
    selectedFile: null,
    currentStreamAbort: null,
};

// ============ DOM Refs ============
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const dom = {
    chatMessages: $('#chatMessages'),
    messageInput: $('#messageInput'),
    sendBtn: $('#sendBtn'),
    sessionSelect: $('#sessionSelect'),
    newSessionBtn: $('#newSessionBtn'),
    deleteSessionBtn: $('#deleteSessionBtn'),
    renameSessionBtn: $('#renameSessionBtn'),
    uploadZone: $('#uploadZone'),
    fileInput: $('#fileInput'),
    uploadSelected: $('#uploadSelected'),
    uploadBtn: $('#uploadBtn'),
    uploadStatus: $('#uploadStatus'),
    docList: $('#docList'),
    docCount: $('#docCount'),
    sidebar: $('#sidebar'),
    sidebarToggle: $('#sidebarToggle'),
    expandSidebar: $('#expandSidebar'),
    toastContainer: $('#toastContainer'),
};


// ============ Init ============
function init() {
    loadSessions();
    loadDocumentList();
    loadChatHistory(state.currentSessionId);
    setupEventListeners();
}

function setupEventListeners() {
    // Chat
    dom.sendBtn.addEventListener('click', sendMessage);
    dom.messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    dom.messageInput.addEventListener('input', autoResizeInput);

    // Session
    dom.sessionSelect.addEventListener('change', switchSession);
    dom.newSessionBtn.addEventListener('click', createSession);
    dom.deleteSessionBtn.addEventListener('click', deleteSession);
    dom.renameSessionBtn.addEventListener('click', renameSession);

    // Upload
    dom.uploadZone.addEventListener('click', () => dom.fileInput.click());
    dom.uploadZone.addEventListener('dragover', handleDragOver);
    dom.uploadZone.addEventListener('dragleave', handleDragLeave);
    dom.uploadZone.addEventListener('drop', handleDrop);
    dom.fileInput.addEventListener('change', handleFileSelect);
    dom.uploadBtn.addEventListener('click', uploadFile);

    // Sidebar toggle
    dom.sidebarToggle.addEventListener('click', toggleSidebar);
    dom.expandSidebar.addEventListener('click', toggleSidebar);
}


// ============ Chat ============
function sendMessage() {
    const message = dom.messageInput.value.trim();
    if (!message) return;

    // Clear welcome message
    const welcome = dom.chatMessages.querySelector('.chat-welcome');
    if (welcome) welcome.remove();

    // Add user message bubble
    appendMessage('user', message);

    // Clear input
    dom.messageInput.value = '';
    autoResizeInput();

    // Add assistant loading bubble
    const loadingEl = appendMessage('assistant', '', true);

    // Start SSE stream
    const encodedMsg = encodeURIComponent(message);
    const encodedSession = encodeURIComponent(state.currentSessionId);
    const eventSource = new EventSource(
        `/api/chat/stream?message=${encodedMsg}&session_id=${encodedSession}`
    );

    state.currentStreamAbort = () => eventSource.close();

    let fullResponse = '';
    const contentEl = loadingEl.querySelector('.message-content');

    eventSource.onmessage = (event) => {
        const data = event.data;

        if (data === '[DONE]') {
            eventSource.close();
            state.currentStreamAbort = null;
            // Remove loading class, finalize
            contentEl.parentElement.classList.remove('message-loading');
        } else if (data.startsWith('[ERROR]')) {
            eventSource.close();
            state.currentStreamAbort = null;
            const errorMsg = data.replace('[ERROR] ', '');
            contentEl.parentElement.classList.remove('message-loading');
            contentEl.parentElement.classList.add('message-error');
            contentEl.textContent = '⚠️ ' + errorMsg;
        } else {
            // First chunk: replace loading indicator with real content
            if (fullResponse === '') {
                contentEl.innerHTML = '';
            }
            fullResponse += data;
            contentEl.textContent = fullResponse;
        }
    };

    eventSource.onerror = () => {
        eventSource.close();
        state.currentStreamAbort = null;
        if (fullResponse === '') {
            contentEl.parentElement.classList.remove('message-loading');
            contentEl.parentElement.classList.add('message-error');
            contentEl.textContent = '⚠️ 连接失败，请检查服务是否正常运行';
        }
    };
}

function appendMessage(role, content, isLoading = false) {
    const wrapper = document.createElement('div');
    wrapper.className = `message message-${role}`;
    if (isLoading) wrapper.classList.add('message-loading');

    // Avatar
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'user' ? '👤' : 'AI';

    // Content
    const bubble = document.createElement('div');
    bubble.className = 'message-content';
    if (isLoading) {
        bubble.innerHTML = '<div class="dot-pulse"><span></span><span></span><span></span></div>';
    } else {
        bubble.textContent = content;
    }

    wrapper.appendChild(avatar);
    wrapper.appendChild(bubble);
    dom.chatMessages.appendChild(wrapper);

    // Scroll to bottom
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;

    return wrapper;
}

function autoResizeInput() {
    dom.messageInput.style.height = 'auto';
    dom.messageInput.style.height = Math.min(dom.messageInput.scrollHeight, 120) + 'px';
}


// ============ Sessions ============
async function loadSessions() {
    try {
        const resp = await fetch('/api/sessions');
        const data = await resp.json();
        dom.sessionSelect.innerHTML = '';
        data.sessions.forEach(s => {
            const opt = document.createElement('option');
            opt.value = s.id;
            opt.textContent = s.id;
            if (s.id === state.currentSessionId) opt.selected = true;
            dom.sessionSelect.appendChild(opt);
        });
    } catch (err) {
        console.error('加载会话列表失败:', err);
    }
}

async function switchSession() {
    const newId = dom.sessionSelect.value;
    if (newId === state.currentSessionId) return;
    state.currentSessionId = newId;
    await loadChatHistory(newId);
}

async function loadChatHistory(sessionId) {
    console.log('[loadChatHistory] 开始加载会话:', sessionId);
    try {
        const resp = await fetch(`/api/chat/history?session_id=${encodeURIComponent(sessionId)}`);
        console.log('[loadChatHistory] 响应状态:', resp.status);
        const data = await resp.json();
        console.log('[loadChatHistory] 收到消息数:', data.messages ? data.messages.length : 0);

        dom.chatMessages.innerHTML = '';

        if (!data.messages || data.messages.length === 0) {
            console.log('[loadChatHistory] 无历史消息，显示欢迎页');
            dom.chatMessages.innerHTML = `
                <div class="chat-welcome">
                    <div class="welcome-icon">🤖</div>
                    <h3>已切换到会话: ${sessionId}</h3>
                    <p>基于知识库文档回答你的问题</p>
                </div>`;
            return;
        }

        console.log('[loadChatHistory] 开始渲染消息...');
        data.messages.forEach((msg, i) => {
            console.log(`[loadChatHistory] 渲染第${i}条:`, msg.role, msg.content.substring(0, 30));
            appendMessage(msg.role, msg.content);
        });
        console.log('[loadChatHistory] 渲染完成');
    } catch (err) {
        console.error('[loadChatHistory] 加载失败:', err);
        dom.chatMessages.innerHTML = `
            <div class="chat-welcome">
                <div class="welcome-icon">🤖</div>
                <h3>已切换到会话: ${sessionId}</h3>
                <p>基于知识库文档回答你的问题</p>
            </div>`;
    }
}

async function createSession() {
    try {
        const resp = await fetch('/api/sessions', { method: 'POST' });
        const data = await resp.json();
        await loadSessions();
        dom.sessionSelect.value = data.session_id;
        state.currentSessionId = data.session_id;
        // Clear chat
        dom.chatMessages.innerHTML = `
            <div class="chat-welcome">
                <div class="welcome-icon">🤖</div>
                <h3>新会话已创建</h3>
                <p>会话 ID: ${data.session_id}</p>
            </div>`;
        showToast(`会话 ${data.session_id} 已创建`, 'success');
    } catch (err) {
        showToast('创建会话失败', 'error');
    }
}

async function renameSession() {
    const oldId = state.currentSessionId;
    const newName = prompt(`将会话 "${oldId}" 重命名为：`, oldId);
    if (!newName || newName.trim() === '' || newName.trim() === oldId) return;

    try {
        const resp = await fetch(
            `/api/sessions/${encodeURIComponent(oldId)}/rename?new_name=${encodeURIComponent(newName.trim())}`,
            { method: 'PUT' }
        );
        const result = await resp.json();

        if (!resp.ok) {
            showToast(result.detail || '重命名失败', 'error');
            return;
        }

        showToast(result.message, 'success');
        state.currentSessionId = result.new_name;
        await loadSessions();
        dom.sessionSelect.value = result.new_name;
    } catch (err) {
        showToast('重命名失败：网络错误', 'error');
    }
}

async function deleteSession() {
    const sessionId = state.currentSessionId;
    if (!confirm(`确定删除会话 "${sessionId}"？\n该会话的所有聊天记录将被永久删除。`)) return;

    try {
        const resp = await fetch(`/api/sessions/${encodeURIComponent(sessionId)}`, {
            method: 'DELETE',
        });
        const result = await resp.json();

        if (!resp.ok) {
            showToast(result.detail || '删除失败', 'error');
            return;
        }

        showToast(result.message, 'success');

        // 重新加载会话列表
        await loadSessions();

        // 如果还有其他会话，切换到第一个；否则创建默认会话
        if (dom.sessionSelect.options.length > 0) {
            state.currentSessionId = dom.sessionSelect.options[0].value;
            dom.sessionSelect.value = state.currentSessionId;
            await loadChatHistory(state.currentSessionId);
        } else {
            // 所有会话都被删了，创建一个默认的
            const resp = await fetch('/api/sessions', { method: 'POST' });
            const data = await resp.json();
            await loadSessions();
            dom.sessionSelect.value = data.session_id;
            state.currentSessionId = data.session_id;
            dom.chatMessages.innerHTML = `
                <div class="chat-welcome">
                    <div class="welcome-icon">🤖</div>
                    <h3>新会话已创建</h3>
                    <p>会话 ID: ${data.session_id}</p>
                </div>`;
        }
    } catch (err) {
        showToast('删除会话失败：网络错误', 'error');
    }
}


// ============ Upload ============
function handleDragOver(e) {
    e.preventDefault();
    dom.uploadZone.classList.add('dragover');
}

function handleDragLeave() {
    dom.uploadZone.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    dom.uploadZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) selectFile(file);
}

function handleFileSelect() {
    const file = dom.fileInput.files[0];
    if (file) selectFile(file);
}

function selectFile(file) {
    if (!file.name.endsWith('.txt') && !file.name.endsWith('.docx')) {
        showToast('仅支持 .txt 和 .docx 文件', 'error');
        return;
    }
    state.selectedFile = file;
    dom.uploadSelected.style.display = 'block';
    dom.uploadSelected.textContent = `✓ 已选择: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    dom.uploadBtn.disabled = false;
    dom.uploadStatus.textContent = '';
}

async function uploadFile() {
    if (!state.selectedFile) return;

    dom.uploadBtn.disabled = true;
    dom.uploadBtn.textContent = '上传中...';
    dom.uploadStatus.textContent = '';

    try {
        const formData = new FormData();
        formData.append('file', state.selectedFile);

        const resp = await fetch('/api/knowledge/upload', {
            method: 'POST',
            body: formData,
        });

        const result = await resp.json();

        if (resp.ok) {
            dom.uploadStatus.innerHTML = `<span style="color:var(--success)">✓ ${result.message}</span>`;
            showToast(result.message, 'success');
            // Reset
            state.selectedFile = null;
            dom.uploadSelected.style.display = 'none';
            dom.fileInput.value = '';
            // Refresh list
            loadDocumentList();
        } else {
            dom.uploadStatus.innerHTML = `<span style="color:var(--danger)">✗ ${result.detail}</span>`;
            showToast(result.detail || '上传失败', 'error');
        }
    } catch (err) {
        dom.uploadStatus.innerHTML = `<span style="color:var(--danger)">✗ 网络错误</span>`;
        showToast('上传失败：网络错误', 'error');
    } finally {
        dom.uploadBtn.disabled = false;
        dom.uploadBtn.textContent = '上传到知识库';
    }
}


// ============ Document List ============
async function loadDocumentList() {
    try {
        const resp = await fetch('/api/knowledge/list');
        const data = await resp.json();
        renderDocumentList(data.files || []);
    } catch (err) {
        console.error('加载文档列表失败:', err);
    }
}

function renderDocumentList(files) {
    dom.docCount.textContent = files.length;

    if (files.length === 0) {
        dom.docList.innerHTML = '<li class="doc-item-empty">暂无文档</li>';
        return;
    }

    dom.docList.innerHTML = '';
    files.forEach(f => {
        const li = document.createElement('li');
        li.className = 'doc-item';
        li.innerHTML = `
            <span class="doc-item-name" title="${escapeHtml(f.filename)}">📝 ${escapeHtml(f.filename)}</span>
            <span class="doc-item-time">${escapeHtml(f.time)}</span>
            <button class="btn-danger-sm" title="删除此文档">🗑️</button>
        `;
        li.querySelector('.btn-danger-sm').addEventListener('click', () => deleteDocument(f.md5, f.filename));
        dom.docList.appendChild(li);
    });
}

async function deleteDocument(md5, filename) {
    if (!confirm(`确定删除文档 "${filename}"？\n删除后将无法通过此文档检索信息。`)) return;

    try {
        const resp = await fetch(`/api/knowledge/${encodeURIComponent(md5)}`, {
            method: 'DELETE',
        });
        const result = await resp.json();

        if (resp.ok) {
            showToast(result.message, 'success');
            loadDocumentList();
        } else {
            showToast(result.detail || '删除失败', 'error');
        }
    } catch (err) {
        showToast('删除失败：网络错误', 'error');
    }
}


// ============ Sidebar Toggle ============
function toggleSidebar() {
    dom.sidebar.classList.toggle('collapsed');
    const collapsed = dom.sidebar.classList.contains('collapsed');
    dom.sidebarToggle.style.display = collapsed ? 'none' : 'flex';
    dom.expandSidebar.style.display = collapsed ? 'flex' : 'none';
}


// ============ Toast ============
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    dom.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}


// ============ Utils ============
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}


// ============ Start ============
document.addEventListener('DOMContentLoaded', init);
