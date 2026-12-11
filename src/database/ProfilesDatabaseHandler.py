from enum import Enum
import sqlite3


class Settings(Enum): # https://docs.python.org/3/library/enum.html
    # Thank you to the following for guides on multi-attribute enums:
    # https://rednafi.com/python/add-attributes-to-enum-members/
    # https://jwodder.github.io/kbits/posts/multi-value-enum/

    id: int
    description: str
    defaultValue: bool

    def __new__(cls, id: int, description: str, defaultValue: bool) -> Settings:
        obj = object.__new__(cls)
        obj.id = id
        obj.description = description
        obj.defaultValue = defaultValue

        return obj

    HIGHLIGHT_CONTRADICTIONS = (1, 'Highlight contradictions', True)
    HIGHLIGHT_INCONSISTENCIES = (2, 'Highlight inconsistencies with solution', True)
    AUTO_REMOVE_CANDIDATES = (3, 'Auto remove candidates when entering values', True)
    HIGHLIGHT_SELECTED_UNIT = (4, 'Highlight selected units', True)
    HIGHLIGHT_SELECTED_DIGIT = (5, 'Highlight instances of the selected digit', True)

def deleteProfile(id):
    conn = sqlite3.connect("sudoku.db")

    conn.execute("""
        DELETE FROM Profiles
        WHERE ProfileID = ?
    """, (id,))

    conn.commit()
    conn.close()

def createProfile(name: str) -> int:
    """Returns the newly created account ID if successful, otherwise returns -1 or errors out."""

    if not (1 <= len(name) <= 32):
        raise CustomError("Name must be between 1 and 32 characters long.")

    conn = sqlite3.connect("sudoku.db")
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO Profiles (Name) VALUES (?)
        """, (name,))

        conn.commit()
        # Thank you https://stackoverflow.com/questions/69287294/how-can-i-capture-the-rowid-of-newly-inserted-row-in-sqlite-flask
        id = cursor.lastrowid
        if id is not None:
            conn.close()
            return id
        
    except sqlite3.IntegrityError:
        cursor.execute("""
            SELECT ProfileID
            FROM Profiles
            WHERE Name = ?
        """, (name,))

        [id] = cursor.fetchone()
        raise AccountAlreadyExistsError(id)

    except sqlite3.Error as err:
        raise err # Allow other handlers to deal with this error. This function will simply report them.

    conn.close()
    raise CustomError("No account created due to some unhandled error in ProfilesDatabaseHandler.py") # I was considering returning -1 instead, this just makes some code look cleaner elsewhere.
        
def getSetting(profileId: int, settingId: int) -> bool:
    conn = sqlite3.connect("sudoku.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DefaultValue
        FROM Settings
        WHERE SettingID = ?
    """, (settingId,))
    [default] = cursor.fetchone()

    cursor.execute("""
        SELECT Value
        FROM ProfileSettings
        WHERE ProfileID = ?
        AND SettingID = ?
    """, (profileId, settingId))

    # Determine wether to default to backup, or use the user selected option.
    value = cursor.fetchone()
    conn.close()
    if value is None:
        return bool(default)
    else:
        return bool(value[0]) # Unpack the result, since it is given in an array if it exists.
    

class AccountError(Exception):
    pass

class AccountAlreadyExistsError(Exception):
    def __init__(self, profileId: int, *args: object) -> None:
        super().__init__(*args)
        self.profileId = profileId

class CustomError(Exception):
    def __init__(self, message: str, *args: object) -> None:
        super().__init__(*args)
        self.message = message