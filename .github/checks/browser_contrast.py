# The colors of the page as the browser checks read them.

# The function that gives a color of a style sheet in the way in which the browser gives it in a computed style.
COMPUTED_COLOR = """(color => {
    const probe = document.createElement('i');
    probe.style.color = color;
    document.body.append(probe);
    const { color: computed } = getComputedStyle(probe);
    probe.remove();
    return computed;
})"""
