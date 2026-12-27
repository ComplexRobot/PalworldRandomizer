# The text by which an entry of the error log tells that .NET refused the game files in these states, by the names that
# GameFileState.cs gives them.
def refusal_of(archive: str, mappings: str) -> str:
    return f"The archive is {archive} and the mapping file is {mappings}."
