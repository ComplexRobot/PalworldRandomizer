import type { Rule } from "eslint";
import Functional from "eslint-plugin-functional";
import ts from "typescript";
import { RunRule } from "./RuleRunner.ts";
import { HasModifier, IsAmbient, KeepAtTsNode } from "./TypedRules.ts";

/** The options of prefer-immutable-types of eslint-plugin-functional, as its rule module types them. */
type ImmutableTypesOptions = NonNullable<(typeof Functional.rules)["prefer-immutable-types"]["defaultOptions"]>;

/**
 * The options that make prefer-immutable-types fail a variable outside a function and a property of a class whose
 * value can change at any depth, and a property without readonly, and check nothing else.
 */
function ImmutableTypesOptionsOf(): ImmutableTypesOptions {
    return [{
        enforcement: "None",
        ignoreClasses: false,
        ignoreInferredTypes: false,
        parameters: false,
        returnTypes: false,
        variables: { enforcement: "ReadonlyDeep", ignoreInFunctions: true },
    }];
}

/** Whether the initializer is a regular expression literal without the flags g and y, so no method uses lastIndex. */
function IsFixedPattern(initializer: ts.Expression | undefined): boolean {
    return initializer !== undefined && ts.isRegularExpressionLiteral(initializer)
        && !/[gy]/.test(initializer.text.slice(initializer.text.lastIndexOf("/") + 1));
}

/**
 * Whether a report of prefer-immutable-types at the node is about state: a module variable or a static property that
 * is not ambient and does not hold a regular expression without the flags g and y. Instance properties are state of
 * an object, which the rule allows.
 */
function IsState(node: ts.Node): boolean {
    if (ts.isPropertyDeclaration(node)) {
        return HasModifier(node, ts.SyntaxKind.StaticKeyword) && !IsAmbient(node) && !IsFixedPattern(node.initializer);
    }

    const declaration = node.parent;
    return !IsAmbient(node) && !(ts.isVariableDeclaration(declaration) && IsFixedPattern(declaration.initializer));
}

/**
 * Creates the rule that fails on state kept in module variables or static properties: it runs prefer-immutable-types
 * of eslint-plugin-functional and keeps its reports about such state.
 */
export function CreateModuleStateRule(): Rule.RuleModule {
    const rule = Functional.rules["prefer-immutable-types"];
    return {
        meta: { ...rule.meta, schema: [], defaultOptions: [] },

        /** Runs prefer-immutable-types and keeps its reports about state. */
        create(context) {
            return RunRule(rule, context, ImmutableTypesOptionsOf(), KeepAtTsNode(context, IsState));
        },
    };
}