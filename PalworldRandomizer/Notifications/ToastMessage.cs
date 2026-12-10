namespace PalworldRandomizer.Notifications;

/// <summary>
/// One toast notification. An important one stays until the user closes it.
/// </summary>
public sealed record ToastMessage(string Title, string Text, bool Important);