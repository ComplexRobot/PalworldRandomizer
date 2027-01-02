// Stands first in the head of the page of the desktop app that asks, before each style and each other script, and notes
// what the policy of the page blocks: each directive with the kind of the address.
declare global {
    /** What the window of the desktop app that asks has. */
    interface Window {
        /** What the policy blocked so far. */
        BlockedByPolicy?: readonly string[];
    }
}

addEventListener("securitypolicyviolation", event => {
    window.BlockedByPolicy = [...window.BlockedByPolicy ?? [], `${event.effectiveDirective} ${event.blockedURI}`];
});

export {};