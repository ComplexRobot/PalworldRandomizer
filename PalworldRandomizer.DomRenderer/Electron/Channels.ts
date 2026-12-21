/** The names of the IPC channels between the main process of the Electron host and the preload script of its page. */
export const Channels = {
    Report: "report",
    Ask: "ask",
    Fail: "fail",
    Restyle: "restyle",
    Ready: "ready",
    Update: "update",
} as const;
