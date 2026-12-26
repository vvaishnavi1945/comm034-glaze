"""One small analytical database, published as a whole after a transaction."""
from contextlib import contextmanager, closing
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
from catalogue import now, decode

HOME = Path(__file__).resolve().parent
MODEL = (HOME / "model.sql").read_text()
VIEWS = (HOME / "view.sql").read_text().strip(";\n").split(";")


@contextmanager
def database(store, write=False):
    with TemporaryDirectory() as folder:
        path = Path(folder) / "copy.db"
        prior = store.load()
        if prior:
            path.write_bytes(prior)
        with closing(sqlite3.connect(path)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            if not prior:
                db.executescript(MODEL)
            with db:
                yield db
        if write:
            store.save(path.read_bytes())


def add_label(db, key, row):
    note = decode(row)
    size = note["lengths"]
    db.execute("INSERT INTO labels VALUES(?,?,?,?,?,?,?,?,?,?)",
               (key, row["Original"], row["Added"], row["Bytes"], note["total"],
                note["sentences"], note["questions"], size["mean"],
                size["median"], size["deviation"]))
    db.executemany("INSERT INTO vocabulary VALUES(?,?,?,?)",
                   [(key, section, word, n) for section in ("words", "openings")
                    for word, n in note[section]])
    db.executemany("INSERT INTO distribution VALUES(?,?,?)",
                   [(key, n, hits) for n, hits in size["bins"]])


def publish(store, mode):
    with store.hold("editions"), database(store, write=True) as db:
        existing = {row[0] for row in db.execute("SELECT digest FROM labels")}
        batch = sorted(set(store.keys()) - existing)[:48]
        for key in batch:
            add_label(db, key, store.find(key))
        db.execute("INSERT INTO editions(published, mode, added, total) VALUES(?,?,?,?)",
                   (now(), mode, len(batch), len(existing)+len(batch)))
        db.execute("DELETE FROM editions WHERE id <= (SELECT max(id)-100 FROM editions)")
    return len(batch)


def overview(store):
    with database(store) as db:
        summary, terms, lengths, events = [
            [dict(row) for row in db.execute(statement)] for statement in VIEWS]
    return dict(summary=summary[0], lengths=lengths, events=events,
                **{k:[v for v in terms if v["section"] == k][:12]
                   for k in ("words", "openings")})
