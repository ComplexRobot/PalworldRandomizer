import type { DotNetObstacle } from "../UI/Host/DotNetObstacle.js";

/** The error of a page that did not become cross-origin isolated, which .NET needs. */
export class IsolationError extends Error {
    /** Why the page runs without .NET. */
    public readonly Obstacle: DotNetObstacle;

    /** Takes the obstacle, and the text that tells the details. */
    public constructor(obstacle: DotNetObstacle, details: string) {
        super(details);
        this.Obstacle = obstacle;
    }
}