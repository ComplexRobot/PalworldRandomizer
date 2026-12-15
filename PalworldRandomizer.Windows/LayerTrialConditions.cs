using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Windows;

/// <summary>
/// Planted faults of the rule layers: one condition of each kind that reads the text of a text element.
/// </summary>
internal static class LayerTrialConditions {
    /// <summary>
    /// Counts with one condition of each kind on the text of <paramref name="element"/> and of
    /// <paramref name="elements"/>.
    /// </summary>
    public static int Count(TextElement element, IReadOnlyList<TextElement> elements) {
        int count = 0;

        if (element.Text.Length > 0) {
            count++;
        }

        count += element.Text.Length > 1 ? 1 : 0;

        switch (element.Text) {
            case "a":
                count++;
                break;
        }

        count += element.Text switch {
            "b" => 1,
            _ => 0,
        };

        while (element.Text.Length > count) {
            count++;
        }

        for (int index = 0; index < element.Text.Length; index++) {
            count++;
        }

        do {
            count++;
        } while (element.Text.Length > count + 100);

        bool matches = element.Text is "c";
        count += matches ? 1 : 0;
        count += elements.Count(item => item.Text.Length > 2);
        return count + elements.Sum(item => item.Text.Length > 3 ? 1 : 0);
    }
}