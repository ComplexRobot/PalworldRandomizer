# What the check of the start speed knows of the browser app: whether it runs, and the state of its page.

# Whether the splash screen is closed.
SPLASH_IS_CLOSED = "document.querySelector('.splash.splash-close') !== null"

# Whether the app runs: the splash screen is closed, and the page shows an enabled button of the app that takes input.
STARTED = (f"{SPLASH_IS_CLOSED} && [...document.querySelectorAll('#app button')]"
    ".some(button => !button.disabled && button.closest('[inert]') === null && button.getClientRects().length > 0)")

# The state of the page's start: its isolation, its service worker, its reload count and the files it loaded.
PAGE_STATE = """({ isolated: crossOriginIsolated, controlled: navigator.serviceWorker.controller !== null,
    reloads: history.state, ready: document.readyState,
    loaded: performance.getEntriesByType('resource').map(entry => entry.name.split('/').pop()) })"""
