# Put it on the phone

You need the Termux app, about 1.2 GB of free space while the book builds, and a connection the first time. Nothing here costs money. It has not been tried on a real phone yet.

Open Termux and type these five lines, one at a time.

```
pkg install -y python git
git clone -b claude/gracious-gauss-qm3xwm https://github.com/mjmichaelware/Confused-Toungues.git
cd Confused-Toungues
python3 bin/hebrew load
hebrew start
```

The fourth line downloads the texts, checks them, builds the book and finds the links between verses. Leave Termux open until it says the book is ready. If it stops, type it again: what is finished is kept.

The last line opens the book in the phone's own browser, at http://127.0.0.1:8766. Nobody else on the network can reach it.

## Every day

`hebrew start` opens it and `hebrew stop` closes it. `hebrew status` says what is running. When something is wrong, `hebrew doctor` says what, and which command mends it.

Start with [lesson 1](http://127.0.0.1:8766/?lesson=1), or type something you heard in the box at the top.

## If you want more

- **Voice, and work while you sleep.** Install the Termux:API app from the place you got Termux, then type `pkg install -y termux-api`. Without it the agent cannot see how full the battery is, so it does nothing by itself. It still answers when you ask.
- **Photos of a Hebrew page.** Type `pkg install -y tesseract`, then `hebrew load` again. The photo is read on the phone and deleted.
- **Share a message with the book.** Type `hebrew receive` once. Then share any text to Termux, and its answer opens.

## Your part

What you do is kept in `~/hebrew-book/mine.db`, on the phone and nowhere else. Building the book again does not touch it. Settings has a button that saves a copy, and one that takes a copy back.
