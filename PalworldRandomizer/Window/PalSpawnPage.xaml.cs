using System.Runtime.ExceptionServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using Microsoft.Win32;
using PalworldRandomizer.Randomizer;
using PalworldRandomizer.Randomizer.PalSpawn;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Window;

/// <summary>
/// Code-behind of the Pal spawn editor: lists the spawn areas, shows the spawn groups of the selected area and handles
/// the menu, toolbar and context menu commands that edit them.
/// </summary>
public partial class PalSpawnPage : Grid {
    /// <summary>The page created last, set by the constructor. Other code reaches the area list through it.</summary>
    public static PalSpawnPage Instance { get; private set; } = null!;
    /// <summary>
    /// Window that hosts the page, assigned when the spawn editor window is created. <see cref="GetWindow"/> returns it
    /// while the page has no parent.
    /// </summary>
    public AppWindow ParentWindow { get; set; } = null!;
    /// <summary>
    /// Returns the page's parent as an <see cref="AppWindow"/>, or <see cref="ParentWindow"/> when the page has no
    /// parent.
    /// </summary>
    public AppWindow GetWindow() => ((AppWindow)Parent) ?? ParentWindow;
    /// <summary>
    /// Creates the page, stores it in <see cref="Instance"/>, runs <see cref="Window_Rendering"/> on every rendered
    /// frame and puts the page in the Tag of the spawn group list.
    /// </summary>
    public PalSpawnPage() {
        Instance = this;
        InitializeComponent();
        CompositionTarget.Rendering += Window_Rendering;
        spawnEntries.Tag = this;
    }

    /// <summary>
    /// Pushes the text of the focused text box, if any, to its binding source, so an edit still being typed is kept.
    /// </summary>
    private void UpdateSourceFocusedElement() {
        IInputElement focusedElement = FocusManager.GetFocusedElement(GetWindow());

        if (focusedElement is TextBox textBox) {
            textBox.GetBindingExpression(TextBox.TextProperty)?.UpdateSource();
        }
    }

    /// <summary>
    /// Shows a save dialog and, unless it is cancelled, saves the areas marked as modified to the chosen file with
    /// <see cref="FileModify.SavePalSchema"/>. Shows an error box instead when no area is marked.
    /// </summary>
    public void SavePalSchema() {
        List<AreaData> modifiedAreas = ((List<AreaData>)areaList.ItemsSource).FindAll(x => x.Modified);

        if (modifiedAreas.Count == 0) {
            MessageBox.Show(GetWindow(), "Error: No spawn group changes detected.", "Failed To Save PalSchema",
                MessageBoxButton.OK, MessageBoxImage.Error);
            return;
        }

        SaveFileDialog saveDialog = new()
        {
            FileName = $"PalworldSpawns-PalSchema-{DateTime.Now:MM-dd-yy-HH-mm-ss}",
            DefaultExt = ".zip",
            Filter = "ZIP Archive|*.zip"
        };

        if (saveDialog.ShowDialog() == true) {
            FileModify.SavePalSchema(modifiedAreas, MainPage.Instance.ReadFormData(), saveDialog.FileName);
        }
    }

    /// <summary>Backs up the area list with <see cref="Randomize.SaveBackup"/>.</summary>
    public void SaveBackup() => Randomize.SaveBackup((List<AreaData>)areaList.ItemsSource);

    /// <summary>
    /// Save PalSchema menu item: pushes the focused text box to its source, then calls <see cref="SavePalSchema"/>.
    /// </summary>
    private void SavePalSchema_Click(object sender, RoutedEventArgs e) {
        UpdateSourceFocusedElement();
        SavePalSchema();
    }

