CREATE TABLE IF NOT EXISTS labels(
    digest TEXT PRIMARY KEY, filename TEXT NOT NULL, received TEXT NOT NULL,
    bytes INTEGER, words INTEGER, sentences INTEGER, questions INTEGER,
    average REAL, median REAL, deviation REAL
);
CREATE TABLE IF NOT EXISTS vocabulary(
    digest TEXT REFERENCES labels, section TEXT, term TEXT, amount INTEGER,
    PRIMARY KEY(digest, section, term)
);
CREATE TABLE IF NOT EXISTS distribution(
    digest TEXT REFERENCES labels, length INTEGER, amount INTEGER,
    PRIMARY KEY(digest, length)
);
CREATE TABLE IF NOT EXISTS editions(
    id INTEGER PRIMARY KEY, published TEXT, mode TEXT, added INTEGER, total INTEGER
);
