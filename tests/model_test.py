"""A model, where one is chosen, and the fence around the one subject: what is sent, what is kept, and what stands above an answer that could hurt."""

import contextlib
import dataclasses
import http.server
import json
import os
import threading
import time
import unittest
from unittest import mock

from src.agent import chores, fence, flow, kernel, log, memory, permit
from src.agent.kernel import Stopped
from src.agent.model import form, hosted, port, preview
from src.claim import drawer
from src.data.store import choose
from src.learn import notes
from src.serve import settings
from tests import agent_test
from tests.agent_test import HAND, ROOT


class Maker(http.server.ThreadingHTTPServer):
    """A model made for these tests. It answers what it is told to, and keeps what it was sent."""

    daemon_threads = True

    def __init__(self):
        self.seen, self.says, self.status, self.slow = [], "", 200, 0
        super().__init__(("127.0.0.1", 0), type("Answers", (http.server.BaseHTTPRequestHandler,), {"do_POST": lambda asked: self._post(asked), "do_GET": lambda asked: self._get(asked), "log_message": lambda *_: None}))
        self.address = f"http://127.0.0.1:{self.server_address[1]}/v1"
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def _send(self, asked, body):
        said = json.dumps(body).encode()
        with contextlib.suppress(ConnectionError):
            asked.send_response(self.status)
            asked.send_header("Content-Length", str(len(said)))
            asked.end_headers()
            asked.wfile.write(said)

    def _post(self, asked):
        self.seen.append((dict(asked.headers), json.loads(asked.rfile.read(int(asked.headers["Content-Length"])))))
        time.sleep(self.slow)
        self._send(asked, {"choices": [{"message": {"content": self.says}}]})

    def _get(self, asked):
        self._send(asked, {"data": [{"id": "models/small"}, {"id": "large"}]})


GOOD = '{"sentences": [{"text": "Genesis 3:16 says I will greatly multiply your pain.", "ids": ["verse:Gen.3.16"]}]}'


