/** The icons of the game that .NET saved during a loading of the game files, each a PNG file. */
export interface IIconFiles {
    /**
     * The picture of the icon with the name under which .NET saved it, or null when no icon has the name. Rejects with
     * the error of the host for an icon that the host cannot read.
     */
    Read(name: string): Promise<Blob | null>;
}