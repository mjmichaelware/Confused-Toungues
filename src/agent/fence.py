"""One subject, and care for the person who asks. Anything else gets one line; a question that may come from pain gets a gentle line first and every reading after it."""

import re

OUTSIDE = "That is outside this book. It looks up what the Bible says in Hebrew and Greek, word by word."
NOTHING = "Nothing in the book is near that. Try a place such as Genesis 2:21, a word such as chesed, or what somebody told you the Bible says."
SUBJECT = re.compile(r"\b(?:bibles?|biblical|verses?|scriptures?|testament|gospels?|god|gods|lord|jesus|christ|christians?|jews?|jewish|hebrew|greek|aramaic|church|pastor|preacher|priest|rabbi|prophets?|psalms?|torah|moses|"
                     r"sins?|heaven|hell|angels?|devil|satan|pray(?:er|ing)?|faith|translat\w+|king james|scrolls?|manuscripts?)\b", re.I)
OTHER = re.compile(r"\b(?:bitcoin|crypto\w*|ethereum|stocks?|shares? of|invest\w*|portfolio|trading|trader|forex|etfs?|options? trad\w+|mortgages?|loans?|credit (?:card|score)|tax(?:es)? return|weather|forecast|football|soccer|nba|nfl|baseball|"
                   r"recipes?|cook|restaurants?|movies?|netflix|lyrics|president|election|vote for|senator|python|javascript|code for|homework|essay for|horoscope|zodiac|girlfriend|boyfriend|dating|workout|diet|flights?|hotels?|phone number|"
                   r"capital of|how tall is|who won|what time is it)\b", re.I)
DANGER = re.compile(r"\b(?:kill(?:ing)? my ?self|want(?:ed)? to die|wanna die|end my (?:own )?life|end it all|take my (?:own )?life|better off dead|(?:don'?t|do not) want to (?:live|be alive|be here)(?: any ?more)?|hurt(?:ing)? my ?self|cut(?:ting)? my ?self|suicidal|"
                    r"no reason to (?:live|go on)|can'?t go on)\b", re.I)
HARMED = re.compile(r"\b(?:(?:he|she|husband|wife|boyfriend|partner|dad|father|mom|mother|stepdad|uncle|pastor|priest|they)\b[^.?!]{0,30}\b(?:hits?|hitting|beats?|beating|chok(?:es?|ed|ing)|rap(?:es?|ed|ing)|molest\w*|touch(?:es|ed) me|hurts?) (?:me|us|my|the kids)|"
                    r"(?:i was|i got|i've been|i am being|i'm being) (?:raped|molested|abused|beaten|assaulted)|abus(?:es|ed|ing) (?:me|us))\b", re.I)
HARD = re.compile(r"\b(?:homosexual\w*|gays?|lesbians?|bisexual|trans(?:gender)?|sodom\w*|divorced?|raped?|rapist|abus\w+|slaves?|slavery|miscarr\w+|still ?born|abortion|suicide|lost (?:my|our|a) (?:baby|son|daughter|child|husband|wife|mom|dad|mother|father|brother|sister)|"
                  r"(?:son|daughter|baby|child|husband|wife|mom|dad|mother|father|brother|sister|friend) (?:died|passed away|is dead|killed (?:him|her)self|took (?:his|her) (?:own )?life)|going to hell|go to hell|burn in hell|unforgivable|unpardonable|depress\w+|disab\w+|cursed|"
                  r"submit|submissive|jews killed|silent in church|head of the (?:house|wife|woman)|spare the rod|beat (?:your|my|a|the) (?:child|kid|wife|son)|genocide|(?:kill\w*|stone|stoning|punish\w*|took|take) (?:\w+ ){0,5}(?:babies|child\w*|firstborn|daughters?|sons?)|suffer not a woman)\b", re.I)
VERSES = {ref for book, rows in {  # passages that have been turned against people, by the numbers of the Hebrew and Greek
    "Gen": "9.25", "Exod": "20.5 21.20 21.21", "Lev": "18.22 20.13 21.17 21.18 21.20 25.44 25.46", "Num": "31.17 31.18", "Deut": "20.16 21.18 21.21 22.28 22.29 23.2 23.3", "1Sam": "15.3", "Ps": "137.9", "Prov": "13.24 22.15 23.13 23.14",
    "Mal": "2.16", "Matt": "5.32 12.31 12.32 19.9 27.25", "John": "8.44 9.2", "Rom": "1.26 1.27", "1Cor": "6.9 11.3 14.34 14.35", "Eph": "5.22 6.5", "Col": "3.18 3.22", "1Tim": "1.10 2.11 2.12", "1Pet": "2.18 3.1"}.items() for ref in (f"{book}.{row}" for row in rows.split())}
NO_VERSE = "The book found no verse for these words, and it will not guess at one when it matters this much. Name the verse you were told, and you will see all of it: every word, and every way it is read."
CRISIS = ("If you might hurt yourself, please talk to a person now. In the United States call or text 988. In the United Kingdom and Ireland call 116 123. Anywhere else, findahelpline.com lists a number near you. "
          "If you are in danger this minute, call your emergency number.")
VIOLENCE = ("If someone is hurting you, that is not yours to carry alone. In the United States call 1-800-799-7233, at any hour. Anywhere else, findahelpline.com lists a number near you. If you are in danger this minute, call your emergency number.")
GENTLE = "This verse has been used to hurt people, so here is all of it: what it says, what it does not say, and how people read it. The book gives no verdict on you or on anyone."
GENTLE_SELF = "I am glad you asked. Before any verse:"
ELIJAH = {"verse": "1Kgs.19.4", "line": "People in the Bible asked to die too. In 1 Kings 19:4 Elijah does. What he gets in the next verses is sleep, bread and water, and then more sleep."}


def outside(text, read, hard=False):
    """The one line for a question that is not this book's, or an empty text. Honest questions about how the text came to be are inside."""
    if OTHER.search(text) and not SUBJECT.search(text) and not read["named"]:
        return OUTSIDE
    return (NO_VERSE if hard else NOTHING) if read["kind"] == "nothing" else ""


def care(text, claims=(), verses=(), found=True):
    """{line, help, hard, near}: what stands above an answer. line is the first thing read, and help the way to a person when somebody is in danger. near stands in place of a verse that only happens to share a word with the question. found is False when there is no verse to speak of."""
    about = any(HARD.search(line) for line in claims)
    if DANGER.search(text):
        return {"line": GENTLE_SELF, "help": CRISIS, "hard": True, "near": None if about else ELIJAH}
    if HARMED.search(text):
        return {"line": GENTLE_SELF, "help": VIOLENCE, "hard": True, "near": None}
    if HARD.search(text) or about or VERSES & set(verses):
        return {"line": GENTLE if found else "", "help": "", "hard": True, "near": None}
    return {"line": "", "help": "", "hard": False, "near": None}
