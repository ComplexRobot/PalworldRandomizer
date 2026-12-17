# Trial only, for the pull request agent/161-ts-compiler-trial: bash .github/checks/typescript_compilers.sh, after
# the renderer's packages are installed. Prints which TypeScript compiler the renderer's build runs, which TypeScript
# typescript-eslint loads, and where npm linked the tsc command that both packages declare. Then runs TypeScript 6 and
# TypeScript 7 with the renderer's tsconfig.json and no output on four inputs: the renderer's files, a planted syntax
# fault, planted type faults and planted faults that only the lint rules find. Prints both outputs, their exit codes
# and their differences, and the lint output for each input. For each pair of outputs it also prints the bytes of
# their first lines, their counts of bytes, carriage returns and line feeds, their SHA-256 sums as written and with
# carriage returns removed, and whether they are identical in either form. Exits 1 when one compiler fails and the
# other passes or when they differ in the codes and places they report.
set -uo pipefail
work="$RUNNER_TEMP/typescript-compilers"
renderer=PalworldRandomizer.DomRenderer
probes=CompilerProbe
differences=0
mkdir -p "$work"
cd "$renderer"

if [ ! -d node_modules ]; then
    npm ci --ignore-scripts --no-audit --no-fund
fi

echo "::group::Versions and resolution"
echo "Compiler of the build: $(node node_modules/typescript-7/bin/tsc --version)"
echo "TypeScript under the typescript key: $(node node_modules/typescript/bin/tsc --version)"
echo "The tsc that npm linked into node_modules/.bin: $(node_modules/.bin/tsc --version)"
echo "ESLint: $(node node_modules/eslint/bin/eslint.js --version)"
npm ls typescript typescript-7 typescript-eslint eslint @typescript-eslint/parser --all
node -e "
const { createRequire } = require('node:module');
const names = ['@typescript-eslint/parser', '@typescript-eslint/typescript-estree', '@typescript-eslint/type-utils'];
for (const name of names) {
    const from = createRequire(require.resolve(name));
    console.log(name + ' loads ' + from.resolve('typescript') + ', version ' + from('typescript').version);
}"
ls node_modules/@typescript
echo "Package of the compiler of the build: $(realpath node_modules/typescript-7/package.json), $(node -p \
    "const p = require('./node_modules/typescript-7/package.json'); p.name + '@' + p.version")"
native="$(node --input-type=module -e "
import { pathToFileURL } from 'node:url';
const { default: getExePath } = await import(pathToFileURL('node_modules/typescript-7/lib/getExePath.js').href);
console.log(getExePath());")"
echo "Executable that node_modules/typescript-7/bin/tsc starts: $native, $("$native" --version)"
echo "Library of the TypeScript 6 compiler: $(realpath node_modules/typescript/lib/tsc.js), $(node -p \
    "require('./node_modules/typescript/package.json').version")"
echo "::endgroup::"

# Prints the bytes of the first two lines of the file in the first argument, its counts of bytes, carriage returns and
# line feeds, and its SHA-256 sums as written and with carriage returns removed, under the label in the second.
describe_bytes() {
    echo "$2: $(wc -c < "$1") bytes, $(tr -cd '\r' < "$1" | wc -c) carriage returns, $(tr -cd '\n' < "$1" | wc -c)" \
        "line feeds"
    echo "$2 as written: $(sha256sum < "$1" | cut -d ' ' -f 1)"
    echo "$2 without carriage returns: $(tr -d '\r' < "$1" | sha256sum | cut -d ' ' -f 1)"
    head -n 2 "$1" | od -A d -c | head -n 12
}

