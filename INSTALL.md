# Put it on the phone

You need Termux, about 1.2 GB of free space while it builds, and a connection the first time. Nothing here costs money. Not yet tried on a phone.

```
pkg install python git
git clone -b claude/gracious-gauss-qm3xwm https://github.com/mjmichaelware/Confused-Toungues.git
cd Confused-Toungues
termux-wake-lock
python3 -m src.data
```

The last command downloads the texts, checks them, and builds the book. If it stops, run it again: what is finished is kept. `termux-wake-lock` keeps Android from putting the job to sleep.
