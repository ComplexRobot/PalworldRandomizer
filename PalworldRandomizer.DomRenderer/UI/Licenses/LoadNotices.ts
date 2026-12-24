import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { ErrorLog } from "../Host/ErrorLog.js";
import type { INoticesState } from "./INoticesState.ts";

/** The address of the file with the licenses and notices, which the build makes. */
const _address = "Assets/Notices.txt";

/** Loads the licenses and notices of everything of others that the app ships, or logs why it failed and says so. */
export async function LoadNotices(errorLog: ErrorLog): Promise<INoticesState> {
    try {
        const response = await fetch(_address);

        if (!response.ok) {
            throw new Error(`The request for ${_address} got the status ${String(response.status)}.`);
        }

        return { Text: await response.text(), HasFailed: false };
    } catch (error: unknown) {
        errorLog.ReportError(ErrorText(error));
        return { Text: null, HasFailed: true };
    }
}