# Prints what each rule whose check has not landed still finds in the tracked C# files, and always passes.
# The pull request that lands a rule's check deletes the rule's name from the list below. The pull request
# that lands the last check deletes this file and its job in tests.yml.
rules="method-length nesting static-state catch-types type-cycles one-type-per-file single-letter-names"

for rule in $rules; do
    echo "== $rule"
    bash .github/checks/csharp_rules.sh "$rule" 2>&1 | sed 's/^::error:://'
done

exit 0
