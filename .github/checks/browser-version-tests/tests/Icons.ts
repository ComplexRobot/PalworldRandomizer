/** The width of the picture in the made-up archive, and of its visible part, to which .NET cuts some of them. */
export const WholeIcon = 8;
const _cut = 4;

/** The names with a number of two digits each, from 0 on. */
function Numbered(start: string, count: number): readonly string[] {
    return [...Array(count).keys()].map(number => `${start}${String(number).padStart(2, "0")}.png`);
}

/** The icons with the width of their pictures. */
function Wide(width: number, ...names: readonly string[]): readonly (readonly [string, number])[] {
    return names.map((name): [string, number] => [name, width]);
}

/** The icons that .NET saves from the made-up archive, each with the width of its picture, as the database has them. */
export const SavedIcons: readonly (readonly [string, number])[] = [
    ...Wide(WholeIcon, "InventoryItemIcon/T_itemicon_Weapon_Bat.png", "PalIcon/Human/T_CommonHuman_icon_normal.png",
        "PalIcon/T_MadeUpPal.png", "PalIcon/T_icon_unknown.png", ...Numbered("Symbol/T_Icon_element_s_", 9)),
    ...Wide(_cut, "Symbol/T_icon_enemy_strong.png", ...Numbered("Symbol/T_icon_palwork_", 13),
        "Symbol/T_icon_timezone_night.png"),
];

/**
 * The icons in the database with the width of each picture, or with PageNames.NoPicture for a file that is none. An
 * entry whose name is no text or that is no file gives a text that says so. Runs in the page.
 */
export async function StoredIcons(): Promise<readonly (readonly [string, number | string])[]> {
    /** The result of the request. */
    async function Settle<Result>(request: IDBRequest<Result>): Promise<Result> {
        return new Promise((resolve, reject) => {
            request.onsuccess = () => {
                resolve(request.result);
            };
            request.onerror = () => {
                reject(request.error ?? new Error("The database gave no reason."));
            };
        });
    }

    const { IconDatabase: name, IconStore: store, NoPicture: noPicture } = window.PageNames;
    const database = await Settle(indexedDB.open(name));

    try {
        const icons = database.transaction(store).objectStore(store);
        const [names, files] = await Promise.all([Settle(icons.getAllKeys()), Settle<unknown[]>(icons.getAll())]);
        return await Promise.all(names.map(async (icon, place): Promise<[string, number | string]> => {
            const file = files[place];
            return [typeof icon === "string" ? icon : "no text", file instanceof Blob
                ? await createImageBitmap(file).then(picture => picture.width, () => noPicture) : "no file"];
        }));
    } finally {
        database.close();
    }
}

/**
 * What the open lists show for the icons of their characters, each value once: the width of a picture, "none" for the
 * plain part in the place of a missing one, or "loading". Runs in the page.
 */
export function ShownIcons(): readonly (number | string)[] {
    const shown = [...document.querySelectorAll(".member-icon")].map(icon => {
        const picture = icon.querySelector("img");

        if (picture?.complete === true) {
            return picture.naturalWidth;
        }

        return icon.querySelector(".missing-icon") === null ? "loading" : "none";
    });
    return [...new Set(shown)];
}

/** Puts a file that is no picture in the place of each icon in the database. Runs in the page. */
export async function ChangeIcons(): Promise<void> {
    await new Promise((resolve, reject) => {
        const { IconDatabase: name, IconStore: store } = window.PageNames;
        const opening = indexedDB.open(name);
        opening.onerror = reject;
        opening.onsuccess = () => {
            const transaction = opening.result.transaction(store, "readwrite");
            const cursors = transaction.objectStore(store).openCursor();
            cursors.onsuccess = () => {
                cursors.result?.update(new Blob(["changed"], { type: "image/png" }));
                cursors.result?.continue();
            };
            transaction.oncomplete = resolve;
            transaction.onabort = reject;
            opening.result.close();
        };
    });
}