/** The codes of the errors for a process that is gone, the second one until macOS has cleared the process up. */
const _goneCodes: readonly unknown[] = ["ESRCH", "EPERM"];

/** Ends the process of the number at once, or each one of the group whose number stands after a minus, if any runs. */
export function EndProcess(id: number): void {
    try {
        process.kill(id, "SIGKILL");
    } catch (error: unknown) {
        if (!(error instanceof Error && "code" in error && _goneCodes.includes(error.code))) {
            throw error;
        }
    }
}