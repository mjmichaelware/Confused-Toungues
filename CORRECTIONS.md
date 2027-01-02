# Corrections

If a page is wrong, open an issue that says which page, what it says, and what the words say instead. Each fix is dated here. Nothing is changed in silence.

| Date | What it said | What it says now | How it was found |
| --- | --- | --- | --- |
| 2027-01-02 | Atom S-009: 1,382 margin readings | 1,260 | Counting the notes in the source file. The old number could not be reproduced |
| 2027-01-02 | 37 word pages had broken King James lists, such as "all (manner, )" | Whole words only | Comparing the book's word pages with the app's |
| 2027-01-02 | In the Greek words printed without a number, chi and xi were swapped: ξαμ for χαμ | The right letters, 309 more places matched to a Greek word, and "lost in translation" moves from 0.92 to 0.93 bits | One source has the two letters the wrong way round in its whole Greek column |
| 2027-01-02 | Glosses such as "loyalti" and "virginiti" | loyalty, virginity | The source writes loyalti(es), and the end was cut off |
| 2027-01-02 | In the app, the oldest copies were said not to have Mark 16:8 | They do not have its last words | The source marks words, not verses, and the app had marked the whole verse |
| 2027-01-02 | 149 verses turn three words around, 505 repeat three in step | 238 and 599. Shuffled text gives 342 and 318, so the finding stands: in step more than luck, turned around less | The old search paired only a word's first and last place, so it missed Genesis 9:6, the book's own example. Two programs written apart now agree on every verse |
| 2027-01-02 | No fair test of whole chapters as mirrors had been run | It has been run on 895 chapters. None folds on itself better than luck; luck alone would give about 9 | Chapters folded in the middle, against the same verses in 200 other orders |
| 2027-01-02 | The public list of cross-references has every row twice | Only its database copies do. And it keeps just the first and last verse of a range, so a link to a middle verse is marked "cannot tell", never "new" | Counting the rows of the source files |
| 2027-01-02 | 4,117 strong links from the Hebrew Bible to the New Testament, 867 by luck | 4,149 and about 885 | The swapped letters above, and Greek names now told by the dictionary form |
| 2027-01-02 | BR-13: no bridge between Isaiah 6:3 and Revelation 4:8 | The same five words in the same order, found in those two verses only | Holy is too common to prove a link alone. Holy, holy, holy is not |
| 2027-01-02 | Atom G-08: 1 Samuel 1:11 holds both remember and forget | Job 11:16 does | "Do not forget" says remember |
| 2027-01-02 | Atoms K-22 and K-23 in `axes.py` | `marker.py` | A file and a folder cannot both be called axes |
| 2027-01-02 | Atom E-27: 505 in step against 236, 149 turned against 250 | 599 against 318, 238 against 342 | The mended search above. This line of the plan had been missed |
| 2027-01-02 | Atom A-23: the agent makes sound files at night | It makes the day ready without them, and the page speaks the words itself | The phone's voice can speak, but the command for it has no way to save a file |
| 2027-01-02 | Atom A-17: any maker of models | Only makers with a free amount, and a model on the phone itself | The rule of spending nothing |
| 2027-01-02 | Atom V-15: Genesis 3:16 and 4:7 sink on the English sheet of the map | They are not a dot on any sheet. The map needs two rare words, and they share one, teshuqah. The other, mashal, stands in 74 verses, past the limit of 60. The bridge page joins them by both. Ties that do vanish in English, by Hebrew numbering: Psalm 35:4 and 40:15, Ezekiel 17:24 and 21:31 | Looking the pairs up on all four sheets |
| 2027-01-02 | 483,651,651 pairs of verses | The same, counted by English verse numbers. By the Hebrew numbers the map uses there are 31,152 verses and 485,207,976 pairs | Counting the places on the map |
| 2027-01-02 | In the app, a bridge could come out wrong when several were asked for at the same moment | Each waits its turn | A test that asks for 64 at once |
| 2027-01-02 | In the app, the list of a word by who does it named the wrong one for 6,753 of 62,943 verbs. In Exodus 12:12 it had the firstborn striking | The one who strikes: the LORD | For a verb that causes something, the source keeps the one who causes it in a field of its own, and the app read the next field. Found by reading Exodus 12 for an exhibit |
| 2027-01-02 | אַתְּ was written att, הַלְלוּ hallu and הִנְנִי hinni | at, halelu, hineni | A last letter with nothing after it is heard once, and the short vowel between two of the same letter is always heard. Found by reading the exhibits |
| 2027-01-02 | Atom E-24: the difference between Proverbs 26:4 and 26:5 is four words | Four words are the same in both | Counting them |
| 2027-01-02 | Atom E-19: Daniel 7:13 and Mark 14:62 are found by the phrase score | Neither score joins the two directly. The page says they were put together by looking for the phrase | Asking both scores |
| 2027-01-02 | On the very first start, two pages opened at the same moment could fail | Both open | A browser test that failed once. Now six are opened at once, fifteen times over, in the tests |
| 2027-01-02 | The credits named the wrong copy of the cross-reference list, and the small Hebrew face as Noto Rashi | The copy is `scrollmapper/bible_databases`, and the face is Noto Serif Hebrew | Reading the name inside the font file, and each download address against the credits |
| 2027-01-02 | A list sent where a verse belongs, or an address with a letter of the value nothing in it, broke the page that got it | Both are refused in one line | A hundred thousand odd requests, and five hundred odd addresses, thrown at the book |
| 2027-01-02 | When a page broke, the file that says so could hold what you had typed | It holds where the page broke, and nothing else | A secret word planted everywhere, and every file and every line going out searched for it |

## Known and harmless

- The book's own chance test for verse links (`tools/linking.py`) drops a word when a shuffle deals it twice to one verse: about 4,600 of 177,000 words. With the fault mended, verse pairs sharing three or more rare words by luck are still 3 to 8, against 2,527 in the real text. The app's own chance test does not have the fault.
- Atom A-11 asks for 50 messy questions and atom A-29 for 30 real ones. Both lists (`tests/hand/messy.json`, `tests/hand/hard.json`) were written by the builder, not gathered from people. The 100 planted errors for atom A-20 were too.
- Every command of the phone (battery, notices, timer, voice) is played by a small program in the tests. None of it has run on a real phone.
