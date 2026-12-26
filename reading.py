"""One pass over the words in a gallery label."""
import re
import statistics
import unicodedata
from collections import Counter
from pathlib import Path

OMIT = frozenset(Path(__file__).with_name("exclusions.txt").read_text().split())
EVENT = re.compile(r"\d+(?:\.\d+)+|[^\W_]+(?:['-][^\W_]+)*|[.!?…]+")
TITLES = {"dr", "mr", "mrs", "ms", "prof", "fig", "no"}


def profile(raw):
    text = unicodedata.normalize("NFC", raw.decode("utf-8-sig")).casefold()
    terms, leads, sizes = Counter(), Counter(), []
    previous, size = "", 0
    for item in EVENT.findall(text.replace("’", "'")):
        if item[0] in ".!?…":
            if size and not (item == "." and previous in TITLES):
                sizes.append(size)
                size = 0
            continue
        if not size:
            leads[item] += 1
        if item not in OMIT:
            terms[item] += 1
        previous = item
        size += 1
    if size:
        sizes.append(size)
    if not sizes:
        raise ValueError("No words found")
    def rank(counts, n):
        pairs = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
        return [list(pair) for pair in pairs[:n]]
    lengths = dict(mean=statistics.fmean(sizes), median=statistics.median(sizes),
                   deviation=statistics.pstdev(sizes), peak=max(sizes),
                   bins=sorted([n, k] for n, k in Counter(sizes).items()))
    return dict(total=sum(sizes), sentences=len(sizes), questions=text.count("?"),
                words=rank(terms, 50), openings=rank(leads, 30), lengths=lengths)


def word_frequency(filename):
    return profile(Path(filename).read_bytes())["words"]


def sentence_openings(filename):
    return profile(Path(filename).read_bytes())["openings"]


def sentence_lengths(filename):
    return profile(Path(filename).read_bytes())["lengths"]
