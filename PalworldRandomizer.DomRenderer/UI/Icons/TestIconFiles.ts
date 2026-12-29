import Assert from "node:assert/strict";
import { resolveObjectURL } from "node:buffer";
import type { IIconFiles } from "../Host/IIconFiles.js";
import { IconPictures } from "./IconPictures.ts";
import type { IIconPictures } from "./IIconPictures.ts";

/** The name of the icon of a Pal. */
export const PalIcon = "PalIcon/Pal.png";

/** The name of the icon of a human. */
export const HumanIcon = "NPC/Human.png";

/** The icons of a host, which a test plans. Each holds a text in the place of a picture. */
export class TestIconFiles implements IIconFiles {
    /** The text of each icon by its name, or the error with which the host cannot read it. */
    private readonly _icons: Map<string, string | Error>;

    /** The name of each icon that the page asked for, in the order of the reads. */
    private readonly _asked: string[] = [];

    /** Makes a host with the icons. */
    public constructor(icons: Readonly<Record<string, string | Error>> = {}) {
        this._icons = new Map(Object.entries(icons));
    }

    /** The name of each icon that the page asked for, in the order of the reads. */
    public get Asked(): readonly string[] {
        return this._asked;
    }

    /** Saves the icon under the name, in the place of the one before. */
    public Save(name: string, icon: string): void {
        this._icons.set(name, icon);
    }

    /** Notes the name and gives the icon. */
    public Read(name: string): Promise<Blob | null> {
        this._asked.push(name);
        const icon = this._icons.get(name);

        if (icon instanceof Error) {
            return Promise.reject(icon);
        }

        return Promise.resolve(icon === undefined ? null : new Blob([icon]));
    }
}

/** The pictures of a host with an icon of each name, whose text is the name. They fail the test on an error. */
export function PicturesOf(...names: readonly string[]): IIconPictures {
    return new IconPictures(new TestIconFiles(Object.fromEntries(names.map(name => [name, name]))), Assert.ifError);
}

/** The pictures of a host without icons, which fail the test on an error. */
export function NoIcons(): IIconPictures {
    return PicturesOf();
}

/** The text of the icon that the address names, or null once the address has ended. */
export async function TextAt(address: string): Promise<string | null> {
    return await resolveObjectURL(address)?.text() ?? null;
}