# Usage: bash .github/checks/ui-trial/repo_probe.sh
# Puts two files of the trial, one with JSX, and a test into PalworldRandomizer.DomRenderer, runs the repo's own checks
# on them as they are, then with the settings that a .tsx file needs, and prints what each says about the new files.
# It judges nothing: its output is the answer.
set -uo pipefail
renderer=PalworldRandomizer.DomRenderer
folder=$renderer/Probe
mkdir "$folder"
git rm -rq --cached PalworldRandomizer.UiTrial
sed "s#../Shared/#./#" PalworldRandomizer.UiTrial/React/SpawnTree.tsx > "$folder/SpawnTree.tsx"
sed "s#../Shared/#./#" PalworldRandomizer.UiTrial/React/Controls.tsx > "$folder/Controls.tsx"
cp PalworldRandomizer.UiTrial/Shared/{Areas,Panels,Faults}.ts "$folder/"
cat > "$folder/SpawnTree.test.tsx" << 'END'
import { ok } from "node:assert/strict";
import { test } from "node:test";
import { renderToString } from "react-dom/server";

await test("A component renders in the Node test runner", () => {
    ok(renderToString(<b>Overworld</b>).includes("Overworld"));
});
END

# Runs the command and prints its exit code and the lines about the new files.
probe() {
    local name=$1
    shift
    local output code=0
    output=$("$@" 2>&1) || code=$?
    echo "== $name: exit $code"
    grep -E "Probe|tsx|TypeError|KeyError|Error:|rror TS|problems" <<< "$output" | head -25 ||
        { ((code == 0)) || tail -12 <<< "$output"; }
}

# Runs every check.
checks() {
    git add -A . ':!PalworldRandomizer.UiTrial' && git -c user.name=x -c user.email=x@x commit -qm probe
    git ls-files -z ':(attr:text)' > "$RUNNER_TEMP/files.txt"
    echo "new files in files.txt: $(tr '\0' '\n' < "$RUNNER_TEMP/files.txt" | grep -c Probe)"
    probe "file types" python -B .github/checks/file_types.py
    probe "abbreviations with names.py" python -B .github/checks/abbreviations.py
    probe "American spelling" python -B .github/checks/writing.py american-spelling
    probe "line length" python -B .github/checks/line_length.py
    cd "$renderer"
    probe "TypeScript 7" node node_modules/typescript-7/bin/tsc --pretty false -p tsconfig.json --noEmit
    probe "lint" node node_modules/eslint/bin/eslint.js --max-warnings 0 Probe
    node node_modules/eslint/bin/eslint.js -f json Probe > "$RUNNER_TEMP/lint.json" 2> /dev/null
    node -e 'const c = {}; for (const f of JSON.parse(require("fs").readFileSync(process.argv[1]))) for (const m of
        f.messages) c[m.ruleId] = (c[m.ruleId] ?? 0) + 1; console.log("lint by rule", c)' "$RUNNER_TEMP/lint.json"
    probe "Node test runner through jiti" node --import jiti/register --test Probe/SpawnTree.test.tsx
    probe "the same with JSX turned on" env 'JITI_JSX={"runtime":"automatic"}' node --import jiti/register --test Probe/SpawnTree.test.tsx
    probe "knip" node node_modules/knip/bin/knip.js --config Lint/KnipConfig.ts
    probe "esbuild with the arguments of the build" node node_modules/esbuild/bin/esbuild Probe/SpawnTree.tsx --bundle \
        --format=esm --target=es2024 --log-level=warning "--external:*.js" --outdir=/tmp/bundle --jsx=automatic
    cd ..
}

(cd "$renderer" && npm install --ignore-scripts --no-audit --no-fund --save-exact react@19.3.1 react-dom@19.3.1 \
    @ark-ui/react@5.40.3 @tanstack/react-virtual@3.15.4 && npm install --ignore-scripts --no-audit --no-fund \
    --save-exact --save-dev @types/react@19.3.4 @types/react-dom@19.3.0)
echo "#### As the repo is"
checks
echo "#### With the settings for .tsx"
sed -i 's/^\*\.ts text eol=lf$/*.ts text eol=lf\n*.tsx text eol=lf/' .gitattributes
sed -i 's/^\[\*\.ts\]$/[*.{ts,tsx}]/' .editorconfig
sed -i 's/^    "\.ts": (TYPESCRIPT_LANGUAGE.*/&\n    ".tsx": (TYPESCRIPT_LANGUAGE, functools.partial(parsed, TSX)),/' \
    .github/checks/names.py
python - << 'END'
import re
from pathlib import Path
path = Path(".github/checks/names.py")
text = path.read_text()
start = text.index("TYPESCRIPT = Grammar(")
end = text.index('""")', start) + 4
grammar = text[start:end].replace("TYPESCRIPT = ", "TSX = ", 1).replace("language_typescript()", "language_tsx()")
path.write_text(text[:end] + "\n" + grammar + text[end:])
END
sed -i 's#"include": \["\*\*/\*\.ts"\]#"jsx": "react-jsx", "include": ["**/*.ts", "**/*.tsx"]#' "$renderer/tsconfig.json"
python - "$renderer/tsconfig.json" << 'END'
import json
import sys
from pathlib import Path
path = Path(sys.argv[1])
settings = json.loads(path.read_text())
settings["compilerOptions"]["jsx"] = settings.pop("jsx")
path.write_text(json.dumps(settings, indent=4) + "\n")
END
sed -i 's#readonly string\[\] = \["\*\*/\*\.ts"\]#readonly string[] = ["**/*.ts", "**/*.tsx"]#;
    s#"import-x/extensions": \["\.ts"\]#"import-x/extensions": [".ts", ".tsx"]#;
    s#"@typescript-eslint/parser": \["\.ts"\]#"@typescript-eslint/parser": [".ts", ".tsx"]#' "$renderer/Lint/LintConfig.ts"
sed -i 's#project: \["\*\*/\*\.ts"\]#project: ["**/*.ts", "**/*.tsx"]#' "$renderer/Lint/KnipConfig.ts"
checks
git diff HEAD~1 --stat
