import type Assert from "node:assert/strict";

/** The most letters of an element in a text. */
const _longestElement = 300;

/**
 * The comparisons of Node.js, with how many levels of a value they look into for an element. The first two compare only
 * the values themselves.
 */
const _comparisons = [["equal", 0], ["notEqual", 0], ["deepEqual", 4], ["notDeepEqual", 4]] as const;

/** Whether the value is an object that a literal made. */
function IsPlain(value: unknown): value is Readonly<Record<string, unknown>> {
    return typeof value === "object" && value !== null && Object.getPrototypeOf(value) === Object.prototype;
}

/** Whether the value is an element or another node of a page. A test without a page has none. */
function IsNode(value: unknown): value is Node {
    return typeof Node !== "undefined" && value instanceof Node;
}

/** The text for the node, which no other node of the list has. Adds the node to the list. */
function TextOf(node: Node, nodes: Node[]): string {
    const place = nodes.includes(node) ? nodes.indexOf(node) : nodes.push(node) - 1;
    const text = node instanceof Element ? node.outerHTML : node.textContent ?? node.nodeName;
    return `${text.slice(0, _longestElement)} (element ${String(place + 1)})`;
}

/** The value with a text for each node in it, down to the depth. A value without a node stays the same object. */
function WithTexts(value: unknown, depth: number, nodes: Node[]): unknown {
    if (IsNode(value)) {
        return TextOf(value, nodes);
    }

    if (depth === 0) {
        return value;
    }

    if (Array.isArray(value)) {
        const items = value.map((item: unknown) => WithTexts(item, depth - 1, nodes));
        return items.some((item, place) => item !== value[place]) ? items : value;
    }

    if (!IsPlain(value)) {
        return value;
    }

    const members = Object.entries(value).map(([name, item]) => [name, WithTexts(item, depth - 1, nodes)] as const);
    return members.some(([name, item]) => item !== value[name]) ? Object.fromEntries(members) : value;
}

/**
 * The assertions, whose comparisons get a text for each element of the page. A failed comparison shows a value with
 * all that it leads to, which for an element is the whole page and all of jsdom, and fills the memory.
 */
export function ReadableAssertions(assertions: typeof Assert): object {
    const comparisons = _comparisons.map(([name, depth]) =>
        [name, (actual: unknown, expected: unknown, message?: string | Error) => {
            const nodes: Node[] = [];
            const compare: (...values: Parameters<typeof Assert.equal>) => void = assertions[name];
            compare(WithTexts(actual, depth, nodes), WithTexts(expected, depth, nodes), message);
        }] as const);
    return { ...assertions, ...Object.fromEntries(comparisons) };
}