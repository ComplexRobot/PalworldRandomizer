import Path from "node:path";
import { fileURLToPath } from "node:url";
import { CreateLintConfig } from "./Lint/LintConfig.ts";

export default CreateLintConfig(Path.dirname(fileURLToPath(import.meta.url)));