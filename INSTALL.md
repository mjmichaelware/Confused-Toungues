# Put it on the phone

You need Termux, about 1.2 GB of free space while it builds, and a connection the first time. Nothing here costs money. Not yet tried on a phone.

```
pkg install python git
git clone -b claude/gracious-gauss-qm3xwm https://github.com/mjmichaelware/Confused-Toungues.git
cd Confused-Toungues
termux-wake-lock
python3 -m src.data
python3 -m src.link
python3 -m src.serve.server
```

The fifth command downloads the texts, checks them, and builds the book. If it stops, run it again: what is finished is kept. The sixth finds the links between verses and tests them against luck. The last one opens the book at http://127.0.0.1:8766 in the phone's own browser. Nobody else on the network can reach it. `termux-wake-lock` keeps Android from putting the job to sleep.

Next time, go to the folder and run only the last command.

To read a chapter, open http://127.0.0.1:8766/?verse=Gen.1 and tap any word. To learn from nothing, open http://127.0.0.1:8766/?lesson=1. What you do is kept in `~/hebrew-book/mine.db`, on the phone and nowhere else. Building the book again does not touch it. After a new build, run `python3 -m src.link` again too.
