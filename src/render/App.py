import sqlite3
from typing import Tuple
from src.analysis.Technique import Technique
from src.core.BoardState import BoardState
from src.database import GamesDatabaseHandler, ProfilesDatabaseHandler
from src.render.pages.AccountsPageLoggedIn import AccountsPageLoggedIn
from src.render.pages.AccountsPageLoggedOut import AccountsPageLoggedOut
from src.render.pages.MainMenuPage import MainMenuPage
from src.render.pages.SudokuPage import SudokuPage
from src.render.pages.TechniqueLearningPage import TechniqueLearningPage
from src.render.pages.TechniquesLibraryPage import TechniquesLibraryPage

import customtkinter as ctk

RATIO = 720 / 1280
WIDTH = 1440

class App(ctk.CTk):
    def __init__(self, fg_color: str | Tuple[str, str] | None = None, **kwargs):
        super().__init__(fg_color, **kwargs)
        self._initDatabases()

        self.profileId: int | None = None

        self.title("Sudoku Trainer")
        self.geometry(f"{WIDTH}x{(WIDTH * RATIO) // 1}")

        self.page: ctk.CTkFrame | None = None

        self.accountsPage()

    def __setPage(self, page: ctk.CTkFrame):
        if self.page is not None:
            self.page.destroy()

        self.page = page
        self.page.pack(fill="both", expand=True)

    def mainMenu(self):
        self.__setPage(
            MainMenuPage(
                self,
                profileId=self.profileId,
                loadBoardStateCommand=self.loadBoardStatePuzzle,
                techniquesPageCommand=self.techniquesPage,
                accountsPageCommand=self.accountsPage,
                loadPuzzleFromIdCommand=self.loadPuzzleFromId,
                loadActiveBoardFromGameIdCommand=self.loadActiveBoardFromGameID
            )
        )

    def loadBoardStatePuzzle(self, boardState: BoardState, puzzleId: int = -1):
        if self.profileId is None:
            return # TODO Return some error.
        
        self.__setPage(
            SudokuPage(
                self,
                boardState,
                profileId=self.profileId,
                mainMenuCommand=self.mainMenu,
                puzzleId=puzzleId
            )
        )

    def loadPuzzleFromId(self, puzzleId: int):
        if self.profileId is None:
            return # TODO Return some error.
        
        conn = sqlite3.connect("sudoku.db")
        cur = conn.cursor()
        cur.execute("""
            SELECT SerialisedBoard
            FROM Puzzles
            WHERE PuzzleID = ?
        """, (puzzleId,))

        board = cur.fetchone()[0]
        board = BoardState.deserialise(board)
        
        self.__setPage(
            SudokuPage(
                self,
                board,
                profileId=self.profileId,
                mainMenuCommand=self.mainMenu,
                puzzleId=puzzleId
            )
        )

    def loadActiveBoardFromGameID(self, gameId: int):
        board, puzzleId = GamesDatabaseHandler.getInitialStateFromGame(gameId)
        if self.profileId is None:
            return # TODO Some error.

        self.__setPage(
            SudokuPage(
                self,
                board,
                profileId=self.profileId,
                mainMenuCommand=self.mainMenu,
                puzzleId=puzzleId,
                gameId=gameId
            )
        )

    def learnSpecificTechnique(self, type: type[Technique]):
        self.__setPage(
            TechniqueLearningPage(
                self,
                type,
                mainMenuCommand=self.mainMenu,
            )
        )
        
    def techniquesPage(self):
        self.__setPage(
            TechniquesLibraryPage(
                self,
                profileId=self.profileId,
                mainMenuCommand=self.mainMenu,
                loadPuzzleIdCommand=self.loadPuzzleFromId,
                loadActiveBoardFromGameIdCommand=self.loadActiveBoardFromGameID,
                techniquePageCommand=self.learnSpecificTechnique
            )
        )

    def accountsPage(self):
        if self.profileId is None:
            self.__setPage(
                AccountsPageLoggedOut(
                    self,
                    mainMenuCommand=self.mainMenu,
                    setAccountIdCommand=self.setProfileId,
                    accountsPageCommand=self.accountsPage
                )
            )
        else:
            self.__setPage(
                AccountsPageLoggedIn(
                    self,
                    profileId=self.profileId,
                    mainMenuCommand=self.mainMenu,
                    setAccountIdCommand=self.setProfileId,
                    accountsPageCommand=self.accountsPage
                )
            )

    def setProfileId(self, id):
        self.profileId = id

    def _initDatabases(self):
        conn = sqlite3.connect("sudoku.db")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS Profiles ( 
                ProfileID INTEGER PRIMARY KEY AUTOINCREMENT, 
                Name TEXT NOT NULL UNIQUE,
                CreatedAt TIMESTAMP DEFAULT (unixepoch())
            );
        """) # Thank you https://stackoverflow.com/questions/11556546/sqlite-storing-default-timestamp-as-unixepoch and https://www.w3schools.com/sql/sql_default.asp

        conn.execute("""
            CREATE TABLE IF NOT EXISTS Games ( 
                GameID INTEGER PRIMARY KEY AUTOINCREMENT, 
                ProfileID INTEGER NOT NULL, 
                PuzzleID INTEGER,
                IsCompletedOrDiscarded BOOLEAN DEFAULT False
            );
        """) # Thank you https://www.w3schools.com/sql/sql_default.asp

        conn.execute("""
            CREATE TABLE IF NOT EXISTS Moves ( 
                GameID INTEGER, 
                MoveNumber INTEGER, 
                RowNum INTEGER NOT NULL, 
                ColNum INTEGER NOT NULL, 
                MoveType TEXT, 
                MoveData TEXT, 
                PRIMARY KEY (GameID, MoveNumber)
            ); 
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS Settings (
                SettingID INTEGER PRIMARY KEY,
                Description TEXT NOT NULL,
                DefaultValue BOOLEAN NOT NULL
            );
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ProfileSettings (
                ProfileID INTEGER NOT NULL,
                SettingID TEXT NOT NULL,
                Value BOOLEAN NOT NULL,
                PRIMARY KEY (ProfileID, SettingID)
            );
        """)

        conn.execute("DELETE FROM Settings")
        
        for setting in ProfilesDatabaseHandler.Settings:
            settingId = setting.id
            description = setting.description
            default = setting.defaultValue

            conn.execute("""
                INSERT INTO Settings (SettingID, Description, DefaultValue)
                VALUES (?, ?, ?)
            """, (settingId, description, default))

        conn.commit()
        conn.close()