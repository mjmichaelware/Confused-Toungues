# Hebrew Book of Knowledge

Somebody says the Bible says something. This shows what the Hebrew and the Greek say, word by word, with every use of each word. It also teaches the Hebrew, from the first letter.

There are two things here: a book, and an app built from it that runs on your own phone.

- **Use the app:** [`INSTALL.md`](INSTALL.md), five lines to type on a phone. Anywhere else, `python3 bin/hebrew load` builds it and `python3 bin/hebrew start` opens it.
- **Read the book:** [`docs/Hebrew_Book_of_Knowledge.pdf`](docs/Hebrew_Book_of_Knowledge.pdf)
- **Give it to an AI:** [`docs/Hebrew_Book_of_Knowledge.txt`](docs/Hebrew_Book_of_Knowledge.txt). Same words, plain text.

## What works today

Each line has a test that fails when the line stops being true. `python3 -m tests` runs them all.

| What you can do | The test behind it |
| --- | --- |
| Open any verse with the sound and the meaning under each word | `tests/browser_read.js` |
| Open any word and see every place it is used, and what the old translators made of it | `tests/words_test.py` |
| Type what somebody said, and get the verse, what it says, what it does not say, and a plain way to say it back | `tests/claims_test.py` |
| Learn to read in 55 lessons that start with the letters | `tests/learn_test.py` |
| See which verses share rare words, beside how many would by luck | `tests/links_test.py` |
| See every pair of verses on one map, and what is lost from one language to the next | `tests/land_test.py` |
| Look at 29 single things, such as the rib, the Reed Sea and the basin of Solomon | `tests/exhibit_test.py` |
| Let an agent answer and get the next day ready, with no model and no network | `tests/null_test.py` |
| Use all of it with a screen reader, and with no network | `tests/access_test.js` |
| Know that nothing you type leaves the phone | `tests/privacy_test.py` |

## What it is not

- It does not say which faith is right. It says what the words say.
- It does not guess. When the book holds nothing, it says so.
- It is not finished. Some things only a person can check, and they are listed in [`LEDGER.md`](LEDGER.md).
- It has not been tried on a real phone yet, and the public site is not open yet.

## How far it is

An atom counts only when its file is here and a test names it.

<!-- status: written by tools/status.py -->
| Gate | Atoms built and tested | |
| --- | --- | --- |
| 1. The text stands | 26 of 26 | proved |
| 2. One word, done right | 23 of 23 | proved |
| 3. Answers | 20 of 20 | proved |
| 4. Lessons | 28 of 28 | waits for someone who knows no Hebrew to do lessons 1 to 10 |
| 5. Links | 45 of 45 | waits for someone who reads Hebrew to check the 60 verses marked by hand |
| The reading page | 30 of 30 | proved |
| 6. The agent | 50 of 50 | proved |
| 7. The land | 30 of 30 | waits for a three-year-old phone |
| 8. The door opens | 61 of 62 | started |
| **All** | **313 of 314** | |
<!-- end status -->

## The book in numbers

<!-- numbers: written by tools/build_book.py -->
**461,828 words:** 55 lessons, 355 answers, 26 laws, 314 build atoms, 800 word pages, 929 chapter pages and 1,600 verse links.

| Part | What it is | Words | Lines in the text file |
|---|---|---|---|
| A | Before you start | 687 | 3 to 46 |
| B | The ontology as rules | 2,836 | 48 to 179 |
| C | Research | 2,786 | 181 to 281 |
| D | Hebrew from nothing | 13,430 | 283 to 1,332 |
| E | The answer desk | 93,569 | 1,334 to 5,135 |
| F | Data and math | 1,025 | 5,137 to 5,227 |
| G | The system | 1,706 | 5,229 to 5,356 |
| H | The build atoms | 16,388 | 5,358 to 7,623 |
| I | Word pages | 133,323 | 7,625 to 18,337 |
| J | Chapter pages | 115,484 | 18,339 to 26,418 |
| K | Links and bridges | 38,860 | 26,420 to 28,193 |
| L | Tables | 41,075 | 28,195 to 30,111 |
| M | The ledger | 659 | 30,113 to 30,159 |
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
| `src/` | the app: the data, the words, the answers, the lessons, the agent and the small server |
| `bin/` | the one command, `hebrew` |
| `web/` | the pages you see, with no framework and no build step |
| `tests/` | one test or more for each finished atom |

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

Hebrew text and tagging: Open Scriptures Hebrew Bible (CC BY 4.0). Dictionary: Strong's 1890. Glosses, Greek partners and Greek New Testament: Clear Bible MACULA (CC BY 4.0), on the SBL Greek New Testament. English: King James, American Standard (1901), Bible in Basic English, World English and Berean Standard, all free to copy. Latin: the Clementine Vulgate. Places: OpenBible.info Bible Geocoding Data (CC BY 4.0). Cross-references: OpenBible.info (CC BY). Notes on where the old copies differ: the SBL Greek New Testament's list of readings, by the Society of Biblical Literature and Logos Bible Software (CC BY 4.0), and STEPBible-Data, by Tyndale House, Cambridge (CC BY 4.0, [STEPBible.org](https://www.stepbible.org)). Reading photos of Hebrew pages, where you turn it on: Tesseract and its Hebrew data (Apache 2.0). Commits and hashes are in Part M.
