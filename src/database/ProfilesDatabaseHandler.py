import sqlite3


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