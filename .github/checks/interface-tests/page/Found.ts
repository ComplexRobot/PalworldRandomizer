/** What the look finds. Fails with the name of what is missing when it finds nothing. */
export function Found<Kind>(look: () => Kind | null, name: string): Kind {
    const found = look();

    if (found === null) {
        throw new Error(`The page does not show ${name}.`);
    }

    return found;
}