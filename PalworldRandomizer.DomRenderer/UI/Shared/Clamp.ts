/** The number from the least to the most that is nearest to the value. */
export function Clamp(value: number, least: number, most: number): number {
    return Math.min(Math.max(value, least), most);
}