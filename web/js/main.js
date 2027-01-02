// The whole start of the site. Each view is fetched when it is first opened.

import { start, view } from "./router.js";

view("home", () => import("./home.js"));
view("word", () => import("./word.js"));
view("verse", () => import("./verse.js"));
view("claim", () => import("./answer.js"));
view("ask", () => import("./answer.js"));
view("find", () => import("./find.js"));
view("lesson", () => import("./lesson.js"));
view("learn", () => import("./lesson.js"));
view("train", () => import("./trainer.js"));
view("read", () => import("./reading.js"));
view("notes", () => import("./reading.js"));

start();