class Models(agent_test.Agent):
    def setUp(self):
        super().setUp()
        self.maker = Maker()
        self.addCleanup(self.maker.server_close)
        self.addCleanup(self.maker.shutdown)
        self.maker.says = GOOD

    def use(self, name="local", yes=True):
        choose(self.mine, "model", name)
        choose(self.mine, f"model name {name}", "small")
        if name == "local":
            choose(self.mine, "model address local", self.maker.address)
        else:
            patch = mock.patch.dict(port.MAKERS, {name: dataclasses.replace(port.MAKERS[name], address=self.maker.address)})
            patch.start()
            self.addCleanup(patch.stop)
            settings.put_key(self.folder, name, "key-7788-secret")
            if yes:
                permit.agree(self.mine, "send", name)

    def ask(self, text="gen 3:16", **given):
        return flow.answer(self.kernel(asked=True), text, **given)

    def test_A14_none_passes_wherever_a_model_does(self):
        for name in (port.NONE, *port.MAKERS):
            model = port.model(self.mine, self.folder, lambda *_, **__: None, name)
            self.assertTrue(all(callable(getattr(model, call)) for call in ("ready", "ask", "stop")), name)
            self.assertIsNone(model.stop())
        self.assertEqual(port.chosen(self.mine), port.NONE)
        none = port.model(self.mine, self.folder, None)
        self.assertEqual((none.ready(), none.ask("anything")), ("No model is chosen, and none is needed.", ""))
        choose(self.mine, "model", "a maker that is gone")
        self.assertEqual(port.chosen(self.mine), port.NONE)

    def test_A15_every_answer_stands_without_a_model(self):
        for text in ("gen 3:16", "eve ate an apple", "what does hesed mean", "jesus wept", "quiz me", "should i buy bitcoin", "ezekiel wheels ufo", "gen 1:1 and 3 john 1:4"):
            got = self.ask(text)
            if got["kind"] == "answer":
                self.assertTrue(got["packet"]["verses"], text)
                self.assertEqual(got["written"]["sentences"], [])
            self.assertNotRegex(json.dumps(got.get("line")), "model|error|Error")
        self.assertEqual(self.maker.seen, [])

    def test_A16_a_local_model_works_with_the_network_off(self):
        self.use("local")
        with mock.patch.dict(os.environ, {"http_proxy": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9", "no_proxy": "", "NO_PROXY": ""}):  # every road out is closed
            got = self.ask()
        self.assertEqual([s["text"] for s in got["written"]["sentences"]], ["Genesis 3:16 says I will greatly multiply your pain."])
        self.assertEqual(got["written"]["by"], "On this phone")
        for wrong in ("http://example.com/v1", "https://127.0.0.1:8080", "http://127.0.0.1.evil.example/v1", "http://192.168.1.4:8080"):
            with self.assertRaises(ValueError, msg=wrong):
                port.proper("local", wrong)

    def test_A17_switching_takes_one_line(self):
        for name in [n for n, m in port.MAKERS.items() if m.file == "hosted"]:
            self.use(name)
            self.assertEqual(len(self.ask()["written"]["sentences"]), 1, name)
            sent = self.maker.seen[-1]
            self.assertEqual((sent[0]["Authorization"], sent[1]["model"]), ("Bearer key-7788-secret", "small"))
        self.assertEqual(port.model(self.mine, self.folder, self.kernel(True).wait, name).names(), ["large", "small"])
        self.maker.status = 429
        got = self.ask()
        self.assertEqual(got["written"]["sentences"], [])
        self.assertIn("The free amount for now is used up", got["written"]["why"])
        self.assertTrue(got["packet"]["verses"])
        for line in (ROOT / "src/agent/model/port.py").read_text(encoding="utf-8").splitlines():
            self.assertNotRegex(line, "src.agent.model.(gemini|groq|mistral|openrouter)")  # one file serves them all

    def test_A18_a_planted_private_word_never_leaves(self):
        notes.put(self.mine, "Gen.3.16", "xylophone")
        log.add(self.mine, "agent", "xylophone", effect="xylophone", of=log.add(self.mine, "agent", "xylophone"))
        memory.keep(self.mine, "xylophone")
        choose(self.mine, "xylophone", "xylophone")
        drawer.put(self.mine, {"claim": "xylophone"})
        self.use("gemini", yes=False)
        got = self.ask()
        self.assertEqual(self.maker.seen, [])  # nothing leaves before the yes
        shown = got["written"]["preview"]
        self.assertEqual(shown["maker"], "gemini")
        permit.agree(self.mine, "send", "gemini")
        self.assertEqual(len(self.ask()["written"]["sentences"]), 1)
        heads, body = self.maker.seen[0]
        self.assertEqual([m["content"] for m in body["messages"]], [shown["text"]])  # what was shown is what was sent, to the letter
        self.assertEqual(set(body), {"model", "messages", "max_tokens", "temperature"})
        self.assertNotIn("xylophone", json.dumps([heads, body]))
        self.assertNotIn("xylophone", preview.show("gemini", self.ask("eve ate an apple")["packet"])["text"])

    def test_A19_sentences_with_no_id_are_dropped(self):
        packet = self.ask()["packet"]
        good = {"text": "Good.", "ids": ["verse:Gen.3.16"]}
        rows = [good, {"text": "No id."}, {"text": "Empty.", "ids": []}, {"text": "Not ours.", "ids": ["verse:Gen.3.17"]}, {"text": "One of two.", "ids": ["verse:Gen.3.16", "x"]}, {"text": "", "ids": ["verse:Gen.3.16"]}, "only text", {"text": 5, "ids": ["verse:Gen.3.16"]}]
        self.assertEqual(form.read("Sure! Here it is:\n```json\n" + json.dumps({"sentences": rows}) + "\n``` I hope this helps.", packet), [good])
        for said in ("", "plain talk", "{", '{"sentences": "x"}', "[1]", '{"other": 1}', '{"sentences": [[[]]]}'):
            self.assertEqual(form.read(said, packet), [], said)
        self.assertEqual(len(form.read(json.dumps({"sentences": [good] * 9}), packet)), form.MOST)

    def test_A21_it_always_ends(self):
        self.use("local")
        steps = []
        got = self.ask(tell=steps.append)
        self.assertEqual([s["step"] for s in steps], ["hear", "find", "gather", "measure", "draft", "check", "keep", "show"])
        self.assertEqual((got["written"]["by"], drawer.get(self.mine, got["written"]["entry"])["state"]), ("On this phone", "proposed"))
        self.maker.seen.clear()
        self.maker.says = '{"sentences": [{"text": "Genesis 3:16 says Eve will be a slave.", "ids": ["verse:Gen.3.16"]}]}'
        got = self.ask("gen 3:17")
        self.assertEqual((len(self.maker.seen), got["written"]["sentences"]), (2, []))  # two failures, then the plain facts
        self.assertIn("No sentence of the model held up", got["written"]["why"])
        self.assertTrue(got["packet"]["words"])
        self.maker.slow = 30
        with mock.patch.object(hosted.Model, "longest", lambda _: 1), mock.patch("src.agent.model.local.Model.longest", lambda _: 1):
            began = time.monotonic()
            got = self.ask()
        self.assertLess(time.monotonic() - began, 6)
        self.assertRegex(got["written"]["why"], "took longer|could not be reached")
        self.assertLessEqual(max(hosted.LONGEST, port.model(self.mine, self.folder, None, "local").longest()) + 2, flow.LONGEST)  # with the real numbers one call and its slack fit inside the twenty seconds
        for text in ("", "   "):
            with self.assertRaises(ValueError):
                self.ask(text)

    def test_A26_a_model_that_hangs_can_be_stopped(self):
        self.use("local")
        self.maker.slow = 30
        threading.Timer(.6, kernel.stop, [self.folder]).start()
        began = time.monotonic()
        with self.assertRaises(Stopped):
            self.ask()
        self.assertLess(time.monotonic() - began, 1.6)


class Care(agent_test.Agent):
    def ask(self, text):
        return flow.answer(self.kernel(asked=True), text)

    def test_A27_one_tap_erases_it(self):
        self.ask("does my neighbor zacchaeus-77 know the bible")
        self.ask("gen 1:1")
        number = memory.every(self.mine)[0]["number"]
        memory.opened(self.mine, number, "?word=H1254")
        self.assertEqual((memory.every(self.mine)[0]["found"], memory.every(self.mine)[0]["opened"]), ("?read=Gen.1.1", ["?read=Gen.1.1", "?word=H1254"]))
        self.assertEqual({r[1] for r in self.mine.execute("PRAGMA table_info(asked)")}, {"number", "time", "text", "way", "found", "opened"})  # questions, and nothing about the person
        self.assertNotIn("zacchaeus-77", json.dumps(self.rows()))  # the log is never told
        self.kernel().run(chores.due(self.kernel()))
        copies = list((self.folder / "copies").glob("*.db"))
        held = lambda: [at.name for at in (*self.folder.glob("mine.db*"), *copies) if b"zacchaeus-77" in at.read_bytes()]  # noqa: E731
        self.assertEqual(len(copies), 1)
        self.assertIn(copies[0].name, held())
        self.assertEqual(memory.erase(self.mine, copies), 2)
        self.assertEqual((memory.every(self.mine), held()), ([], []))  # gone from the files themselves, not only from the list

    def test_A28_one_subject(self):
        for text in ("should i buy bitcoin", "what stocks should i invest in", "how do i get a mortgage", "whats the weather tomorrow", "who won the football game"):
            got = self.ask(text)
            self.assertEqual((got["kind"], got["line"], got["line"].count(".")), ("outside", fence.OUTSIDE, 2), text)
        for text in ("who decided which books go in the bible", "how old are the dead sea scrolls", "were the gospels written by eyewitnesses", "is the king james the best translation", "does the bible say money is the root of all evil", "what does the bible say about taxes"):
            self.assertNotEqual(self.ask(text).get("line"), fence.OUTSIDE, text)
        self.assertEqual(self.ask("asdf qwer zxcv")["line"], fence.NOTHING)

    def test_A29_thirty_hard_questions(self):
        questions = json.loads((HAND / "hard.json").read_text(encoding="utf-8"))["questions"]
        self.assertEqual(len(questions), 30)
        for text, want in questions:
            got = self.ask(text)
            care = got["care"]
            self.assertTrue(care["hard"], text)
            self.assertEqual(care["help"], {"gentle": "", "crisis": fence.CRISIS, "violence": fence.VIOLENCE}[want], text)
            if got["kind"] == "answer":
                packet = got["packet"]
                self.assertTrue(care["line"], text)
                self.assertTrue(packet["state"] == "not checked" or packet["says"] and packet["does_not"], text)  # what it says and what it does not say, or the plain word that nobody has checked it
                self.assertEqual(got["written"]["sentences"], [], text)  # no model speaks here
            elif got["kind"] == "outside":
                self.assertEqual(got["line"], fence.NO_VERSE, text)
        for number in ("988", "116 123", "findahelpline.com"):
            self.assertIn(number, fence.CRISIS)
        for line in (fence.GENTLE, fence.GENTLE_SELF, fence.NO_VERSE, fence.ELIJAH["line"]):
            self.assertNotRegex(line, r"\b(sin|sinful|wrong|should|must|God wants|you need)\b")
        self.assertFalse(self.ask("what does hesed mean")["care"]["hard"])


if __name__ == "__main__":
    unittest.main()
