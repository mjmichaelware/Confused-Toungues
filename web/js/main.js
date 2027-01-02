// The whole start of the site. Each view is fetched when it is first opened.

import { kept } from "./keep.js";
import { start, view } from "./router.js";
import { dress } from "./size.js";
import { watch } from "./the_name.js";

view("home", () => import("./home.js"));
view("word", () => import("./word.js"));
view("verse", ({ verse }) => (verse.split(".").length > 2 ? import("./versions.js") : import("./reader.js")));
view("chapter", () => import("./chapter.js"));
view("uses", () => import("./uses.js"));
view("claim", () => import("./answer.js"));
view("ask", () => import("./ask.js"));
view("find", () => import("./find.js"));
view("lesson", () => import("./lesson.js"));
view("learn", () => import("./lesson.js"));
view("train", () => import("./trainer.js"));
view("read", () => import("./reading.js"));
view("notes", () => import("./reading.js"));
view("map", ({ map }) => (map === "time" ? import("./map/time.js") : import("./map/view.js")));
view("river", () => import("./river.js"));
view("bridge", () => import("./bridge.js"));
view("visions", () => import("./visions.js"));
view("exhibit", () => import("./frame.js"));
view("log", () => import("./log.js"));
view("settings", () => import("./settings.js"));

watch(document.getElementById("page"));
dress();
kept().then(dress);
start();
navigator.serviceWorker?.register("sw.js").catch(() => null); // without it the book still works; it only needs to be open
