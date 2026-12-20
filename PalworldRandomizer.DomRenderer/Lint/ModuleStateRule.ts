import type { Rule } from "eslint";
import ts from "typescript";
import { IsAmbient, ProgramOf, ReportAt, SourceFileOf, VisitAll } from "./TypedRules.ts";

/** How deep the rule looks into the types of properties for a part that can change. */
const _searchDepth = 4;

/** The collections of the standard library that can change, by the name of their type. */
const _mutableCollections: ReadonlySet<string> = new Set(["Array", "Map", "Set", "WeakMap", "WeakSet"]);

/** The read-only views of the collections of the standard library, by the name of their type. */
const _readonlyCollections: ReadonlySet<string> = new Set(["ReadonlyArray", "ReadonlyMap", "ReadonlySet"]);

/** Whether the property can be written: a field without readonly, or an accessor with a setter. */
function IsWritable(property: ts.Symbol): boolean {
    if ((property.flags & ts.SymbolFlags.Method) !== 0) {
        return false;
    }

    if ((property.flags & ts.SymbolFlags.Accessor) !== 0) {
        return (property.flags & ts.SymbolFlags.SetAccessor) !== 0;
    }

    return !(property.declarations ?? []).some(declaration =>
        (ts.getCombinedModifierFlags(declaration) & ts.ModifierFlags.Readonly) !== 0);
}

/** Whether a value of the type can change: a changeable collection, an object with a writable part or such an item. */
function IsMutable(type: ts.Type, checker: ts.TypeChecker, depth: number): boolean {
    if (depth > _searchDepth || (type.flags & ts.TypeFlags.Object) === 0) {
        return type.isUnionOrIntersection() && type.types.some(part => IsMutable(part, checker, depth));
    }

    if (checker.isTupleType(type)) {
        const tuple = type as ts.TupleTypeReference;
        const parts = checker.getTypeArguments(tuple);
        return !tuple.target.readonly || parts.some(part => IsMutable(part, checker, depth + 1));
    }

    const name = type.getSymbol()?.getName() ?? "";

    if (_mutableCollections.has(name)) {
        return true;
    }

    if (_readonlyCollections.has(name)) {
        return checker.getTypeArguments(type as ts.TypeReference).some(part => IsMutable(part, checker, depth + 1));
    }

    const readonlyAlias = type.aliasSymbol?.getName() === "Readonly";
    const writableIndex = checker.getIndexInfosOfType(type).some(info => !info.isReadonly);
    return writableIndex || checker.getPropertiesOfType(type).some(property =>
        (!readonlyAlias && IsWritable(property)) || IsMutable(checker.getTypeOfSymbol(property), checker, depth + 1));
}

/** Whether the initializer is an assertion as const, also in parentheses or a satisfies check, so deeply read-only. */
function IsConstAssertion(initializer: ts.Expression | undefined): boolean {
    if (initializer === undefined) {
        return false;
    }

    if (ts.isSatisfiesExpression(initializer) || ts.isParenthesizedExpression(initializer)) {
        return IsConstAssertion(initializer.expression);
    }

    return ts.isAsExpression(initializer) && ts.isConstTypeReference(initializer.type);
}

/** Whether the initializer is a regular expression literal without the flags g and y, so no method uses lastIndex. */
function IsFixedPattern(initializer: ts.Expression | undefined): boolean {
    return initializer !== undefined && ts.isRegularExpressionLiteral(initializer)
        && !/[gy]/.test(initializer.text.slice(initializer.text.lastIndexOf("/") + 1));
}

/** Whether the value of the initializer, of the type at the name, can change. */
function HoldsState(name: ts.Node, initializer: ts.Expression | undefined, checker: ts.TypeChecker): boolean {
    return !IsConstAssertion(initializer) && !IsFixedPattern(initializer)
        && IsMutable(checker.getTypeAtLocation(name), checker, 0);
}

/** Reports each variable of the module statement that is reassignable or holds a value that can change. */
function CheckModuleVariables(context: Rule.RuleContext, statement: ts.VariableStatement,
    checker: ts.TypeChecker): void {
    const constant = (statement.declarationList.flags & ts.NodeFlags.Const) !== 0;

    for (const variable of statement.declarationList.declarations) {
        if (!constant) {
            ReportAt(context, variable.name, "A module variable must not be reassignable. Declare it const, or keep "
                + "the state in an object that is handed to the code that needs it.");
        } else if (HoldsState(variable.name, variable.initializer, checker)) {
            ReportAt(context, variable.name, "A module constant must not hold a value that can change. Give it a "
                + "read-only type, or keep the state in an object that is handed to the code that needs it.");
        }
    }
}

/** Reports the static property when it is writable or holds a value that can change. */
function CheckStaticProperty(context: Rule.RuleContext, property: ts.PropertyDeclaration,
    checker: ts.TypeChecker): void {
    const flags = ts.getCombinedModifierFlags(property);

    if ((flags & ts.ModifierFlags.Static) === 0) {
        return;
    }

    if ((flags & ts.ModifierFlags.Readonly) === 0 || HoldsState(property.name, property.initializer, checker)) {
        ReportAt(context, property.name, "A static property must be readonly and hold a value that cannot change. "
            + "Keep the state in an object that is handed to the code that needs it.");
    }
}

/** Reports module variables and static properties that keep state outside an object that is handed in. */
function CheckState(context: Rule.RuleContext): void {
    const program = ProgramOf(context);
    const checker = program.getTypeChecker();
    const file = SourceFileOf(context, program);

    for (const statement of file.statements.filter(ts.isVariableStatement)) {
        if (!IsAmbient(statement)) {
            CheckModuleVariables(context, statement, checker);
        }
    }

    VisitAll(file, node => {
        if (ts.isPropertyDeclaration(node) && !IsAmbient(node)) {
            CheckStaticProperty(context, node, checker);
        }
    });
}

/** Creates the rule that fails on state kept in module variables or static properties. */
export function CreateModuleStateRule(): Rule.RuleModule {
    return {
        meta: { type: "problem", schema: [] },
        create: context => ({
            Program: () => {
                CheckState(context);
            },
        }),
    };
}