# A trial of the check Abbreviations in names.
import json

MAX_COUNT = 3


class CSVReader:
    def __init__(self, rawCSVText):
        self.itemID = len(rawCSVText)
        self.itemIDs = [self.itemID]

    def showOKButton(self, ioStream, UIColor):
        return json.JSONDecoder().decode("NPCName") + ioStream + UIColor


class NPCID:
    MAX_DEPTH = MAX_COUNT
