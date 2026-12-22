/** Makes an element with the class, the attributes and the content. */
export function Make<Tag extends keyof HTMLElementTagNameMap>(tag: Tag, className = "",
    attributes: Readonly<Record<string, string>> = {}, ...content: (Node | string)[]): HTMLElementTagNameMap[Tag] {
    const element = document.createElement(tag);
    element.className = className;

    for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, value);
    }

    element.append(...content);
    return element;
}
