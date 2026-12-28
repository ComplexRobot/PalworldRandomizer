from abc import abstractmethod

from desktop.file_dialog import FileDialog


# A dialog with a list of the types of files, as that of Linux and Windows, in which the user can switch to all files.
class TypeListDialog(FileDialog):
    # Switches the dialog from the type of files with the name to all files.
    @abstractmethod
    def show_all_files(self, type_name: str) -> None:
        pass
