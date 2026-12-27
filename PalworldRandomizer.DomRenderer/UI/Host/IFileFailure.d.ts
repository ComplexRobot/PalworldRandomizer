import type { GameFileObstacle } from "./GameFileObstacle.js";

/** Why the app cannot open a file that is there, with the error that a developer needs to find the cause. */
export interface IFileFailure {
    /** What the user reads. */
    readonly Obstacle: GameFileObstacle;

    /** The error for the error log. */
    readonly Error: Error;
}