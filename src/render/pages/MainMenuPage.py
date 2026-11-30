import getopt
import random
import sqlite3
import sys
from typing import Any

import tkinter as tk
import customtkinter as ctk

from src.core.BoardState import BoardState
from src.database import GamesDatabaseHandler
from src.render.components.CTkRangeSlider import CTkRangeSlider

DEV_MODE = False

# Command line developer mode
# https://www.geeksforgeeks.org/python/command-line-arguments-in-python/
try:
    args, values = getopt.getopt(sys.argv[1:], "d", ["dev"])
    for arg, value in args:
        if arg in ("-d", "-dev"):
            DEV_MODE = True
except:
    pass # Ignores errors if no flags are specified, or other unrelated flags are.

class MainMenuPage(ctk.CTkFrame):
    def __init__(self, master: Any, profileId: int | None, loadBoardStateCommand, techniquesPageCommand, accountsPageCommand, loadPuzzleFromIdCommand, loadActiveBoardFromGameIdCommand, **kwargs):
        super().__init__(master, **kwargs)

        conn = sqlite3.connect("sudoku.db")
        cursor = conn.cursor()

        self.profileId = profileId
        self.loadBoardStateCommand = loadBoardStateCommand
        self.loadActiveBoardFromGameIdCommand = loadActiveBoardFromGameIdCommand
        self.loadPuzzleFromIdCommand = loadPuzzleFromIdCommand

        self.titleFont = ctk.CTkFont(size=48, weight="bold")
        self.buttonFont = ctk.CTkFont(size=24)

        self.titleLabel = ctk.CTkLabel(self, text="Learn Sudoku", font=self.titleFont)
        self.titleLabel.place(relx=0.5, rely=0.2, anchor="center")

        # This default shouldn't ever be shown, but just in case, this warning is kept.
        accountText = "You have not selected a profile. Progress will not be tracked."
        if profileId is not None:
            cursor.execute("""
                SELECT Name
                FROM Profiles
                WHERE ProfileID = ?
            """, (profileId, ))

            accountName = cursor.fetchone()[0]
            accountText = f"You are using the {accountName} profile."

        ### BUTTONS
        
        self.accountLabel = ctk.CTkLabel(self, text=accountText)
        self.accountLabel.place(relx=0.5, rely=0.3, anchor="s")

        self.newPuzzleButton = ctk.CTkButton(self, text="New Puzzle", font=self.buttonFont, width=400, height=100, command=self.newPuzzle)
        self.newPuzzleButton.place(relx=0.5, rely=0.4, anchor="center")

        cursor.execute("""
            SELECT COUNT(GameID)
            FROM Games
            WHERE ProfileID = ?
            AND IsCompletedOrDiscarded = False
        """, (self.profileId,)) # Don't show 'Continue recent' button if no games available to continue
        incompleteCount = cursor.fetchone()[0]
        if incompleteCount > 0:
            self.continueButton = ctk.CTkButton(self, text="Continue recent", font=self.buttonFont, width=200, height=100, command=self.continueFromLatest)
            self.continueButton.place(relx=0.7, rely=0.4, anchor="w")

        ### Objective 3. DIFFICULTY SELECT

        minDiff, maxDiff = self.getAvailableDifficultyRange()

        self.difficultySelectFrame = ctk.CTkFrame(self)
        self.difficultySelectFrame.place(relx=0.5, rely=0.5, anchor="center")

        self.diffLabel = ctk.CTkLabel(self.difficultySelectFrame, text="Difficulty", font=ctk.CTkFont(weight='bold'))
        self.diffLabel.grid(row=0, column=0, padx=(5, 0))

        self.minDiffLabel = ctk.CTkLabel(self.difficultySelectFrame, text=str(minDiff))
        self.minDiffLabel.grid(row=0, column=1, padx=(5, 0))

        self.difficultySlider = CTkRangeSlider(self.difficultySelectFrame, from_=int(minDiff * 10), to=int(maxDiff * 10), command=self.updateDifficultySliderLabels)
        self.difficultySlider.grid(row=0, column=2, padx=5)

        self.maxDiffLabel = ctk.CTkLabel(self.difficultySelectFrame, text=str(maxDiff))
        self.maxDiffLabel.grid(row=0, column=3, padx=(0, 5))

        ### Objective 3. SELECT NUMBER OF GIVENS (CLUES)

        minClues, maxClues = self.getAvailableClueRange()

        self.cluesSelectFrame = ctk.CTkFrame(self)
        self.cluesSelectFrame.place(relx=0.5, rely=0.55, anchor="center")

        self.cluesLabel = ctk.CTkLabel(self.cluesSelectFrame, text="Given Digits", font=ctk.CTkFont(weight='bold'))
        self.cluesLabel.grid(row=0, column=0, padx=(5, 0))

        self.minClueLabel = ctk.CTkLabel(self.cluesSelectFrame, text=str(minClues))
        self.minClueLabel.grid(row=0, column=1, padx=(5, 0))

        self.clueSlider = CTkRangeSlider(self.cluesSelectFrame, from_=minClues, to=maxClues, command=self.updateClueSliderLabels)
        self.clueSlider.grid(row=0, column=2, padx=5)

        self.maxCluesLabel = ctk.CTkLabel(self.cluesSelectFrame, text=str(maxClues))
        self.maxCluesLabel.grid(row=0, column=3, padx=(0, 5))

        ### EVERYTHING ELSE

        self.techniquesButton = ctk.CTkButton(self, text="Techniques Library", font=self.buttonFont, width=400, height=100, command=techniquesPageCommand)
        self.techniquesButton.place(relx=0.5, rely=0.65, anchor="center")

        self.accountButton = ctk.CTkButton(self, text="Profile and Settings", font=self.buttonFont, width=400, height=100, command=accountsPageCommand)
        self.accountButton.place(relx=0.5, rely=0.8, anchor="center")

        if DEV_MODE:
            boardInputVar = tk.StringVar()
            boardInputVar.set("x14f1f7f2f9fx13fx1/7f6f9fx23f4fx12f/x13f2f6f4fx17f1f9f/4fx13f9fx21f7fx1/6fx17fx24f9fx13f/1f9f5f3f7fx22f4f/2f1f4f5f6f7f3f9f8f/3f7f6fx19fx15f4f1f/9f5f8f4f3f1f2f6f7f")
            self.boardEntry = ctk.CTkEntry(self, width=400, textvariable=boardInputVar)
            self.boardEntry.place(anchor="nw")
            self.boardEntry.bind("<Return>", lambda _: self.loadBoardStateCommand(BoardState.deserialise(self.boardEntry.get())))

    def newPuzzle(self):
        minDiff, maxDiff = self.getSelectedDifficultyRange()
        minClues, maxClues = self.getSelectedClueRange()
        
        conn = sqlite3.connect("sudoku.db")
        cur = conn.cursor()
        try:
            cur.execute("""
                SELECT Puzzles.PuzzleID
                FROM Puzzles
                INNER JOIN PuzzleTags
                    ON Puzzles.PuzzleID = PuzzleTags.PuzzleID
                WHERE TAG ='solvable'
                AND difficulty >= ?
                AND difficulty <= ?
                AND clues >= ?
                AND clues <= ?
            """, (minDiff, maxDiff, minClues, maxClues))
        except sqlite3.OperationalError as err:
            print("Puzzles table not created.")
            self.accountLabel.configure(text="No puzzles found! Have you set up the puzzle database yet? See README.md for more info.")
            self.accountLabel.configure(fg_color='red')
            raise err

        results = cur.fetchall()
        conn.close()

        if len(results) == 0:
            self.accountLabel.configure(text="No puzzles found matching these constraints!")
            self.accountLabel.configure(fg_color='red')
            return

        randomIndex = random.randrange(len(results))
        data = results[randomIndex]

        puzzleId = data[0]

        if self.profileId is not None:
            gameId = GamesDatabaseHandler.createGameFromPuzzle(self.profileId, puzzleId)
            self.loadActiveBoardFromGameIdCommand(gameId)
        else:
            # Should never reach this point, but included for a backup.
            self.loadPuzzleFromIdCommand(puzzleId)

    def continueFromLatest(self):
        conn = sqlite3.connect("sudoku.db")
        cur = conn.cursor()

        cur.execute("""
            SELECT MAX(GameID)
            FROM Games
            WHERE ProfileID = ?
            AND IsCompletedOrDiscarded = False
        """, (self.profileId,))

        latest = cur.fetchone()[0]
        if latest is not None:
            self.loadActiveBoardFromGameIdCommand(latest)
        else:
            self.accountLabel.configure(text="No most recent game found for this profile! Start a new puzzle!")
            self.accountLabel.configure(fg_color='red')

    def getAvailableDifficultyRange(self) -> tuple[float, float]:
        conn = sqlite3.connect("sudoku.db")
        cur = conn.cursor()

        try:
            # Thank you https://stackoverflow.com/questions/45061067/select-the-row-with-maximum-minimum-value-in-sqlite for help MIN() and MAX() syntax.
            cur.execute("""
                SELECT MIN(difficulty), MAX(difficulty)
                FROM Puzzles
                INNER JOIN PuzzleTags
                    ON Puzzles.PuzzleID = PuzzleTags.PuzzleID
                WHERE PuzzleTags.Tag = 'solvable'
            """)

            return cur.fetchone()
        except sqlite3.OperationalError:
            print("Couldn't determine maximum and minimum difficulties of Puzzles. Did you run init_database.py?")
        
        return (0, 1)

    def getSelectedDifficultyRange(self):
        minDiff, maxDiff = self.difficultySlider.get()
        return (minDiff // 1) / 10, (maxDiff // 1) / 10 # 1 d.p.

    def updateDifficultySliderLabels(self, argument):
        minDiff, maxDiff = self.getSelectedDifficultyRange()

        self.minDiffLabel.configure(text=str(minDiff))
        self.maxDiffLabel.configure(text=str(maxDiff))

    def getAvailableClueRange(self) -> tuple[int, int]:
        conn = sqlite3.connect("sudoku.db")
        cur = conn.cursor()

        try:
            # Thank you https://stackoverflow.com/questions/45061067/select-the-row-with-maximum-minimum-value-in-sqlite for help MIN() and MAX() syntax.
            cur.execute("""
                SELECT MIN(clues), MAX(clues)
                FROM Puzzles
                INNER JOIN PuzzleTags
                    ON Puzzles.PuzzleID = PuzzleTags.PuzzleID
                WHERE PuzzleTags.Tag = 'solvable'
            """)

            return cur.fetchone()
        except sqlite3.OperationalError:
            print("Couldn't determine maximum and minimum clue count of Puzzles. Did you run init_database.py?")
        
        return (0, 1)

    def getSelectedClueRange(self):
        minClues, maxClues = self.clueSlider.get()
        return int(minClues), int(maxClues)

    def updateClueSliderLabels(self, argument):
        minClues, maxClues = self.getSelectedClueRange()

        self.minClueLabel.configure(text=str(minClues))
        self.maxCluesLabel.configure(text=str(maxClues))