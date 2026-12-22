/** A Pal with the symbol of the game, the name that people read and the color of its picture. */
export interface IPal {
    /** The symbol that the text holds. */
    readonly symbol: string;

    /** The name that the editor shows in its place. */
    readonly name: string;

    /** The hue of the stand-in picture. */
    readonly hue: number;
}

/** The Pals that the editor knows. */
export const pals: readonly IPal[] = [
    { symbol: "SheepBall", name: "Lamball", hue: 40 },
    { symbol: "BOSS_SheepBall", name: "Lamball \u00b7 Alpha", hue: 0 },
    { symbol: "PinkCat", name: "Cattiva", hue: 330 },
    { symbol: "ChickenPal", name: "Chikipi", hue: 55 },
    { symbol: "Carbunclo", name: "Lifmunk", hue: 130 },
    { symbol: "Kitsunebi", name: "Foxparks", hue: 20 },
    { symbol: "BluePlatypus", name: "Fuack", hue: 210 },
    { symbol: "ElecCat", name: "Sparkit", hue: 50 },
];

/** The address of the stand-in picture of the Pal. */
export function PictureOf(pal: IPal): string {
    const color = `hsl(${String(pal.hue)} 70% 65%)`;
    return `data:image/svg+xml,${encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'>"
        + `<circle cx='8' cy='8' r='7' fill='${color}'/><circle cx='5.5' cy='7' r='1.2'/>`
        + "<circle cx='10.5' cy='7' r='1.2'/></svg>")}`;
}
