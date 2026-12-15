namespace PalworldRandomizer.Core.Notifications;

/// <summary>
/// Something the app tells the user. An important one is meant to stay until the user has seen it.
/// </summary>
/// <param name="Title">The title of the notification.</param>
/// <param name="Text">The text below the title.</param>
/// <param name="Important">Whether the notification is important.</param>
public sealed record Notification(string Title, string Text, bool Important);