# Each run: value in .github/workflows/tests.yml holds one line of script, written on one line
# of the file or as a literal (|) block, so a folded (>) value fails. Reads the file with Ruby's
# YAML parser and follows aliases; GitHub Actions takes no merge keys (<<).
require "yaml"

PATH = ".github/workflows/tests.yml"

# Collects the scalar under every run key, in document order. An alias stands for the node its
# anchor last named before it.
def run_values(node, anchors = {}, runs = [])
    return runs if node.is_a?(Psych::Nodes::Alias)
    anchors[node.anchor] = node if node.respond_to?(:anchor) && node.anchor
    unless node.is_a?(Psych::Nodes::Mapping)
        node.children&.each { |child| run_values(child, anchors, runs) }
        return runs
    end
    target = ->(n) { n.is_a?(Psych::Nodes::Alias) ? anchors.fetch(n.anchor) : n }
    node.children.each_slice(2) do |key, value|
        run_values(key, anchors, runs)
        run_values(value, anchors, runs)
        key, value = target[key], target[value]
        next unless key.is_a?(Psych::Nodes::Scalar) && key.value == "run"
        runs << value if value.is_a?(Psych::Nodes::Scalar)
    end
    runs
end

runs = run_values(Psych.parse_stream(File.read(PATH, encoding: "UTF-8"), filename: PATH))
if runs.empty?
    puts "::error::No run: step found in #{PATH}"
    exit 1
end
offenders = runs.filter_map do |run|
    count = run.value.split("\n").count { |line| !line.strip.empty? }
    one_line = run.start_line == run.end_line || run.style == Psych::Nodes::Scalar::LITERAL
    next if count == 1 && one_line
    "::error::#{PATH} line #{run.start_line + 1}: #{count} lines of script"
end
unless offenders.empty?
    puts offenders
    puts "Move each script into its own file in .github/checks/ and run that file in one line."
end
puts "#{runs.length} run: values checked."
exit 1 unless offenders.empty?
