import { BaseDirectory, readTextFile } from "@tauri-apps/plugin-fs";
import { info } from "@tauri-apps/plugin-log";
import { IsObject } from "../../made-up-host/IsObject.ts";
import { LineTag, ReplyName } from "../DesktopNames.ts";
import type { PageMessage } from "../PageMessage.ts";
import type { IDriverLink } from "./IDriverLink.ts";
import { Pause } from "./Waiting.ts";

declare global {
    /** What the window has where the driver of a browser started the page. */
    interface Window {
        /** Hands the message to the driver, and gives its reply. */
        readonly SendToDriver?: (message: PageMessage) => Promise<unknown>;

        /** What the driver tells at the start of the page, which is there before the page runs a script. */
        readonly QuestionStart?: unknown;
    }
}

/** The file with the reply to the last message, among the settings files, which alone the page may read. */
const _replyFile = `Config/${ReplyName}`;

/** The milliseconds between two looks at the file. */
const _lookPause = 5;

/** The text with a code in the place of each letter outside ASCII, which the output of the app loses on Windows. */
function Escaped(text: string): string {
    return text.replace(/[^ -~]/g, letter => `\\u${letter.charCodeAt(0).toString(16).padStart(4, "0")}`);
}

/** The reply to the message of the number, or undefined while the file does not hold it whole. */
function ReplyIn(text: string, number: number): unknown {
    try {
        const reply: unknown = JSON.parse(text);
        return IsObject(reply) && reply.Number === number ? reply.Reply : undefined;
    } catch (error: unknown) {
        if (error instanceof SyntaxError) {
            return undefined;
        }

        throw error;
    }
}

/** The link of the desktop app, which has a line of its output for each message and finds the reply in a file. */
class DesktopLink implements IDriverLink {
    /** The number of the last message. */
    private _number = 0;

    /** Asks the driver. */
    public Start(): Promise<unknown> {
        return this.Send({ Kind: "Begin" });
    }

    /** Writes the message and waits for the reply. */
    public async Send(message: PageMessage): Promise<unknown> {
        const number = ++this._number;
        await info(`${LineTag}${Escaped(JSON.stringify({ Number: number, Message: message }))}`);
        let reply: unknown;

        while (reply === undefined) {
            await Pause(_lookPause);
            reply = ReplyIn(await readTextFile(_replyFile, { baseDir: BaseDirectory.AppLocalData }), number);
        }

        return reply;
    }
}

/** The link of the host in whose page the script runs. */
export function NewDriverLink(): IDriverLink {
    const send = window.SendToDriver;
    return send === undefined ? new DesktopLink()
        : { Start: () => Promise.resolve(window.QuestionStart), Send: send };
}