import Path from "node:path";
import { fileURLToPath } from "node:url";
import { EntryPoints } from "./Lint/EntryPoints.ts";
import { CreateLintConfig } from "./Lint/LintConfig.ts";

export default CreateLintConfig(Path.dirname(fileURLToPath(import.meta.url)), EntryPoints, []);