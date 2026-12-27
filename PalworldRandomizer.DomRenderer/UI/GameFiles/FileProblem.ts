import type { GameFileObstacle } from "../Host/GameFileObstacle.js";

/** Why the app cannot open the file of a box: the box is empty, or the host met an obstacle. */
export type FileProblem = "Empty" | GameFileObstacle;