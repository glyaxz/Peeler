"""Create vaults/peeler-test.kdbx from pykeepass' bundled blank database.

- Copies blank_database.kdbx (default password "password") into vaults/.
- Re-keys it to the master password read from secrets/keepass_master_password.
- Adds a disposable entry, saves, reopens with the master password and
  verifies the entry round-trips.

Prints only status information — never secrets.
"""
from pathlib import Path
import shutil
import sys

import pykeepass
from pykeepass import Entry, PyKeePass

ROOT = Path(__file__).resolve().parent.parent
BLANK = Path(pykeepass.__file__).parent / "blank_database.kdbx"
VAULT = ROOT / "vaults" / "peeler-test.kdbx"
PW_FILE = ROOT / "secrets" / "keepass_master_password"

master_pw = PW_FILE.read_bytes().decode("utf-8-sig").rstrip("\r\n")

shutil.copyfile(BLANK, VAULT)

db = PyKeePass(filename=str(VAULT), password="password")
db._password = master_pw

entry = Entry(
    title="Test entry",
    username="testuser",
    password="testpass",
    url="https://example.test",
    notes="Disposable entry for Peeler local setup",
    kp=db,
)
db.root_group.append(entry)
db.save()

del db

db2 = PyKeePass(filename=str(VAULT), password=master_pw)
titles = [e.title for e in db2.entries]
found = "Test entry" in titles
print("entries:", len(db2.entries))
print("test entry found:", found)

if not found:
    sys.exit(1)
print("vault ready:", VAULT)
