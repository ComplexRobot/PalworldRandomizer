# The toasts that show whole, for the browser checks.
from browser_app import ALL_TOASTS

# Whether the content of the window holds each toast whole, from the oldest to the newest.
SHOWN_TOASTS = f"""(() => {{
    const content = document.querySelector('.content').getBoundingClientRect();
    return {ALL_TOASTS}.map(toast => toast.getBoundingClientRect())
        .map(toast => toast.left >= content.left && toast.right <= content.right && toast.top >= content.top
            && toast.bottom <= content.bottom);
}})()"""