    /// <summary>
    /// Load PalSchema menu item: loads a PalSchema with <see cref="LoadPalSchema"/> and reports success or the error.
    /// A cancelled load shows nothing.
    /// </summary>
    private void LoadPalSchema_Click(object sender, RoutedEventArgs e) {
        string? status = LoadPalSchema();

        if (status == null) {
            MessageBox.Show(GetWindow(), "Successfully loaded PalSchema.", "PalSchema Loaded",
                MessageBoxButton.OK, MessageBoxImage.None);
        } else if (status != "Cancel") {
            MessageBox.Show(GetWindow(), "Error: " + status, "Failed To Load PalSchema",
                MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }

    /// <summary>
    /// Shows an open dialog for a PalSchema ZIP or JSON file, reads it with <see cref="FileModify.LoadPalSchema"/>,
    /// calls <see cref="SaveBackup"/>, and replaces the area list with the areas read.
    /// </summary>
    /// <returns>
    /// <see langword="null"/> on success, "Cancel" if no file was chosen, or the message of any error.
    /// </returns>
    private string? LoadPalSchema() {
        OpenFileDialog openDialog = new()
        {
            DefaultExt = ".zip",
            Filter = "Zip Archive|*.zip|JSON file|*.json|All files|*.*"
        };

        if (openDialog.ShowDialog() != true || openDialog.FileName.Length == 0) {
            return "Cancel";
        }

        try {
            List<AreaData> loadedAreas = FileModify.LoadPalSchema(openDialog.FileName);
            SaveBackup();
            areaList.ItemsSource = loadedAreas;
            Randomize.AreaListChanged = true;
        } catch (Exception e) {
            return e.Message;
        }

        return null;
    }

    /// <summary>
    /// Revert menu item: after confirmation, backs up the current spawns, replaces the area list with a fresh copy of
    /// the vanilla areas and marks the area list changed.
    /// </summary>
    private void Reset_Click(object sender, RoutedEventArgs e) {
        if (MessageBox.Show(GetWindow(), "Are you sure you want to revert back to vanilla spawns?", "Revert All Spawns",
            MessageBoxButton.OKCancel, MessageBoxImage.Warning)
            == MessageBoxResult.OK) {
            SaveBackup();
            areaList.ItemsSource = Data.AreaDataCopy();
            Randomize.AreaListChanged = true;
        }
    }

    /// <summary>
    /// Save CSV menu item: pushes the focused text box to its source, shows a save dialog and, unless it is cancelled,
    /// saves all areas to the chosen file with <see cref="FileModify.SaveCSV"/>.
    /// </summary>
    private void SaveCsv_Click(object sender, RoutedEventArgs e) {
        UpdateSourceFocusedElement();
        SaveFileDialog saveDialog = new()
        {
            FileName = $"PalworldSpawns-{DateTime.Now:MM-dd-yy-HH-mm-ss}",
            DefaultExt = ".csv",
            Filter = "Comma-separated values|*.csv|All files|*.*"
        };

        if (saveDialog.ShowDialog() == true) {
            FileModify.SaveCSV((List<AreaData>)areaList.ItemsSource, saveDialog.FileName);
        }
    }

    /// <summary>
    /// Shows an open dialog for a CSV file, calls <see cref="SaveBackup"/>, and replaces the area list with the areas
    /// read by <see cref="FileModify.ConvertCSV"/>.
    /// </summary>
    /// <returns>
    /// <see langword="null"/> on success, "Cancel" if no file was chosen, or the error message if the file could not be
    /// converted. An error reading the file is rethrown instead.
    /// </returns>
    private string? LoadCSV() {
        OpenFileDialog openDialog = new()
        {
            DefaultExt = ".csv",
            Filter = "Comma-separated values|*.csv|All files|*.*"
        };

        if (openDialog.ShowDialog() == true && openDialog.FileName != string.Empty) {
            try {
                SaveBackup();
                areaList.ItemsSource = FileModify.ConvertCSV(openDialog.FileName);
                Randomize.AreaListChanged = true;
            } catch (Exception e) {
                if (e.Source == "FileIO") {
                    ExceptionDispatchInfo.Capture(e).Throw();
                }

                return e.Message;
            }
        } else {
            return "Cancel";
        }

        return null;
    }

    /// <summary>
    /// Load CSV menu item: loads the areas from a CSV file with <see cref="LoadCSV"/> and reports success or the
    /// error. A cancelled load shows nothing.
    /// </summary>
    private void LoadCsv_Click(object sender, RoutedEventArgs e) {
        string? status = LoadCSV();

        if (status == null) {
            MessageBox.Show(GetWindow(), "Successfully loaded CSV file.", "CSV Loaded",
                MessageBoxButton.OK, MessageBoxImage.None);
        } else if (status != "Cancel") {
            MessageBox.Show(GetWindow(), "Error: Invalid or corrupt CSV file.\n\n" + status, "Failed To Load CSV",
                MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }

    /// <summary>
    /// True while the spawn groups of the selected area are still being added to its view over several frames.
    /// </summary>
    private bool loadingEntries = false;
    /// <summary>Number of spawns in the groups added to the view so far during the current load.</summary>
    private int addedSpawns = 0;
    /// <summary>
    /// Number of the current frame of the load, starting at 1. Each frame adds groups until <see cref="addedSpawns"/>
    /// reaches <see cref="SpawnLoadSpeed"/> times this value.
    /// </summary>
    private int spawnAddLoops = 1;
    /// <summary>
    /// Average number of spawns added to the view per rendered frame while the groups of an area load. Groups are added
    /// whole, so a frame can add more.
    /// </summary>
    public static float SpawnLoadSpeed { get; set; } = 1.5f;
    /// <summary>
    /// On selecting an area, empties its shown groups and starts loading them frame by frame. The area left behind
    /// loses its modified mark when its spawns turn out to equal the vanilla ones.
    /// </summary>
    private void AreaList_SelectionChanged(object sender, SelectionChangedEventArgs e) {
        if (e.AddedItems.Count > 0) {
            var area = (AreaData) e.AddedItems[0]!;
            area.EntriesToShow = 0;
            loadingEntries = true;
            addedSpawns = 0;
            spawnAddLoops = 1;
            area.VirtualCapacity = area.Count;
        }

        if (e.RemovedItems.Count > 0 && ((AreaData)e.RemovedItems[0]!).Modified == true) {
            Data.AreaForEachIfDiff([(AreaData)e.RemovedItems[0]!], null,
                area => { area.Modified = false; areaList.Items.Refresh(); });
        }
    }

    /// <summary>
    /// Runs on every rendered frame. While a load is going, adds whole groups of the selected area to its view until
    /// <see cref="addedSpawns"/> reaches <see cref="SpawnLoadSpeed"/> times <see cref="spawnAddLoops"/>. Ends the load
    /// when every group is shown or no area is selected.
    /// </summary>
    private void Window_Rendering(object? sender, EventArgs e) {
        if (loadingEntries) {
            var area = (AreaData) areaList.SelectedItem;

            if (area != null && area.EntriesToShow < area.Count) {
                int countToAdd = 0;

                while (addedSpawns < SpawnLoadSpeed * spawnAddLoops && area.EntriesToShow + countToAdd < area.Count) {
                    addedSpawns += area.SpawnEntries[area.EntriesToShow + countToAdd++].SpawnList.Count;
                }

                area.EntriesToShow += countToAdd;
                ++spawnAddLoops;
            } else {
                loadingEntries = false;
            }
        }
    }

    /// <summary>Forwards to <see cref="SharedWindow.PositiveIntSize9_PreviewTextInput"/>.</summary>
    private void PositiveIntSize9_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize9_PreviewTextInput(sender, e);
    /// <summary>Forwards to <see cref="SharedWindow.PositiveIntSize9_Pasting"/>.</summary>
    private void PositiveIntSize9_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize9_Pasting(sender, e);
    /// <summary>Forwards to <see cref="SharedWindow.NonNegIntSize9_PreviewTextInput"/>.</summary>
    private void NonNegIntSize9_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize9_PreviewTextInput(sender, e);
    /// <summary>Forwards to <see cref="SharedWindow.NonNegIntSize9_Pasting"/>.</summary>
    private void NonNegIntSize9_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize9_Pasting(sender, e);

    /// <summary>
    /// Swaps the Pal name text box for the editable combo box that is the third child of the same grid, focuses the
    /// combo box's text field and opens its drop-down. When the combo box template is applied by this call, the text
    /// field also gets a handler that swaps back when it loses focus.
    /// </summary>
    private void NameTextBox_GotFocus(object sender, RoutedEventArgs e) {
        var textBox = (TextBox) sender;
        textBox.Visibility = Visibility.Collapsed;
        var comboBox = (ComboBox) ((Grid) textBox.Parent).Children[2];
        comboBox.Visibility = Visibility.Visible;
        bool templateApplied = comboBox.ApplyTemplate();
        var newTextBox = (TextBox) comboBox.Template.FindName("PART_EditableTextBox", comboBox);

        if (templateApplied) {
            newTextBox.LostFocus += (sender, e) => {
                comboBox.Visibility = Visibility.Collapsed;
                textBox.Visibility = Visibility.Visible;
            };
        }

        newTextBox.Focus();
        comboBox.IsDropDownOpen = true;
    }

    /// <summary>
    /// After a pick in the Pal name combo box, refreshes the name text box and icon of the same grid from their
    /// bindings and marks the selected area modified.
    /// </summary>
    private void ComboBox_SelectionChanged(object sender, SelectionChangedEventArgs e) {
        var comboBox = (ComboBox) sender;
        var image = (Image) ((Grid) comboBox.Parent).Children[0];
        var textBox = (TextBox) ((Grid) comboBox.Parent).Children[1];
        textBox.GetBindingExpression(TextBox.TextProperty)?.UpdateTarget();
        image.GetBindingExpression(Image.SourceProperty)?.UpdateTarget();
        AreaProperty_SourceUpdated(this, e);
    }

    /// <summary>
    /// When the Pal name combo box closes its drop-down while its text field has focus, clears the focus.
    /// </summary>
    private void ComboBox_DropDownClosed(object sender, EventArgs e) {
        var comboBox = (ComboBox) sender;
        var newTextBox = (TextBox) comboBox.Template.FindName("PART_EditableTextBox", comboBox);

        if (newTextBox?.IsFocused == true) {
            FocusManager.SetFocusedElement(GetWindow(), null);
            Keyboard.ClearFocus();
        }
    }

    /// <summary>
    /// Raises the <see cref="SpawnData.IsBoss"/> change notification on the spawn bound to the Boss menu item.
    /// </summary>
    private void Boss_CheckChanged(object sender, RoutedEventArgs e)
        => ((SpawnData?)((MenuItem)sender).GetBindingExpression(MenuItem.IsCheckedProperty)?.DataItem)
            ?.NotifyPropertyChanged(nameof(SpawnData.IsBoss));

    /// <summary>
    /// Marks the selected area as modified, refreshing the area list to show it, and flags the area list as changed.
    /// </summary>
    private void AreaProperty_SourceUpdated(object sender, EventArgs e) {
        if (areaList.SelectedItem != null) {
            if (((AreaData)areaList.SelectedItem).Modified == false) {
                ((AreaData)areaList.SelectedItem).Modified = true;
                areaList.Items.Refresh();
            }

            Randomize.AreaListChanged = true;
        }
    }

    // TODO: Change to object-oriented design? Very unreadable with this functional design
    /// <summary>
    /// Runs one edit command. Reads the item index from the Tag of the sender's parent (0 when unset), gets the list
    /// from <paramref name="spawnListFunc"/> and the edited item from <paramref name="valueFunc"/>. When
    /// <paramref name="condition"/> is null or true, runs <paramref name="action"/> and then
    /// <paramref name="completionAction"/>.
    /// </summary>
    /// <returns>Whether the action ran.</returns>
    private bool CollectionAction<T>(object sender,
        Func<object, List<SpawnData>> spawnListFunc,
        Func<List<SpawnData>, AreaData, int, T> valueFunc,
        Action<int, T, List<SpawnData>, AreaData> completionAction,
        Func<int, T, List<SpawnData>, AreaData, bool>? condition,
        Action<int, T, List<SpawnData>, AreaData> action) {
        int index = (int) (((FrameworkElement) ((FrameworkElement) sender).Parent).Tag ?? 0);
        List<SpawnData> spawnList = spawnListFunc(sender);
        var areaData = (AreaData) areaList.SelectedItem;
        T valueData = valueFunc(spawnList, areaData, index);

        if (condition == null || condition(index, valueData, spawnList, areaData)) {
            action(index, valueData, spawnList, areaData);
            completionAction(index, valueData, spawnList, areaData);
            return true;
        }

        return false;
    }

    /// <summary>
    /// Runs an edit command on one Pal, given the Pal list the sender belongs to and the Pal at the sender's index.
    /// After the action, refreshes the list and marks the area modified when <paramref name="refresh"/> is true.
    /// </summary>
    /// <returns>Whether the action ran.</returns>
    private bool PalAction(object sender, EventArgs e,
        Func<int, SpawnData, List<SpawnData>, bool>? condition,
        Action<int, SpawnData, List<SpawnData>> action, bool refresh = true) {
        ItemsControl itemsControl = GetPalItemsControl(sender);
        return CollectionAction(sender, (sender) => (List<SpawnData>)itemsControl.ItemsSource,
            (spawnList, areaData, index) => spawnList[index],
            (index, spawnData, spawnList, areaData) => {
                if (refresh) {
                    itemsControl.Items.Refresh();
                    AreaProperty_SourceUpdated(sender, e);
                }
            },
            (index, spawnData, spawnList, areaData) => condition == null || condition(index, spawnData, spawnList),
            (index, spawnData, spawnList, areaData) => action(index, spawnData, spawnList));
    }

    /// <summary>Runs an edit command on one Pal with no condition, as the overload with a condition does.</summary>
    private void PalAction(object sender, EventArgs e, Action<int, SpawnData, List<SpawnData>> action,
        bool refresh = true) => PalAction(sender, e, null, action, refresh);

    /// <summary>
    /// Finds the Pal list for a command sender. From a context menu it is the Tag of the menu's placement target;
    /// otherwise it is the Tag of the sender's grandparent.
    /// </summary>
    private static ItemsControl GetPalItemsControl(object sender)
        => (((FrameworkElement)sender).Parent is ContextMenu) ?
            (ItemsControl)((FrameworkElement)((ContextMenu)((FrameworkElement)sender).Parent).PlacementTarget).Tag
            : (ItemsControl)((FrameworkElement)((FrameworkElement)((FrameworkElement)sender).Parent).Parent).Tag;

    /// <summary>
    /// Finds the Pal list of a spawn group for a command sender: the second child of the group's panel, reached through
    /// the context menu's placement target or through the sender's ancestors.
    /// </summary>
    private static ItemsControl GetGroupPalItemsControl(object sender)
        => (((FrameworkElement)sender).Parent is ContextMenu) ?
            (ItemsControl)((Panel)((Decorator)((ContextMenu)((FrameworkElement)sender).Parent).PlacementTarget).Child)
                .Children[1]
            : (ItemsControl)((Panel)((FrameworkElement)((FrameworkElement)((FrameworkElement)sender).Parent).Parent)
                .Parent).Children[1];

    /// <summary>
    /// Runs an edit command on one spawn group, given the selected area and the group at the sender's index. After the
    /// action, refreshes the group's Pal list when <paramref name="refresh"/> is true and marks the area modified when
    /// <paramref name="changed"/> is true.
    /// </summary>
    /// <returns>Whether the action ran.</returns>
    private bool GroupAction(object sender, EventArgs e,
        Func<int, SpawnEntry, List<SpawnData>, AreaData, bool>? condition,
        Action<int, SpawnEntry, List<SpawnData>, AreaData> action, bool refresh = false, bool changed = true) {
        ItemsControl itemsControl = GetGroupPalItemsControl(sender);
        return CollectionAction(sender, (sender) => (List<SpawnData>)itemsControl.ItemsSource,
            (spawnList, areaData, index) => areaData.SpawnEntries[index],
            (index, spawnEntry, spawnList, areaData) => {
                if (refresh) {
                    itemsControl.Items.Refresh();
                }

                if (changed) {
                    AreaProperty_SourceUpdated(sender, e);
                }
            },
            condition, action);
    }

    /// <summary>
    /// Runs an edit command on one spawn group with no condition, as the overload with a condition does.
    /// </summary>
    private void GroupAction(object sender, EventArgs e, Action<int, SpawnEntry, List<SpawnData>, AreaData> action,
        bool refresh = false, bool changed = true) => GroupAction(sender, e, null, action, refresh, changed);

    /// <summary>
    /// Runs a group toolbar command on the selected area, which may be null, and marks the area modified after it runs.
    /// </summary>
    /// <returns>Whether the action ran.</returns>
    private bool GroupToolBarAction(object sender, EventArgs e,
        Func<AreaData, bool>? condition,
        Action<AreaData> action) => CollectionAction(sender, (sender) => null!,
            (Func<List<SpawnData>, AreaData, int, SpawnEntry>)((spawnList, areaData, index) => null!),
            (index, spawnEntry, spawnList, areaData) => AreaProperty_SourceUpdated(sender, e),
            (index, spawnEntry, spawnList, areaData) => condition == null || condition(areaData),
            (index, spawnEntry, spawnList, areaData) => action(areaData));

    /// <summary>Runs a group toolbar command with no condition, as the overload with a condition does.</summary>
    private void GroupToolBarAction(object sender, EventArgs e, Action<AreaData> action)
        => GroupToolBarAction(sender, e, null, action);

    /// <summary>
    /// Adds a spawn group at the end of the selected area, holding one placeholder spawn named RowName.
    /// </summary>
    private void GroupToolBarNew_Click(object sender, RoutedEventArgs e) => GroupToolBarAction(sender, e,
        (areaData) =>
        areaData?.Insert(areaData.Count, new() {
            SpawnList = [new() { Name = "RowName" }]
        }));

    /// <summary>Removes the last spawn group of the selected area, if it has one.</summary>
    private void GroupToolBarDelete_Click(object sender, RoutedEventArgs e) => GroupToolBarAction(sender, e,
        (areaData) => areaData != null && areaData.Count > 0,
        (areaData) => areaData.RemoveAt(areaData.Count - 1));

    /// <summary>After confirmation, removes every spawn group of the selected area.</summary>
    private void GroupToolBarDeleteAll_Click(object sender, RoutedEventArgs e) => GroupToolBarAction(sender, e,
        (areaData) => areaData != null &&
            MessageBox.Show(GetWindow(), "Delete all groups of this area?", "Delete All",
                MessageBoxButton.OKCancel, MessageBoxImage.Warning) == MessageBoxResult.OK,
        (areaData) => areaData?.Clear());

    /// <summary>Inserts a copy of the Pal at its own position, ahead of the original.</summary>
    private void PalDuplicateThis_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => spawnList.Insert(index, spawnData.Clone()));

    /// <summary>Removes the Pal from its group, or shows an error when it is the group's last Pal.</summary>
    private void PalDeleteThis_Click(object sender, RoutedEventArgs e) {
        if (!PalAction(sender, e,
            (index, spawnData, spawnList) => spawnList.Count > 1,
            (index, spawnData, spawnList) => spawnList.RemoveAt(index))) {
            MessageBox.Show(GetWindow(), "Can't delete the last Pal!", "Delete Pal",
                MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }

    /// <summary>Moves the Pal one place up in its group, unless it is first.</summary>
    private void PalMoveUp_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => index > 0,
        (index, spawnData, spawnList) => {
            spawnList.RemoveAt(index);
            spawnList.Insert(index - 1, spawnData);
        });

    /// <summary>Moves the Pal one place down in its group, unless it is last.</summary>
    private void PalMoveDown_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => index < spawnList.Count - 1,
        (index, spawnData, spawnList) => {
            spawnList.RemoveAt(index);
            spawnList.Insert(index + 1, spawnData);
        });

    /// <summary>
    /// Pal last cut or copied. Paste (Replace) puts a copy of it in place of a Pal; Paste (Before) and Paste (After)
    /// insert one.
    /// </summary>
    public SpawnData? PalClipboard { get; private set; }

    /// <summary>
    /// Removes the Pal from its group and keeps it in <see cref="PalClipboard"/>, unless it is the group's last Pal.
    /// </summary>
    private void PalCut_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => spawnList.Count > 1,
        (index, spawnData, spawnList) => {
            PalClipboard = spawnData;
            spawnList.RemoveAt(index);
        });

    /// <summary>
    /// Puts a copy of the Pal in <see cref="PalClipboard"/> without refreshing the list or marking the area modified.
    /// </summary>
    private void PalCopy_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => PalClipboard = spawnData.Clone(), false);

    /// <summary>Replaces the Pal with a copy of <see cref="PalClipboard"/>, if it holds one.</summary>
    private void PalPaste_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => PalClipboard != null,
        (index, spawnData, spawnList) => spawnList[index] = PalClipboard!.Clone());

