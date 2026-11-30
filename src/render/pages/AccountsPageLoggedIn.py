import sqlite3
from typing import Any

import customtkinter as ctk

from src.database import ProfilesDatabaseHandler

# TODO: Move
settings = [""]

class AccountsPageLoggedIn(ctk.CTkFrame):
    def __init__(self, master: Any, profileId: int, mainMenuCommand, setAccountIdCommand, accountsPageCommand):
        super().__init__(master)

        self.profileId = profileId
        self.mainMenuCommand = mainMenuCommand
        self.setAccountIdCommand = setAccountIdCommand
        self.accountsPageCommand = accountsPageCommand

        conn = sqlite3.connect("sudoku.db")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT Name
            FROM Profiles
            WHERE ProfileID = ?
        """, (profileId, ))

        name = cursor.fetchone()[0]
        headerFont = ctk.CTkFont(size=24, weight="bold")

        titleLabel = ctk.CTkLabel(self, text="Your Profile and Preferences", font=headerFont)
        titleLabel.grid(row=0, column=0, sticky="ew", pady=5, padx=10)

        nameLabel = ctk.CTkLabel(self, text=f"Welcome back, {name}")
        nameLabel.grid(row=1, column=0, sticky="ew", pady=5, padx=10)

        # Used documentation from https://customtkinter.tomschimansky.com/documentation/widgets/switch/ for help.
        # TODO - Make this actually change things!
        settingsFrame = ctk.CTkFrame(self)
        settingsFrame.grid(row=2, column=0, sticky="nesw", pady=10, padx=10)

        cursor.execute("""
            SELECT SettingID
            FROM Settings
        """)
        ids = cursor.fetchall()
        for i, [settingId] in enumerate(ids):
            toggle = SettingToggle(settingsFrame, profileId, settingId)
            toggle.grid(row=i, column=0, sticky="ew", padx=10, pady=10)

        mainMenuButton = ctk.CTkButton(self, text="Back to Main Menu", command=mainMenuCommand)
        mainMenuButton.grid(row=3, column=0, pady=10, padx=10)

        self.logoutButton = ctk.CTkButton(self, text="Log Out", command=self.logout)
        self.logoutButton.grid(row=4, column=0, pady=10, padx=10)

    def logout(self):
        self.setAccountIdCommand(None)
        self.accountsPageCommand()

class SettingToggle(ctk.CTkSwitch):
    def __init__(self, master: Any, profileId: int, settingId: int, **kwargs):
        self.profileId = profileId
        self.settingId = settingId

        conn = sqlite3.connect("sudoku.db")
        cursor = conn.cursor()
        cursor.execute("SELECT Description FROM Settings WHERE SettingID = ?", (settingId,))
        [desc] = cursor.fetchone() # Unpack as returned as array.
        conn.close()

        super().__init__(master, text=desc, command=self.__onToggle, **kwargs)
        
        state = ProfilesDatabaseHandler.getSetting(profileId, settingId)
        self.set(state)
        
    def __onToggle(self):
        value = self.get()

        conn = sqlite3.connect("sudoku.db")
        cursor = conn.cursor()

        # Thank you https://stackoverflow.com/questions/3634984/insert-if-not-exists-else-update
        cursor.execute("""
            INSERT OR REPLACE INTO ProfileSettings (ProfileID, SettingID, Value) VALUES (?, ?, ?)
        """, (self.profileId, self.settingId, bool(value)))
        
        conn.commit()
        conn.close()
        