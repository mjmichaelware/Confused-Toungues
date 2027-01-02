# Corrections

If a page is wrong, open an issue that says which page, what it says, and what the words say instead. Each fix is dated here. Nothing is changed in silence.

| Date | What it said | What it says now | How it was found |
| --- | --- | --- | --- |
| 2027-01-02 | Atom S-009: 1,382 margin readings | 1,260 | Counting the notes in the source file. The old number could not be reproduced |
| 2027-01-02 | 37 word pages had broken King James lists, such as "all (manner, )" | Whole words only | Comparing the book's word pages with the app's |
| 2027-01-02 | In the Greek words printed without a number, chi and xi were swapped: ξαμ for χαμ | The right letters, 309 more places matched to a Greek word, and "lost in translation" moves from 0.92 to 0.93 bits | One source has the two letters the wrong way round in its whole Greek column |
| 2027-01-02 | Glosses such as "loyalti" and "virginiti" | loyalty, virginity | The source writes loyalti(es), and the end was cut off |
| 2027-01-02 | In the app, the oldest copies were said not to have Mark 16:8 | They do not have its last words | The source marks words, not verses, and the app had marked the whole verse |

## Known and harmless

- The book's own chance test for verse links (`tools/linking.py`) drops a word when a shuffle deals it twice to one verse: about 4,600 of 177,000 words. With the fault mended, verse pairs sharing three or more rare words by luck are still 3 to 8, against 2,527 in the real text. The app's own chance test does not have the fault.
