import sqlite3
from typing import Any

import customtkinter as ctk
import getopt, sys

from src.analysis import ALL_TECHNIQUE_TYPES, BoardUtils
from src.analysis.Technique import Technique
from src.core.BoardState import BoardState
from src.core.Move import Move, ValueChangeMove, CandidateChangeMove, EliminationChangeMove
from src.core.Game import Game
from src.core.Stack import Stack
from src.database import GamesDatabaseHandler, ProfilesDatabaseHandler
from src.render.components.gameplay.SudokuFeed import SudokuFeed
from src.render.components.core.SudokuControls import EditState, SudokuControls
from src.render.components.core.SudokuGrid import SudokuGrid
from src.render.components.gameplay.SudokuHintMenu import SudokuHintMenu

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

class SudokuPage(ctk.CTkFrame):
    # puzzleId = -1 for custom board states
    def __init__(self, master: Any, boardState: BoardState, mainMenuCommand, profileId: int, puzzleId: int = -1, gameId: int = -1, customSolution: BoardState | None = None, **kwargs):
        super().__init__(master, **kwargs)
        if DEV_MODE:
            boardState = BoardUtils.copyAndPopulateCandidates(boardState)

        self.difficulty = -1 # Default for custom board states (as unknown)
        self.useGamesTable = gameId > 0
        self.gameId = gameId

        self.game = Game(boardState)

        self.highlightMistakes = ProfilesDatabaseHandler.getSetting(profileId, ProfilesDatabaseHandler.Settings.HIGHLIGHT_CONTRADICTIONS.id)
        self.highlightInconsistencies = ProfilesDatabaseHandler.getSetting(profileId, ProfilesDatabaseHandler.Settings.HIGHLIGHT_INCONSISTENCIES.id)
        self.highlightUnits = ProfilesDatabaseHandler.getSetting(profileId, ProfilesDatabaseHandler.Settings.HIGHLIGHT_SELECTED_UNIT.id)
        self.highlightDigits = ProfilesDatabaseHandler.getSetting(profileId, ProfilesDatabaseHandler.Settings.HIGHLIGHT_SELECTED_DIGIT.id)
        self.autoRemoveCandidates = ProfilesDatabaseHandler.getSetting(profileId, ProfilesDatabaseHandler.Settings.AUTO_REMOVE_CANDIDATES.id)

        self.solution = customSolution
        if puzzleId > 0:
            conn = sqlite3.connect("sudoku.db")
            cur = conn.cursor()

            try:
                cur.execute("""
                    SELECT SerialisedSolution, difficulty
                    FROM Puzzles
                    WHERE PuzzleID = ?
                """, (puzzleId,))
                solution, difficulty = cur.fetchone()
                self.difficulty = difficulty

                if self.solution is None:
                    self.solution = BoardState.deserialise(solution)

            except sqlite3.OperationalError as err:
                print(err)

            conn.close()
            

        self.grid_columnconfigure(0, weight=1)

        self.headerRowFrame = ctk.CTkFrame(self)
        self.headerRowFrame.grid(row=0, column=0, columnspan=2, padx=(5, 0), pady=10, sticky="ew")

        self.mainMenuButton = ctk.CTkButton(self.headerRowFrame, text="Back to Main Menu", width=200, height=50, command=mainMenuCommand)
        self.mainMenuButton.grid(row=0, column=0, padx=(0, 10))

        self.statusLabel = ctk.CTkLabel(self.headerRowFrame, text="")
        self.statusLabel.grid(row=0, column=1, sticky="ew")

        if self.difficulty >= 0 and puzzleId > 0:
            self.statusLabel.configure(text=f"Puzzle ID: {puzzleId}, Difficulty: {self.difficulty}, Game ID: {self.gameId}")
        else:
            self.statusLabel.configure(text="Custom Board State")

        self.sudokuGrid = SudokuGrid(self, self.game.boardState, self.solution, highlightMistakes=self.highlightMistakes, highlightInconsistencies=self.highlightInconsistencies, highlightSelectedUnit=self.highlightUnits, highlightSelectedDigit=self.highlightDigits)
        self.sudokuGrid.grid(row=1, column=0)

        self.controls = SudokuControls(self, root=self.master, updateSelectedCellCommand=self.updateSelectedCellValue, undoCommand=self.__undo, redoCommand=self.__redo)
        self.controls.grid(row=2, column=0, pady=10, sticky="n")

        if DEV_MODE:
            self.printCurrentStateButton = ctk.CTkButton(self, text="Print Current State", width=200, height=50, command=lambda: print("Snapshot", self.game.boardState.serialise()))
            self.printCurrentStateButton.place(relx=0.8, rely=0.05, anchor="e")

            self.advanceButton = ctk.CTkButton(self, text="Advance", width=200, height=50, command=self.advance)
            self.advanceButton.place(relx=1, rely=0.05, anchor="e")

        self.hintsFrame = ctk.CTkFrame(self, bg_color="transparent")
        self.hintsFrame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5, rowspan=2)
        self.hintsFrame.grid_columnconfigure(0, weight=1) # AI generated (line only) - https://chatgpt.com/share/6a95e88c-7674-83eb-a59f-7a501973d802
        self.hintsFrame.grid_rowconfigure(1, weight=1)

        self.feed = SudokuFeed(self.hintsFrame, self.game.boardState, self.solution, applyCommand=self.applyTechnique, highlightContradictions=self.highlightMistakes, highlightInconsistencies=self.highlightInconsistencies)
        self.feed.grid(row=1, column=0, sticky="nsew")

        self.hintMenu = SudokuHintMenu(self.hintsFrame, lambda: self.game.boardState, self.feed.addHint)
        self.hintMenu.grid(row=0, column=0, sticky="ew")

        if self.useGamesTable:
            moves = GamesDatabaseHandler.getMovesFromGame(self.gameId)
            for move in moves:
                self.game.makeMove(move)

            self.sudokuGrid.redraw()
            self.feed.repopulate(self.game.boardState)

    def __undo(self):
        self.game.undoLastMove()
        self.sudokuGrid.redraw() # Heavier method since the selected cell may not be the cell affected.
        self.feed.repopulate(self.game.boardState)
        GamesDatabaseHandler.removeMoveNumbersGreaterThan(self.gameId, len(self.game.undoStack.items))

    def __redo(self):
        lastMove = self.game.redoStack.peek()
        if lastMove is not None:
            self.game.redoLastMove()
            self.sudokuGrid.redraw()
            self.feed.repopulate(self.game.boardState)
            GamesDatabaseHandler.addMoveToGame(self.gameId, lastMove)

    def updateSelectedCellValue(self, n: int | None, editState: EditState):
        row, col = self.sudokuGrid.selectedCellPosition

        if row is None or col is None:
            return
        
        cell = self.game.boardState.getCell(row, col)
        move: Move | None = None

        if not cell.isEditable():
            return

        match editState:
            case EditState.CELL_VALUES:
                if n == cell.getValue():
                    n = None

                move = ValueChangeMove(row, col, n, shouldAutoRemoveCandidates=self.autoRemoveCandidates)

            case EditState.CANDIDATES:
                if n is not None:
                    add = n not in cell.getCandidates()
                    move = CandidateChangeMove(row, col, n, add)

            case EditState.ELIMINATION:
                if n is not None:
                    add = n not in cell.getEliminatedCandidates()
                    move = EliminationChangeMove(row, col, n, add)
                
        if move is not None:
            self.game.makeMove(move)
            self.sudokuGrid.redraw()
            self.feed.repopulate(self.game.boardState)
            GamesDatabaseHandler.addMoveToGame(self.gameId, move)

    def applyTechnique(self, tech: Technique):
        for move in tech.moves:
            self.game.makeMove(move)

        self.sudokuGrid.redraw()
        self.feed.repopulate(self.game.boardState)

    def advance(self):
        for type in ALL_TECHNIQUE_TYPES:
            available = type.findAvailable(self.game.boardState)
            if len(available) > 0:
                t = available[0]
                self.applyTechnique(t)
                print(type.__name__)
                break