import re
import subprocess
import sys


COAUTHOR = re.compile(rb"^[ \t]*co-authored-by[ \t]*:.*(?:\n|$)", re.I | re.M)


def git(*args, data=None):
    return subprocess.run(
        ["git", "--no-replace-objects", *args], input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def clean(base, stages):
    if not stages or not all(
        re.fullmatch(rb"[0-9a-f]{40}|[0-9a-f]{64}", sha) for sha in [base, *stages]
    ):
        raise ValueError("supply the full starting SHA and each stage SHA in order")
    branch = git("symbolic-ref", "HEAD").strip()
    if git("rev-parse", "HEAD").strip() != stages[-1]:
        raise ValueError("HEAD is not the last recorded stage")

    previous = base
    commits = []
    for stage in stages:
        headers, message = git("cat-file", "commit", stage).split(b"\n\n", 1)
        if re.findall(rb"^parent (.+)$", headers, re.M) != [previous]:
            raise ValueError("recorded stages do not form a linear chain from START_SHA")
        commits.append((headers, message))
        previous = stage

    first = next(
        (index for index, (_, message) in enumerate(commits) if COAUTHOR.search(message)), None
    )
    if first is None:
        print("Co-authors: none")
        return
    if git("for-each-ref", "--contains", stages[first], "--format=%(refname)", "refs/remotes/"):
        raise ValueError("a remote-tracking ref contains the affected commits")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("uncommitted changes")

    updated = stages[:first]
    for headers, message in commits[first:]:
        if re.search(rb"^gpgsig(?:-sha256)? ", headers, re.M):
            raise ValueError("rewriting would invalidate a signed commit")
        parent = updated[-1] if updated else base
        headers = re.sub(rb"^parent .+$", b"parent " + parent, headers, flags=re.M)
        cleaned = COAUTHOR.sub(b"", message)
        if not cleaned.strip():
            raise ValueError("cleanup would leave an empty commit message")
        payload = headers + b"\n\n" + cleaned
        updated.append(git("hash-object", "-w", "-t", "commit", "--stdin", data=payload).strip())

    if git("symbolic-ref", "HEAD").strip() != branch:
        raise ValueError("branch changed during verification")
    git("update-ref", "-m", "shippy: remove stage co-author trailers", branch, updated[-1], stages[-1])
    print("Co-authors: removed; stage SHAs:", *(sha.decode() for sha in updated))


if __name__ == "__main__":
    try:
        base, *stages = (sha.encode() for sha in sys.argv[1:])
        clean(base, stages)
    except (ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Co-authors: BLOCKED ({error})")
