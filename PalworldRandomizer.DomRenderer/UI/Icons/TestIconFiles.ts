import Assert from "node:assert/strict";
import { resolveObjectURL } from "node:buffer";
import type { IIconFiles } from "../Host/IIconFiles.js";
import { IconPictures } from "./IconPictures.ts";
import type { IIconPictures } from "./IIconPictures.ts";

/** The icons of a host, which a test plans. Each holds a text in the place of a picture. */
export class TestIconFiles implements IIconFiles {
    /** The text of each icon by its name, or the error with which the host cannot read it. */
    public readonly Icons: Map<string, string | Error>;

    /** The name of each icon that the page asked for, in the order of the reads. */
    private readonly _asked: string[] = [];

    /** Makes a host with the icons. */
    public constructor(icons: Readonly<Record<string, string | Error>> = {}) {
        this.Icons = new Map(Object.entries(icons));
    }

    /** The name of each icon that the page asked for, in the order of the reads. */
    public get Asked(): readonly string[] {
        return this._asked;
    }

    /** Notes the name and gives the icon. */
    public Read(name: string): Promise<Blob | null> {
        this._asked.push(name);
        const icon = this.Icons.get(name);

        if (icon instanceof Error) {
            return Promise.reject(icon);
        }

        return Promise.resolve(icon === undefined ? null : new Blob([icon]));
    }
}

/** The pictures of a host without icons, which fails the test on an error. */
export function NoIcons(): IIconPictures {
    return new IconPictures(new TestIconFiles(), Assert.ifError);
}

/** The text of the icon that the address names, or null once the address has ended. */
export async function TextAt(address: string): Promise<string | null> {
    return await resolveObjectURL(address)?.text() ?? null;
}