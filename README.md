# Hebrew Book of Knowledge

A course in ancient Hebrew from the first letter, a desk reference for what people say about the Bible, and the full build plan for an app and a public site that do both.

- **Read it:** [`docs/Hebrew_Book_of_Knowledge.pdf`](docs/Hebrew_Book_of_Knowledge.pdf)
- **Give it to an AI:** [`docs/Hebrew_Book_of_Knowledge.txt`](docs/Hebrew_Book_of_Knowledge.txt). Same words, plain text. Load one part at a time.

The app itself is not built yet. This repository holds the book, the data it rests on, and the tools that made it.

## What is written and what is computed

About 57,000 words were typed: the laws, research, lessons, answers, design and build atoms. Code filled in the verses, counts and word data, and made the word pages, chapter pages, links and tables from open data. Nobody has proofread every computed line. Part M of the book lists what was not checked.

## Folders

| Folder | What is in it |
|---|---|
| `book/` | the hand-written sources and the measured numbers |
| `tools/` | the code that checks every verse, form and count, and builds the book |
| `docs/` | the finished book |

## Rebuild

Put the sources listed in Part M in one folder, at the commits named there, and point `CT_DATA` at it. Then, in `tools/`:

```
python3 measure.py > /tmp/m.json && cp /tmp/m.json ../book/measured.json
python3 measure_links.py > /tmp/l.json && cp /tmp/l.json ../book/measured_links.json
python3 build_book.py
python3 check_book.py
python3 build_pdf.py
```

## Sources

Hebrew text and tagging: Open Scriptures Hebrew Bible (CC BY 4.0). Dictionary: Strong's 1890. Glosses, Greek partners and Greek New Testament: Clear Bible MACULA (CC BY 4.0), on the SBL Greek New Testament. English: King James Version. Cross-references: OpenBible.info (CC BY). Commits and hashes are in Part M.
