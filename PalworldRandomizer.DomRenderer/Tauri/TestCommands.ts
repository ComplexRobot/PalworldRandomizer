import { mockIPC } from "@tauri-apps/api/mocks";

/** Answers each command of the page to the host by the function. */
export function AnswerCommands(answer: Parameters<typeof mockIPC>[0]): void {
    // Tauri looks for its functions in the window of the page, which Node.js lacks.
    Object.defineProperty(globalThis, "window", { value: globalThis, configurable: true });
    mockIPC(answer);
}