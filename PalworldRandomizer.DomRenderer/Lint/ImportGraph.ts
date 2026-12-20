import ts from "typescript";
import { VisitAll } from "./TypedRules.ts";

/** An import of one module by another, through an import or export declaration, an import type or a dynamic import. */
interface IImport {
    /** The node that names the imported module. */
    readonly Node: ts.Node;

    /** The imported module. */
    readonly Target: ts.SourceFile;

    /** The names of the exports of the imported module that the import uses, or null when it may use any of them. */
    readonly Names: ReadonlySet<string> | null;
}

/** The module that the module specifier names, when the program holds it as a source file. */
function TargetOf(specifier: ts.Node, checker: ts.TypeChecker): ts.SourceFile | null {
    const declaration = checker.getSymbolAtLocation(specifier)?.valueDeclaration;
    return declaration !== undefined && ts.isSourceFile(declaration) ? declaration : null;
}

/** The names of the exports that an import declaration uses, or null when it imports the whole module. */
function ImportedNames(declaration: ts.ImportDeclaration): ReadonlySet<string> | null {
    const clause = declaration.importClause;
    const bindings = clause?.namedBindings;

    if (bindings !== undefined && ts.isNamespaceImport(bindings)) {
        return null;
    }

    const named = bindings?.elements.map(element => (element.propertyName ?? element.name).text) ?? [];
    return new Set(clause?.name === undefined ? named : ["default", ...named]);
}

/** The names of the exports that an export declaration passes on, or null when it passes on the whole module. */
function ExportedNames(declaration: ts.ExportDeclaration): ReadonlySet<string> | null {
    const clause = declaration.exportClause;
    return clause === undefined || ts.isNamespaceExport(clause)
        ? null
        : new Set(clause.elements.map(element => (element.propertyName ?? element.name).text));
}

/** The import that the node makes, or null when it imports nothing. */
function ImportAt(node: ts.Node, checker: ts.TypeChecker): IImport | null {
    if (ts.isImportDeclaration(node) || (ts.isExportDeclaration(node) && node.moduleSpecifier !== undefined)) {
        const specifier = node.moduleSpecifier;
        const target = specifier === undefined ? null : TargetOf(specifier, checker);
        const names = ts.isImportDeclaration(node) ? ImportedNames(node) : ExportedNames(node);
        return target === null ? null : { Node: node, Target: target, Names: names };
    }

    const specifier = DynamicSpecifier(node);
    const target = specifier === undefined ? null : TargetOf(specifier, checker);
    return target === null ? null : { Node: node, Target: target, Names: null };
}

/** The module specifier of a dynamic import or an import type, or undefined for a node of another kind. */
function DynamicSpecifier(node: ts.Node): ts.Node | undefined {
    if (ts.isCallExpression(node) && node.expression.kind === ts.SyntaxKind.ImportKeyword) {
        return node.arguments[0];
    }

    return ts.isImportTypeNode(node) && ts.isLiteralTypeNode(node.argument) ? node.argument.literal : undefined;
}

/** The imports that the module makes of the modules in the set. */
function ImportsIn(file: ts.SourceFile, modules: ReadonlySet<ts.SourceFile>, checker: ts.TypeChecker): IImport[] {
    const imports: IImport[] = [];
    VisitAll(file, node => {
        const found = ImportAt(node, checker);

        if (found !== null && modules.has(found.Target)) {
            imports.push(found);
        }
    });
    return imports;
}

/** The imports between the TypeScript modules of a program, apart from declaration files and packages. */
export class ImportGraph {
    /** The imports that each module of the program makes. */
    private readonly _imports: ReadonlyMap<ts.SourceFile, readonly IImport[]>;

    /** Finds every import between the modules of the program. */
    public constructor(program: ts.Program) {
        const checker = program.getTypeChecker();
        const modules = new Set(program.getSourceFiles().filter(file => !file.isDeclarationFile
            && !program.isSourceFileFromExternalLibrary(file) && !program.isSourceFileDefaultLibrary(file)));
        this._imports = new Map([...modules].map(file => [file, ImportsIn(file, modules, checker)] as const));
    }

    /** The imports that the module makes. */
    public ImportsOf(file: ts.SourceFile): readonly IImport[] {
        return this._imports.get(file) ?? [];
    }

    /** The modules that the entry points import directly or through other modules, the entry points included. */
    public Reachable(entryPoints: readonly ts.SourceFile[]): ReadonlySet<ts.SourceFile> {
        const reached = new Set(entryPoints);

        for (const file of reached) {
            for (const found of this.ImportsOf(file)) {
                reached.add(found.Target);
            }
        }

        return reached;
    }

    /** The shortest chain of imports from one module to another, as the modules along it, or null when none exists. */
    public PathBetween(from: ts.SourceFile, to: ts.SourceFile): readonly ts.SourceFile[] | null {
        const previous = new Map<ts.SourceFile, ts.SourceFile | null>([[from, null]]);

        for (const file of previous.keys()) {
            if (file === to) {
                return this.Chain(previous, to);
            }

            for (const found of this.ImportsOf(file).filter(next => !previous.has(next.Target))) {
                previous.set(found.Target, file);
            }
        }

        return null;
    }

    /** The modules along the chain that ends at the module, by the module before each one. */
    private Chain(previous: ReadonlyMap<ts.SourceFile, ts.SourceFile | null>,
        last: ts.SourceFile): readonly ts.SourceFile[] {
        const chain = [last];

        for (let before = previous.get(last); before !== undefined && before !== null;
            before = previous.get(before)) {
            chain.unshift(before);
        }

        return chain;
    }
}