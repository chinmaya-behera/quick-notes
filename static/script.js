const notesEl = document.getElementById('notes');
const whoEl = document.getElementById('who');

const authBox = document.getElementById('auth');
const authMessageEl = document.getElementById('authMessage');
const notesScreen = document.getElementById('notesScreen');

const noteForm = document.getElementById('noteForm');
const contentEl = document.getElementById('content');
const messageEl = document.getElementById('message');
const logoutBtn = document.getElementById('logoutBtn');

const signupForm = document.getElementById('signupForm');
const loginForm = document.getElementById('loginForm');

const signupUsername = document.getElementById('signupUsername');
const signupPassword = document.getElementById('signupPassword');

const loginUsername = document.getElementById('loginUsername');
const loginPassword = document.getElementById('loginPassword');

const TOKEN_KEY = 'notes_token';

function setMessage(el, msg, isError = false) {
  el.textContent = msg || '';
  el.classList.toggle('error', !!isError);
}

function renderNotes(notes) {
  if (!Array.isArray(notes) || notes.length === 0) {
    notesEl.innerHTML = '<div class="note">No notes yet.</div>';
    return;
  }

  notesEl.innerHTML = notes
    .map(
      (n) => `
      <div class="note">
        <div class="meta">
          <span>Note #${n.id}</span>
          <span>${escapeHtml(n.created_at)}</span>
        </div>
        <div class="content">${escapeHtml(n.content)}</div>
      </div>
    `
    )
    .join('');
}

function escapeHtml(str) {
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '<')
    .replaceAll('>', '>')
    .replaceAll('"', '"')
    .replaceAll("'", '&#039;');
}

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function authHeaders() {
  const token = getToken();
  if (!token) return {};
  return { Authorization: `Bearer ${token}` };
}

async function api(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  const auth = authHeaders();
  const finalHeaders = { ...headers, ...auth };
  const res = await fetch(path, { ...options, headers: finalHeaders });
  const data = await res.json().catch(() => ({}));
  return { res, data };
}

async function fetchNotes() {
  const { res, data } = await api('/api/notes', { method: 'GET' });
  if (!res.ok || data.error) {
    renderNotes([]);
    setMessage(messageEl, data.error || 'Failed to load notes', true);
    return;
  }
  setMessage(messageEl, '');
  renderNotes(data.notes || []);
}

async function refreshMe() {
  const token = getToken();
  if (!token) {
    whoEl.textContent = '';
    authBox.style.display = '';
    notesScreen.style.display = 'none';
    return;
  }

  const { res, data } = await api('/api/me', { method: 'GET' });
  if (!res.ok || data.error) {
    localStorage.removeItem(TOKEN_KEY);
    whoEl.textContent = '';
    authBox.style.display = '';
    notesScreen.style.display = 'none';
    return;
  }

  whoEl.textContent = `Logged in as ${data.user.username}`;
  authBox.style.display = 'none';
  notesScreen.style.display = '';
  await fetchNotes();
}

signupForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  setMessage(authMessageEl, 'Creating account...');

  const payload = { username: signupUsername.value, password: signupPassword.value };
  const { res, data } = await api('/api/signup', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

  if (!res.ok || data.error) {
    setMessage(authMessageEl, data.error || 'Signup failed', true);
    return;
  }

  localStorage.setItem(TOKEN_KEY, data.token);
  setMessage(authMessageEl, 'Account created! Redirecting...');
  await refreshMe();
});

loginForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  setMessage(authMessageEl, 'Logging in...');

  const payload = { username: loginUsername.value, password: loginPassword.value };
  const { res, data } = await api('/api/login', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

  if (!res.ok || data.error) {
    setMessage(authMessageEl, data.error || 'Login failed', true);
    return;
  }

  localStorage.setItem(TOKEN_KEY, data.token);
  setMessage(authMessageEl, 'Logged in!');
  await refreshMe();
});

logoutBtn.addEventListener('click', () => {
  localStorage.removeItem(TOKEN_KEY);
  whoEl.textContent = '';
  notesScreen.style.display = 'none';
  authBox.style.display = '';
  setMessage(authMessageEl, 'Logged out.');
});

noteForm.addEventListener('submit', async (e) => {
  e.preventDefault();

  const payload = { content: contentEl.value };
  const btn = noteForm.querySelector('button[type="submit"]');
  btn.disabled = true;
  setMessage(messageEl, 'Saving...');

  try {
    const { res, data } = await api('/api/notes', {
      method: 'POST',
      body: JSON.stringify(payload),
    });

    if (!res.ok || data.error) {
      setMessage(messageEl, data.error || 'Failed to save note', true);
      return;
    }

    contentEl.value = '';
    setMessage(messageEl, 'Saved!');
    await fetchNotes();
  } catch (err) {
    setMessage(messageEl, 'Network error while saving note', true);
  } finally {
    btn.disabled = false;
    setTimeout(() => setMessage(messageEl, ''), 1200);
  }
});

refreshMe();


