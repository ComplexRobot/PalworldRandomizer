# Every step's run: value in .github/workflows/tests.yml, in every job, holds exactly one line
# of script. Reads the file into the node tree of Ruby's standard YAML library (Psych), follows
# each alias to the node its anchor last named before it, and applies merge keys (<<): a key
# written in the mapping wins over a merged one, and an earlier merged mapping wins over a later
# one. A run: value's line count is the larger of two counts: the non-blank lines of its parsed
# value, and the source lines it spans that hold more than quote marks (for | and >, the
# non-blank lines after the header). So a folded value written over two lines and a
# double-quoted value with an escaped line break both count two, a block scalar with one line
# of script counts one, and an empty value counts zero. Prints the number of run: steps checked
# per job and each step with another count; fails on any such step, on zero run: steps, and on
# a file it cannot read or whose jobs and steps are not mappings and sequences.
require "yaml"

PATH = ".github/workflows/tests.yml"

class CheckError < StandardError
end

def fail_at(node, message)
    raise CheckError, "line #{node.start_line + 1}: #{message}"
end

# Maps each alias node to the node its anchor names, walking the tree in document order.
def alias_targets(node, anchors = {}, targets = {})
    if node.is_a?(Psych::Nodes::Alias)
        fail_at(node, "alias *#{node.anchor} has no anchor") unless anchors.key?(node.anchor)
        targets[node] = anchors[node.anchor]
        return targets
    end
    anchors[node.anchor] = node if node.respond_to?(:anchor) && node.anchor
    (node.children || []).each { |child| alias_targets(child, anchors, targets) }
    targets
end

def resolve(node, targets)
    node.is_a?(Psych::Nodes::Alias) ? targets.fetch(node) : node
end

def merge_key?(key)
    key.value == "<<" && key.plain && key.tag.nil?
end

# The mapping's keys and value nodes after merge keys are applied.
def pairs(node, targets, open = [])
    node = resolve(node, targets)
    fail_at(node, "expected a mapping") unless node.is_a?(Psych::Nodes::Mapping)
    fail_at(node, "a merge key that merges a mapping into itself") if open.include?(node)
    written = {}
    merged = {}
    node.children.each_slice(2) do |key, value|
        key = resolve(key, targets)
        fail_at(key, "a key that is not a scalar") unless key.is_a?(Psych::Nodes::Scalar)
        unless merge_key?(key)
            written[key.value] = value
            next
        end
        value = resolve(value, targets)
        sources = value.is_a?(Psych::Nodes::Sequence) ? value.children : [value]
        sources.reverse_each { |source| merged.merge!(pairs(source, targets, open + [node])) }
    end
    merged.merge(written)
end

def source_lines(lines, node)
    span = lines[node.start_line..node.end_line].dup
    span[-1] = span[-1][0...node.end_column] if node.end_line < lines.length
    span[0] = span[0][node.start_column..] || ""
    if [Psych::Nodes::Scalar::LITERAL, Psych::Nodes::Scalar::FOLDED].include?(node.style)
        return span.drop(1).count { |line| !line.strip.empty? }
    end
    span.count { |line| !line.delete("\"' \t").strip.empty? }
end

def script_lines(lines, node)
    parsed = node.value.split("\n").count { |line| !line.strip.empty? }
    [parsed, source_lines(lines, node)].max
end

def check_jobs(text)
    raise CheckError, "the file is not valid UTF-8" unless text.valid_encoding?
    documents = Psych.parse_stream(text).children
    raise CheckError, "#{documents.length} YAML documents, not one" unless documents.length == 1
    root = documents[0].root
    targets = alias_targets(root)
    jobs = pairs(root, targets)["jobs"]
    raise CheckError, "no top-level jobs: key" if jobs.nil?
    lines = text.split("\n", -1)
    pairs(jobs, targets).to_h do |job, job_node|
        steps = pairs(job_node, targets)["steps"]
        next [job, []] if steps.nil?
        steps = resolve(steps, targets)
        fail_at(steps, "steps that are not a sequence") unless steps.is_a?(Psych::Nodes::Sequence)
        checked = steps.children.filter_map do |step|
            keys = pairs(step, targets)
            next nil unless keys.key?("run")
            run = resolve(keys["run"], targets)
            fail_at(run, "a run: value that is not a scalar") unless run.is_a?(Psych::Nodes::Scalar)
            name = keys["name"] && resolve(keys["name"], targets)
            if name.is_a?(Psych::Nodes::Scalar) && !name.value.empty?
                name = name.value
            else
                name = "step at line #{resolve(step, targets).start_line + 1}"
            end
            [name, run.start_line + 1, script_lines(lines, run)]
        end
        [job, checked]
    end
end

begin
    jobs = check_jobs(File.read(PATH, encoding: "UTF-8"))
rescue CheckError, Psych::Exception, SystemCallError, IOError => error
    puts "::error::Cannot read #{PATH}: #{error.message}"
    exit 1
end
offenders = []
jobs.each do |job, steps|
    puts "#{job}: #{steps.length} run: steps checked"
    steps.each do |name, number, count|
        offenders << "#{job} / #{name} (line #{number}): #{count} lines of script" if count != 1
    end
end
total = jobs.values.sum(&:length)
if total.zero?
    puts "::error::No run: step found in #{PATH}"
    exit 1
end
unless offenders.empty?
    puts "::error::#{offenders.length} run: steps in #{PATH} do not hold exactly one line of script"
    puts offenders
    puts "Move each script into its own file in .github/checks/ and run that file in one line."
    exit 1
end
puts "Each of the #{total} run: steps holds one line of script."
