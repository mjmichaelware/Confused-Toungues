# Hebrew Book of Knowledge

A course in ancient Hebrew from the first letter, a desk reference for what people say about the Bible, and the full build plan for an app and a public site that do both.

- **Read it:** [`docs/Hebrew_Book_of_Knowledge.pdf`](docs/Hebrew_Book_of_Knowledge.pdf)
- **Give it to an AI:** [`docs/Hebrew_Book_of_Knowledge.txt`](docs/Hebrew_Book_of_Knowledge.txt). Same words, plain text.

The book is finished. The app is being built from it, one gate at a time. An atom counts below only when its file is here and a test names it.

<!-- status: written by tools/status.py -->
| Gate | Atoms built and tested | |
| --- | --- | --- |
| 1. The text stands | 26 of 26 | proved |
| 2. One word, done right | 23 of 23 | proved |
| 3. Answers | 20 of 20 | proved |
| 4. Lessons | 0 of 28 | not started |
| 5. Links | 0 of 32 | not started |
| 6. The agent | 2 of 50 | started |
| 7. The land | 4 of 30 | started |
| 8. The door opens | 1 of 62 | started |
| **All** | **76 of 314** | |
<!-- end status -->

**Run it:** [`INSTALL.md`](INSTALL.md) for a phone. `python3 -m src.data` builds the book, `python3 -m src.serve.server` opens it in your browser, `python3 -m tests` proves it.

<!-- numbers: written by tools/build_book.py -->
**461,223 words:** 55 lessons, 355 answers, 26 laws, 314 build atoms, 800 word pages, 929 chapter pages and 1,600 verse links.

| Part | What it is | Words | Lines in the text file |
|---|---|---|---|
| A | Before you start | 687 | 3 to 46 |
| B | The ontology as rules | 2,836 | 48 to 179 |
| C | Research | 2,703 | 181 to 281 |
| D | Hebrew from nothing | 13,022 | 283 to 1,323 |
| E | The answer desk | 93,569 | 1,325 to 5,126 |
| F | Data and math | 1,025 | 5,128 to 5,218 |
| G | The system | 1,706 | 5,220 to 5,347 |
| H | The build atoms | 16,352 | 5,349 to 7,614 |
| I | Word pages | 133,323 | 7,616 to 18,328 |
| J | Chapter pages | 115,484 | 18,330 to 26,409 |
| K | Links and bridges | 38,831 | 26,411 to 28,183 |
| L | Tables | 41,055 | 28,185 to 30,101 |
| M | The ledger | 630 | 30,103 to 30,149 |
<!-- end of numbers -->

## If you are an AI building the app

1. Read parts A, B, F, G, H and M of the text file first. The table above gives the lines. Do not load the whole file at once.
2. Leave parts D, E, I, J, K and L alone until an atom needs them. They are content, not instructions.
3. Part H lists the build atoms and the order to take them in. Start with the step 1 atoms of track S. Take an atom only when everything it needs is done.
4. Write each atom's test from its DONE WHEN line before its code. Run it before moving on.
5. Keep every file to 500 lines or fewer, and never store the same thing twice.
6. Do not invent a verse, a count or a word form. The target numbers are in `book/measured.json` and `book/measured_links.json`. If your number differs, stop and say so.
7. New code goes in the folders part G names, beside `book/` and `tools/`. Do not change those two to make a test pass.
8. Spend nothing. Every required part is free.
9. Report what passed, what failed and what you skipped.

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

Hebrew text and tagging: Open Scriptures Hebrew Bible (CC BY 4.0). Dictionary: Strong's 1890. Glosses, Greek partners and Greek New Testament: Clear Bible MACULA (CC BY 4.0), on the SBL Greek New Testament. English: King James Version. Cross-references: OpenBible.info (CC BY). Notes on where the old copies differ: the SBL Greek New Testament's list of readings, by the Society of Biblical Literature and Logos Bible Software (CC BY 4.0), and STEPBible-Data, by Tyndale House, Cambridge (CC BY 4.0, [STEPBible.org](https://www.stepbible.org)). Commits and hashes are in Part M.
