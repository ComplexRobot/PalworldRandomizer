/** How far the pointer goes before the number changes, in pixels. */
export const DragReach = 8;

/** How far the pointer goes for each step, in pixels. */
const _stepWidth = 4;

/** How far across the pointer goes for the count of steps, which is negative for steps to the left. */
export function DistanceOf(steps: number): number {
    return Math.sign(steps) * DragReach + steps * _stepWidth;
}