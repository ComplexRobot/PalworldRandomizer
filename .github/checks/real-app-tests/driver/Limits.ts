/** The most milliseconds that a step waits for a state before it fails. */
export const Limits = {
    /** For what the app or the system does at once. */
    Step: 10_000,

    /** For a start of the app, .NET or the web view, which take longest at their first start on a new machine. */
    Load: 40_000,
} as const;