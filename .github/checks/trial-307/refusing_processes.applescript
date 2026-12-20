-- Trial for #307, never landed. Lists each process whose window names System Events fails to read, with the error.
set failures to ""
tell application "System Events"
    repeat with candidate in (every process)
        try
            get name of every window of candidate
        on error message number code
            set failures to failures & (name of candidate) & " pid " & (unix id of candidate) & ": " & code & linefeed
        end try
    end repeat
end tell
return "failing: " & linefeed & failures
