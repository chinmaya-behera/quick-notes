const TOKEN_KEY = 'notes_token';

function setMessage(el, msg, isError = false) {
  el.textContent = msg || '';
  el.classList.toggle('error', !!isError);
}

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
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
  const auth = options.noAuth ? {} : authHeaders();
  const finalHeaders = { ...headers, ...auth };

  const res = await fetch(path, { ...options, headers: finalHeaders });
  const data = await res.json().catch(() => ({}));
  return { res, data };
}

async function handleSignup() {
  const signupForm = document.getElementById('signupForm');
  if (!signupForm) return;

  const authMessageEl = document.getElementById('authMessage');
  const signupUsername = document.getElementById('signupUsername');
  const signupPassword = document.getElementById('signupPassword');

  signupForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    setMessage(authMessageEl, 'Creating account...');

    const payload = { username: signupUsername.value, password: signupPassword.value };
    const { res, data } = await api('/api/signup', {
      method: 'POST',
      body: JSON.stringify(payload),
      noAuth: true,
    });

    if (!res.ok || data.error) {
      const statusPart = res.status ? ` (HTTP ${res.status})` : '';
      const detail = data && (data.error || data.detail || data.message);
      setMessage(authMessageEl, (detail || 'Signup failed') + statusPart, true);
      console.log('SIGNUP failed', { status: res.status, data });
      return;
    }


    setToken(data.token);
    setMessage(authMessageEl, 'Account created! Redirecting...');

    // Go to notes screen
    window.location.href = 'index.html';
  });
}

async function handleLogin() {
  const loginForm = document.getElementById('loginForm');
  if (!loginForm) return;

  const authMessageEl = document.getElementById('authMessage');
  const loginUsername = document.getElementById('loginUsername');
  const loginPassword = document.getElementById('loginPassword');

  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    setMessage(authMessageEl, 'Logging in...');

    const payload = { username: loginUsername.value, password: loginPassword.value };
    const { res, data } = await api('/api/login', {
      method: 'POST',
      body: JSON.stringify(payload),
      noAuth: true,
    });

    if (!res.ok || data.error) {
      const statusPart = res.status ? ` (HTTP ${res.status})` : '';
      const detail = data && (data.error || data.detail || data.message);
      setMessage(authMessageEl, (detail || 'Login failed') + statusPart, true);
      console.log('LOGIN failed', { status: res.status, data });
      return;
    }


    setToken(data.token);
    setMessage(authMessageEl, 'Logged in! Redirecting...');
    window.location.href = 'index.html';
  });
}

handleSignup();
handleLogin();