    /// <summary>Inserts a copy of <see cref="PalClipboard"/> before the Pal, if it holds one.</summary>
    private void PalPasteBefore_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => PalClipboard != null,
        (index, spawnData, spawnList) => spawnList.Insert(index, PalClipboard!.Clone()));

    /// <summary>Inserts a copy of <see cref="PalClipboard"/> after the Pal, if it holds one.</summary>
    private void PalPasteAfter_Click(object sender, RoutedEventArgs e) => PalAction(sender, e,
        (index, spawnData, spawnList) => PalClipboard != null,
        (index, spawnData, spawnList) => spawnList.Insert(index + 1, PalClipboard!.Clone()));

    /// <summary>Inserts a copy of the spawn group at its own position, ahead of the original.</summary>
    private void GroupDuplicateThis_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => areaData.Insert(index, spawnEntry.Clone()));

    /// <summary>Removes the spawn group from the selected area.</summary>
    private void GroupDeleteThis_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => areaData.RemoveAt(index));

    /// <summary>Removes the last Pal of the spawn group, unless it is the only one.</summary>
    private void GroupPalDelete_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => spawnList.Count > 1,
        (index, spawnEntry, spawnList, areaData) => spawnList.RemoveAt(spawnList.Count - 1), true);

    /// <summary>Adds a placeholder Pal named RowName at the end of the spawn group.</summary>
    private void GroupPalNew_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => spawnList.Insert(spawnList.Count, new() { Name = "RowName" }),
        true);

    /// <summary>Replaces every Pal of the spawn group with one placeholder named RowName.</summary>
    private void GroupPalDeleteAll_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => {
            spawnList.Clear();
            spawnList.Add(new() { Name = "RowName" });
        }, true);

    /// <summary>
    /// Spawn group last cut or copied. Paste (Replace) puts a copy of it in place of a group; Paste (Before) and Paste
    /// (After) insert one.
    /// </summary>
    public SpawnEntry? ListClipboard { get; private set; }

    /// <summary>Removes the spawn group from the selected area and keeps it in <see cref="ListClipboard"/>.</summary>
    private void GroupCut_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => {
            ListClipboard = spawnEntry;
            areaData.RemoveAt(index);
        });

    /// <summary>
    /// Puts a copy of the spawn group in <see cref="ListClipboard"/> without marking the area modified.
    /// </summary>
    private void GroupCopy_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => ListClipboard = spawnEntry.Clone(), false, false);

    /// <summary>Replaces the spawn group with a copy of <see cref="ListClipboard"/>, if it holds one.</summary>
    private void GroupPaste_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => ListClipboard != null,
        (index, spawnEntry, spawnList, areaData) => {
            areaData.RemoveAt(index);
            areaData.Insert(index, ListClipboard!.Clone());
        });

    /// <summary>Inserts a copy of <see cref="ListClipboard"/> before the spawn group, if it holds one.</summary>
    private void GroupPasteBefore_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => ListClipboard != null,
        (index, spawnEntry, spawnList, areaData) => areaData.Insert(index, ListClipboard!.Clone()));

    /// <summary>Inserts a copy of <see cref="ListClipboard"/> after the spawn group, if it holds one.</summary>
    private void GroupPasteAfter_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => ListClipboard != null,
        (index, spawnEntry, spawnList, areaData) => areaData.Insert(index + 1, ListClipboard!.Clone()));

    /// <summary>Moves the spawn group one place left, unless it is first.</summary>
    private void GroupMoveLeft_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => index > 0,
        (index, spawnEntry, spawnList, areaData) => {
            areaData.RemoveAt(index);
            areaData.Insert(index - 1, spawnEntry);
        });

    /// <summary>Moves the spawn group one place right, unless it is last.</summary>
    private void GroupMoveRight_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => index < areaData.Count - 1,
        (index, spawnEntry, spawnList, areaData) => {
            areaData.RemoveAt(index);
            areaData.Insert(index + 1, spawnEntry);
        });

    /// <summary>Moves the spawn group to the start of the area.</summary>
    private void GroupMoveToStart_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => {
            areaData.RemoveAt(index);
            areaData.Insert(0, spawnEntry);
        });

    /// <summary>Moves the spawn group to the end of the area.</summary>
    private void GroupMoveToEnd_Click(object sender, RoutedEventArgs e) => GroupAction(sender, e,
        (index, spawnEntry, spawnList, areaData) => {
            areaData.RemoveAt(index);
            areaData.Insert(areaData.Count, spawnEntry);
        });
}