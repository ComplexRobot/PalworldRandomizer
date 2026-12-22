from collections.abc import Collection

from windows import win32


# The handles of the visible windows of the processes that no other window owns, front to back.
def shown_windows(process_ids: Collection[int]) -> list[int]:
    return [handle for handle in win32.top_level_windows() if win32.window_process_id(handle) in process_ids
        and win32.is_visible(handle) and not win32.is_owned(handle)]


# The handles with their titles, in words for a message.
def window_titles(handles: list[int]) -> str:
    return ", ".join(repr(win32.window_title(handle)) for handle in handles)
