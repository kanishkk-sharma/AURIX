"""python scripts/backup.py save | restore <file.zip>   (stop AURIX before restoring)"""
import sqlite3, sys, tempfile, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ["aurix.db", "settings.json"]

def save(data=ROOT / "data", out=ROOT / "backups") -> Path:
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"aurix-{datetime.now():%Y%m%d-%H%M%S-%f}.zip"
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(target, "x") as z:
        if (data / "aurix.db").exists():
            src, dst = sqlite3.connect(data / "aurix.db"), sqlite3.connect(Path(tmp) / "aurix.db")
            src.backup(dst)  # consistent copy even while running
            src.close(); dst.close()
            z.write(Path(tmp) / "aurix.db", "aurix.db")
        if (data / "settings.json").exists():
            z.write(data / "settings.json", "settings.json")
    return target

def restore(archive, data=ROOT / "data"):
    data.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        names = [n for n in z.namelist() if n in FILES]  # ignores any other path
        if not names:
            raise ValueError("Not an AURIX backup")
        for n in names:
            (data / n).write_bytes(z.read(n))

if __name__ == "__main__":
    if sys.argv[1:] == ["save"]:
        print("Saved", save())
    elif len(sys.argv) == 3 and sys.argv[1] == "restore":
        if (ROOT / "data" / "aurix.db").exists():
            print("Safety copy:", save())
        restore(sys.argv[2])
        print("Restored.")
    else:
        print(__doc__)
