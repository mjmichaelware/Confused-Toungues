"""What belongs to the person: today's plan, the trainer, notes and switches. Read with GET and changed with POST, on this phone and nowhere else."""

from src.claim import packet
from src.data.clean import reading
from src.learn import answer_drill, bare, help, met, notes, phrase, pick, plan, ready, self_test, sound_out, speech_in, spot, store, turn
from src.read import keeper, the_name
from src.read import today as verse_of_today
from src.serve.device import speech
from src.serve.nothere import NotHere


def _verse(db, ref):
    if not db.execute("SELECT 1 FROM verse WHERE id = ? AND plane != 'greek'", (ref,)).fetchone():
        raise NotHere(f"No Hebrew verse is called {ref}.")
    return ref


def _whole(text, name):
    if not str(text).isdecimal() or len(str(text)) > 5:
        raise NotHere(f"{name} has to be a number.")
    return int(text)


def today(db, mine, asked, date):
    began = self_test.began(mine)
    return {"today": plan.today(db, mine, date), "week": plan.week(db, mine, date), "rest": plan.rest_day(mine), "done": sorted(met.lessons(mine)), "words": len(met.words(mine)),
            "offer": help.offer(mine), "method": {"began": began and began.isoformat(), "report": self_test.report(mine, date)}}


def pairs(db, mine, asked, date):
    """One sitting, or the pairs of one lesson."""
    if "lesson" in asked:
        rows = db.execute("SELECT * FROM contrast WHERE lesson = ? ORDER BY place LIMIT ?", (_whole(asked["lesson"], "The lesson"), pick.SIZE)).fetchall()
        return {"turns": [turn.show(r) for r in rows]}
    return {"turns": [turn.show(r, way) for r, way in pick.sitting(db, mine, date)], "lessons": len(met.lessons(mine))}


def mark(db, mine, asked, date):
    found = turn.mark(db, mine, asked.get("key", ""))
    if not found:
        raise NotHere("There is no such pair.")
    return found


def switches(db, mine, asked, date):
    return {"help": help.get(mine), "listening": speech.allowed(mine), "about": speech.SAYS, "bare": bare.offered(met.lessons(mine))}


def reading_now(db, mine, asked, date):
    return {"verses": ready.verses(db, mine, 6), "chapter": plan.next_chapter(db, mine), "path": [[c, c in met.names(mine, "chapter")] for c in plan.path(db)[:40]]}


def verse(db, mine, asked, date):
    """A verse to read: its words, its halves and quarters, its letters alone, its verbs, what was moved to the front, and your notes."""
    ref = _verse(db, asked.get("verse", ""))
    return packet.verse(db, ref) | {"halves": phrase.lines(db, ref), "quarters": phrase.lines(db, ref, 2), "bare": [w[0] for w in bare.words(db, ref)], "verbs": spot.verbs(db, ref), "front": spot.front(db, ref),
                                    "notes": notes.of(mine, ref), "times": (mine.execute("SELECT times_seen FROM met WHERE item = ?", ("verse:" + ref,)).fetchone() or [0])[0]}


def drill(db, mine, asked, date):
    """Verses for the verb exercise or the front exercise."""
    kind = asked.get("kind")
    if kind not in ("verb", "front"):
        raise NotHere("There is no such exercise.")
    return {"verses": spot.choose(db, kind, [v["verse"] for v in ready.verses(db, mine, 120)], 6)}


def claims(db, mine, asked, date):
    day = plan.week(db, mine, date)[0]
    return {"claims": [answer_drill.hear(db, n) for n in answer_drill.next_claims(db, mine, date, day.get("claims") or plan.CLAIMS[0])]}


def sides(db, mine, asked, date):
    return {"readings": answer_drill.two(db, _whole(asked.get("number", ""), "The claim"))}


def my_notes(db, mine, asked, date):
    return {"notes": notes.every(mine)}


def kept(db, mine, asked, date):
    """Where you left off, how you like the page, and how you say the Name."""
    return keeper.get(mine) | {"help": help.get(mine), "name": the_name.get(mine), "today": verse_of_today.verse(db, mine)}


READ = {"kept": kept, "today": today, "pairs": pairs, "mark": mark, "switches": switches, "reading": reading_now, "verse": verse, "drill": drill, "claims": claims, "sides": sides, "notes": my_notes}


