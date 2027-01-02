// The browser's own voice and ear. Either may be missing, and then the phone's own, or the written words, do the work.

const LISTENER = globalThis.SpeechRecognition ?? globalThis.webkitSpeechRecognition;

/** The browser's own Hebrew voice, or null. Some browsers bring their list of voices a moment late. */
export async function hebrewVoice() {
  const voices = globalThis.speechSynthesis;
  if (!voices) return null;
  if (!voices.getVoices().length) await new Promise((done) => { voices.addEventListener("voiceschanged", done, { once: true }); setTimeout(done, 700); });
  return voices.getVoices().find((v) => /^(he|iw)\b/i.test(v.lang)) ?? null;
}

/** Say it. What was being said before stops. */
export function say(text, language, voice = null) {
  if (!globalThis.speechSynthesis) return;
  const words = Object.assign(new SpeechSynthesisUtterance(text), { lang: language, rate: language.startsWith("en") ? 0.95 : 0.75 });
  if (voice) words.voice = voice;
  speechSynthesis.cancel();
  speechSynthesis.speak(words);
}

/** What the browser's recognizer wrote down, or null when this browser has none. */
export function listen(language) {
  if (!LISTENER) return Promise.resolve(null);
  return new Promise((done) => {
    const ear = new LISTENER();
    ear.lang = language;
    ear.onresult = (event) => done(event.results[0][0].transcript);
    ear.onerror = ear.onend = () => done("");
    ear.start();
  });
}
