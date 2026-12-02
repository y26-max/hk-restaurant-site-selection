const API_BASE = '';

function getToken() {
    return localStorage.getItem('access_token');
}

function setToken(token) {
    localStorage.setItem('access_token', token);
}

function removeToken() {
    localStorage.removeItem('access_token');
}

function isLoggedIn() {
    return !!getToken();
}

async function fetchAPI(url, options = {}) {
    options.headers = options.headers || {};
    const token = getToken();
    if (token) {
        options.headers['Authorization'] = `Bearer ${token}`;
    }
    if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(options.body);
    }
    const res = await fetch(API_BASE + url, options);
    if (res.status === 401) {
        removeToken();
        if (!window.location.pathname.startsWith('/login')) {
            window.location.href = '/login';
        }
    }
    const originalJson = res.json.bind(res);
    res.json = async () => localizeDisplayData(await originalJson());
    return res;
}

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    toast.textContent = uiLabel(message);
    toast.classList.remove('hidden', 'bg-red-600', 'bg-green-600', 'bg-gray-800');
    toast.classList.add(type === 'error' ? 'bg-red-600' : type === 'success' ? 'bg-green-600' : 'bg-gray-800');
    setTimeout(() => toast.classList.add('hidden'), 3000);
}

function formatCurrency(value, prefix = 'HK$') {
    if (value === null || value === undefined) return '-';
    return prefix + Number(value).toLocaleString('en-HK', { maximumFractionDigits: 0 });
}

function logout() {
    removeToken();
    window.location.href = '/';
}

async function updateNavbar() {
    const guestNav = document.getElementById('navGuest');
    const userNav = document.getElementById('navUser');
    if (!guestNav || !userNav) return;

    if (!isLoggedIn()) {
        guestNav.classList.remove('hidden');
        guestNav.classList.add('flex');
        userNav.classList.add('hidden');
        userNav.classList.remove('flex');
        return;
    }

    
    guestNav.classList.add('hidden');
    guestNav.classList.remove('flex');
    userNav.classList.remove('hidden');
    userNav.classList.add('flex');

    const res = await fetch('/api/auth/me', {
        headers: { 'Authorization': `Bearer ${getToken()}` }
    });

    if (!res.ok) {
        removeToken();
        guestNav.classList.remove('hidden');
        guestNav.classList.add('flex');
        userNav.classList.add('hidden');
        userNav.classList.remove('flex');
        return;
    }

    const user = await res.json();
    const usernameEl = document.getElementById('navUsername');
    if (usernameEl) usernameEl.textContent = user.username;
}

async function loadCurrentUser() {
    if (!isLoggedIn()) return null;
    try {
        const res = await fetchAPI('/api/auth/me');
        if (res.ok) return await res.json();
        removeToken();
        return null;
    } catch (e) {
        return null;
    }
}

function requireAuth() {
    if (!isLoggedIn()) {
        window.location.href = '/login';
    }
}


if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', updateNavbar);
} else {
    updateNavbar();
}