def did_pair(db, mine, sent, date):
    then = turn.choose(db, mine, str(sent.get("key", "")), str(sent.get("words", "")), sent.get("clear") is True, date, "apart" if sent.get("way") == "apart" else "mixed")
    return {"back": then.isoformat()}


def did_lesson(db, mine, sent, date):
    """Your word that a lesson is done. Its words count as met from now on."""
    body = store.get(db, _whole(sent.get("number", ""), "The lesson"))
    if not body:
        raise NotHere("There is no such lesson.")
    met.see(mine, [f"lesson:{body['number']}", *(f"word:H{n}" for n in body["words"])], date)
    return {"after": body["after"], "words": len(met.words(mine))}


def did_verse(db, mine, sent, date):
    ref = _verse(db, str(sent.get("verse", "")))
    numbers = [r["lemma"] for r in db.execute("SELECT DISTINCT lemma FROM use WHERE language = 'H' AND verse = ?", (ref,))]
    met.see(mine, [f"verse:{ref}", *(f"word:H{n}" for n in numbers)], date)
    return {"words": len(met.words(mine))}


def did_chapter(db, mine, sent, date):
    chapter = str(sent.get("chapter", ""))
    if chapter not in plan.path(db):
        raise NotHere(f"No chapter is called {chapter}.")
    if sent.get("skip") is True:
        plan.skip(mine, chapter, date)
    else:
        met.see(mine, ["chapter:" + chapter], date)
    return {"next": plan.next_chapter(db, mine)}


def did_claim(db, mine, sent, date):
    number = _whole(sent.get("number", ""), "The claim")
    if not answer_drill.hear(db, number):
        raise NotHere("There is no such claim.")
    return {"back": met.set_aside(mine, f"claim:{number}", sent.get("clear") is True, date).isoformat()}


def turned(db, mine, sent, date):
    """A switch moved by the person, or the answer no thanks to an offer."""
    name = str(sent.get("name", ""))
    if name == "listening":
        speech.allow(mine, sent.get("on") is True)
    elif sent.get("asked") is True:
        help.asked(mine, name)
    else:
        help.put(mine, name, sent.get("on") is True)
    return switches(db, mine, sent, date)


def kept_page(db, mine, sent, date):
    """One setting of the page: place, size, light or the Name."""
    name, value = str(sent.get("name", "")), str(sent.get("value", ""))
    if name == "name":
        the_name.put(mine, value)
    elif name == "place" and not db.execute("SELECT 1 FROM verse WHERE id = ?", (value,)).fetchone():
        raise NotHere(f"No verse is called {value}.")
    else:
        keeper.put(mine, name, value)
    return kept(db, mine, sent, date)


def chose_rest(db, mine, sent, date):
    plan.choose_rest_day(mine, sent.get("day"))
    return {"rest": plan.rest_day(mine)}


def method(db, mine, sent, date):
    (self_test.start(mine, date) if sent.get("on") is True else self_test.stop(mine))
    return {"began": sent.get("on") is True}


def wrote(db, mine, sent, date):
    ref = _verse(db, str(sent.get("verse", "")))
    notes.put(mine, ref, str(sent.get("text", "")))
    return {"notes": notes.of(mine, ref)}


def took_out(db, mine, sent, date):
    return {"gone": notes.take_out(mine, _whole(sent.get("number", ""), "The note"))}


def say(db, mine, sent, date):
    name = the_name.get(mine)
    return sound_out.verse(db, _verse(db, str(sent["verse"])), name) if "verse" in sent else sound_out.word(reading(str(sent.get("form", "")))[:80], str(sent.get("sound", ""))[:80], name)


def heard(db, mine, sent, date):
    """What the page's recognizer or the phone's own wrote down, set beside the verse."""
    ref = _verse(db, str(sent.get("verse", "")))
    return speech_in.verse(db, ref, (str(sent["heard"]) if "heard" in sent else speech.listen(mine))[:500])


CHANGE = {"pair": did_pair, "lesson": did_lesson, "read": did_verse, "chapter": did_chapter, "claim": did_claim, "switch": turned, "page": kept_page, "rest": chose_rest, "method": method,
          "note": wrote, "note-out": took_out, "say": say, "heard": heard}
