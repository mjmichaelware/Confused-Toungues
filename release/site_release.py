"""The public site goes out one way, through the tests, and comes back in a minute.

python3 -m release.site_release out REMOTE BRANCH     build it and put it on a branch of a repository that a free host serves
python3 -m release.site_release back REMOTE BRANCH    put the one before it back

Each release is one commit with no history behind it: the pages and the data of the same day, together. The last three are kept, as tags.
"""

import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from release import checklist, tested, version
from src.data import fetch, number
from src.serve import export

KEPT, FILE = 3, "edition.json"
NEVER = re.compile(r"^(main|master|develop|trunk|claude/.*|app/.*)$")


class Refused(Exception):
    """A reason not to publish, in words."""


def git(folder, *words, fine=False):
    done = subprocess.run(["git", *words], cwd=folder, capture_output=True, text=True, check=False)
    if done.returncode and not fine:
        raise Refused(f"git {words[0]}: {(done.stderr or done.stdout).strip()[-300:]}")
    return done.stdout.strip() if not done.returncode else ""


def gate(root=tested.ROOT):
    """Nothing, or the first reason why it may not go out."""
    if not tested.passed(root):
        raise Refused("The tests have not passed on these very files. Run: python3 -m tests")
    if number.read(fetch.home() / "links") != version.DATA:
        raise Refused("The data on this machine is not the data this program goes with.")
    if left := checklist.unsigned(root / "release" / "checklist.md"):
        raise Refused(f"{len(left)} lines of release/checklist.md wait for a person. The first: {left[0]}")


def room():
    """A small repository of its own, away from the book's, so that the site never mixes with it"""
    folder = fetch.home() / "site"
    if not (folder / ".git").exists():
        folder.mkdir(parents=True, exist_ok=True)
        git(folder, "init", "-q")
    return folder


def ours(folder, remote, branch):
    """The commit on that branch now. A branch that holds anything but a site made here is left alone."""
    if NEVER.match(branch):
        raise Refused(f"{branch} holds the book itself. Name a branch for the site, such as site.")
    there = git(folder, "ls-remote", "--heads", remote, f"refs/heads/{branch}").split("\t")[0]
    if there:
        git(folder, "fetch", "-q", "--depth=1", "--no-tags", remote, f"refs/heads/{branch}")
        if not git(folder, "cat-file", "-p", f"{there}:{FILE}", fine=True):
            raise Refused(f"The branch {branch} holds something this program did not make, so it was not touched.")
    return there


def releases(folder, remote, kind="site"):
    """[(tag, commit)], oldest first"""
    rows = [line.split("\t") for line in git(folder, "ls-remote", "--tags", remote, f"refs/tags/{kind}-*").splitlines()]
    return sorted((name.removeprefix("refs/tags/"), commit) for commit, name in rows if not name.endswith("^{}"))


def push(folder, remote, branch, before, commit, *more):
    """All of it or none, and only if nobody changed the branch since it was looked at"""
    git(folder, "push", "-q", "--atomic", f"--force-with-lease=refs/heads/{branch}:{before}", remote, f"+{commit}:refs/heads/{branch}", *more)


def out(remote, branch, make=export.build, say=print, kind="site"):
    gate()
    folder = room()
    before = ours(folder, remote, branch)
    with tempfile.TemporaryDirectory(dir=fetch.home()) as made:
        files, size, _ = make(Path(made) / "site")
        tag = time.strftime(f"{kind}-%Y%m%d-%H%M%S", time.gmtime())
        (Path(made) / "site" / FILE).write_text(json.dumps({"code": version.CODE, "data": version.DATA, "tag": tag, "tests": tested.passed()["tests"]}), encoding="utf-8")
        (Path(made) / "site" / ".nojekyll").touch()  # the host serves the files as they are
        tree = ("--git-dir", str(folder / ".git"), "--work-tree", str(Path(made) / "site"))
        git(folder, *tree, "add", "--all", "--force", ".")
        commit = git(folder, "-c", "user.name=Confused Tongues", "-c", "user.email=site@localhost", "commit-tree", git(folder, *tree, "write-tree"), "-m", f"{kind.capitalize()}: program {version.CODE}, data {version.DATA}")
    old = [name for name, _ in releases(folder, remote, kind)][:1 - KEPT]
    push(folder, remote, branch, before, commit, f"{commit}:refs/tags/{tag}", *(f":refs/tags/{name}" for name in old))
    _tidy(folder, tag, commit, old)
    say(f"{files:,} files, {size / 1e6:,.0f} MB, are on {branch} as {tag}.")
    return tag


def _tidy(folder, tag, commit, old):
    """Keep the same three here, so that going back needs no download, and let go of the rest"""
    git(folder, "tag", "-f", tag, commit)
    for name in old:
        git(folder, "tag", "-d", name, fine=True)
    git(folder, "read-tree", "--empty")
    git(folder, "gc", "-q", "--prune=now")


def back(remote, branch, say=print):
    """The release before the one that shows now. Nothing is built, so it takes no longer than the connection does."""
    folder = room()
    now, kept = ours(folder, remote, branch), releases(folder, remote)
    at = next((k for k, (_, commit) in enumerate(kept) if commit == now), len(kept))
    if at == 0 or not kept:
        raise Refused("There is no release before this one.")
    tag, commit = kept[at - 1]
    if not git(folder, "cat-file", "-t", commit, fine=True):
        git(folder, "fetch", "-q", "--depth=1", "--no-tags", remote, f"refs/tags/{tag}")
    push(folder, remote, branch, now, commit)
    say(f"{branch} shows {tag} again.")
    return tag


def main(words):
    does = {"out": out, "back": back}
    if len(words) != 3 or words[0] not in does:
        print(__doc__)
        return 2
    try:
        does[words[0]](*words[1:])
    except Refused as err:
        print(f"Not published. {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
