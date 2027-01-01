# Put it on the phone

Six commands. A phone running Termux. Nothing here is paid.

```
pkg update
pkg install python git
git clone https://github.com/mjmichaelware/Confused-Toungues.git
cd Confused-Toungues
git checkout app/full-reader
python3 -m unittest tests.step1_test
```

The last command runs the tests that exist. It does not build the database. That command is not written yet, and this page will not pretend it is.

Hold the phone awake if a later load takes long. Android kills a quiet job.
