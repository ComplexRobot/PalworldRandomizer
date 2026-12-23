import type { INoticesState } from "./INoticesState.ts";

/** The address of the file with the licenses and notices, which the build makes. */
const _address = "renderer/Notices.txt";

/** Loads the licenses and notices of everything of others that the app ships, or says that it failed. */
export async function LoadNotices(): Promise<INoticesState> {
    try {
        const response = await fetch(_address);
        return response.ok ? { Text: await response.text(), HasFailed: false } : { Text: null, HasFailed: true };
    } catch {
        return { Text: null, HasFailed: true };
    }
}