# Runs both compilers and the lint rules on the renderer's files as they are now, under the name in the first argument.
compare() {
    local name="$1" status6 status7
    node node_modules/typescript/bin/tsc -p tsconfig.json --noEmit --pretty false > "$work/$name.6.txt"
    status6=$?
    node node_modules/typescript-7/bin/tsc -p tsconfig.json --noEmit --pretty false > "$work/$name.7.txt"
    status7=$?
    echo "::group::$name: TypeScript 6 exited $status6"
    cat "$work/$name.6.txt"
    echo "::endgroup::"
    echo "::group::$name: TypeScript 7 exited $status7"
    cat "$work/$name.7.txt"
    echo "::endgroup::"
    grep -oE '^[^(]+\([0-9]+,[0-9]+\): error TS[0-9]+' "$work/$name.6.txt" | sort > "$work/$name.6.codes"
    grep -oE '^[^(]+\([0-9]+,[0-9]+\): error TS[0-9]+' "$work/$name.7.txt" | sort > "$work/$name.7.codes"
    echo "::group::$name: differences in full text, TypeScript 6 first"
    diff "$work/$name.6.txt" "$work/$name.7.txt"
    echo "::endgroup::"
    echo "::group::$name: bytes of both outputs, TypeScript 6 exited $status6 and TypeScript 7 exited $status7"
    describe_bytes "$work/$name.6.txt" "TypeScript 6"
    describe_bytes "$work/$name.7.txt" "TypeScript 7"

    if cmp -s "$work/$name.6.txt" "$work/$name.7.txt"; then
        echo "$name: the outputs are identical as written."
    else
        echo "$name: the outputs differ as written."
    fi

    if cmp -s <(tr -d '\r' < "$work/$name.6.txt") <(tr -d '\r' < "$work/$name.7.txt"); then
        echo "$name: the outputs are identical without carriage returns."
    else
        echo "$name: the outputs differ without carriage returns:"
        diff <(tr -d '\r' < "$work/$name.6.txt") <(tr -d '\r' < "$work/$name.7.txt")
    fi

    echo "::endgroup::"

    if [ $((status6 == 0)) -ne $((status7 == 0)) ] || ! diff "$work/$name.6.codes" "$work/$name.7.codes"; then
        echo "::error::$name: one of TypeScript 6 and 7 passes, or they differ in the codes and places they report"
        differences=$((differences + 1))
    fi

    echo "::group::$name: lint with typescript-eslint"
    node node_modules/eslint/bin/eslint.js --max-warnings 0 --format visualstudio .
    echo "ESLint exited $?"
    echo "::endgroup::"
}

compare "Renderer files"
mkdir -p "$probes"
printf 'export const count: number = "one";' > "$probes/Assignment.ts"
printf 'const values: string[] = [];\nexport const first: string = values[0];' > "$probes/IndexedAccess.ts"
printf 'interface Options {\n    name?: string;\n}\nexport const options: Options = { name: undefined };' \
    > "$probes/OptionalProperty.ts"
printf 'export function twice(value) {\n    return value * 2;\n}' > "$probes/ImplicitAny.ts"
printf 'export function size(text: string | null): number {\n    return text.length;\n}' > "$probes/NullCheck.ts"
printf 'import { missing } from "./Absent.ts";\nexport const used = missing;' > "$probes/MissingImport.ts"
compare "Type faults"
rm -rf "$probes"
mkdir -p "$probes"
printf 'export const broken = ;' > "$probes/Syntax.ts"
compare "Syntax fault"
rm -rf "$probes"
mkdir -p "$probes"
printf 'export function first(values: readonly string[]): string {\n    return values[0]!;\n}' > "$probes/Assertion.ts"
printf 'export function total(values: readonly number[]): number {\n' > "$probes/Variables.ts"
printf '    let sum = values.length;\n' >> "$probes/Variables.ts"
printf '    var copy = sum;\n' >> "$probes/Variables.ts"
printf '    return copy;\n}' >> "$probes/Variables.ts"
printf 'export const padded = 1;   ' > "$probes/TrailingSpace.ts"
printf 'export function indented(): number {\n\treturn 1;\n}' > "$probes/Tab.ts"
compare "Lint-only faults"
rm -rf "$probes"
echo "$differences inputs on which TypeScript 6 and 7 differ."

if [ "$differences" -gt 0 ]; then
    exit 1
fi
