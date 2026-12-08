#!/usr/bin/env python3
"""Reproducible worked example: a real 3-step audit that is interrupted after step 2, then resumed.

The task is real work on real files (a copy of the 26-file public repo of the Residential Equipment
Maintenance skill): check SKILL.md frontmatter, then check every relative Markdown link.
Between the checkpoint and the resume, the files are changed behind the agent's back, the way a
teammate or another session would, so the resume has something to catch.

Usage: python3 real_test_driver.py <source-repo-folder> <scratch-folder> > transcript.md
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CP = os.path.normpath(os.path.join(HERE, "..", "save-and-resume", "scripts", "checkpoint.py"))
src, scratch = sys.argv[1], sys.argv[2]
if os.path.exists(scratch):
    shutil.rmtree(scratch)
shutil.copytree(src, scratch)
os.chdir(scratch)
subprocess.run(["git", "remote", "remove", "origin"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # copy must never push
env = dict(os.environ, SAVE_AND_RESUME_DIR=os.path.join(scratch, ".save-and-resume"))


def cli(*args, stdin=None):
    print("```text\n$ python3 scripts/checkpoint.py " + " ".join(args))
    p = subprocess.run([sys.executable, CP] + list(args), input=stdin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, env=env)
    out = p.stdout.replace(scratch, "<project>")
    print(out.rstrip() + ("\n(exit %d)" % p.returncode if p.returncode else "") + "\n```\n")
    return p.returncode, out


def md_files():
    out = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in (".git", ".save-and-resume")]
        out += [os.path.join(root, f)[2:] for f in files if f.endswith(".md")]
    return sorted(out)


def frontmatter(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm = {}
    if m:
        for line in m.group(1).splitlines():
            k = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if k:
                fm[k.group(1)] = k.group(2)
    return fm


def check_links():
    bad, total = [], 0
    for f in md_files():
        for m in re.finditer(r"\]\(([^)\s]+)\)", open(f, encoding="utf-8").read()):
            t = m.group(1).split("#")[0]
            if not t or re.match(r"^[a-z]+:", t):
                continue
            total += 1
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(f), t))):
                bad.append("%s -> %s" % (f, m.group(1)))
    return total, bad


GOAL = ("Audit the public repo copy in this folder: (1) every SKILL.md has valid frontmatter "
        "(name equals its folder name, description at most 1,024 characters); (2) every relative Markdown link resolves.")
print("""# Worked example: a real task, cut off and resumed

This is the output of `real_test_driver.py`, run on a copy of a real 29-file repository. The task is a genuine
audit (check every SKILL.md's frontmatter, then check every relative Markdown link). The driver plays both
sessions: it does the audit work, calls `checkpoint.py` exactly as an agent would, "ends" the session, changes
the repo behind its back, and then reads only what `resume` prints.

What this shows: the brief carries the goal, the user's limits (with the user's words), decisions and next
steps; the drift check names the three real changes; the journal line written after the last save is not lost.
What it does not show: a live language model reading the brief. That has not been tested yet.

Reproduce: `python3 examples/real_test_driver.py <repo-folder> <scratch-folder>`

""")
print("## Session 1: work starts\n")
print("The agent counts files first.\n")
files = [os.path.join(r, f) for r, d, fs in os.walk(".") for f in fs if ".save-and-resume" not in r and ".git" not in r.split(os.sep)]
print("Files in the repo copy: **%d**; Markdown files: **%d**.\n" % (len(files), len(md_files())))
cli("log", "--task", "audit-repo", "done", "Step 1: inventory done: %d files, %d Markdown" % (len(files), len(md_files())))

print("Step 2: frontmatter check of every SKILL.md.\n")
skills = [f for f in md_files() if os.path.basename(f) == "SKILL.md"]
findings = []
for f in skills:
    fm = frontmatter(f)
    folder = os.path.basename(os.path.dirname(f))
    desc = fm.get("description", "")
    ok = fm.get("name") == folder and 0 < len(desc) <= 1024
    findings.append("%s: name=%r folder=%r description=%d chars -> %s" % (f, fm.get("name"), folder, len(desc), "OK" if ok else "PROBLEM"))
with open("audit-findings.txt", "w") as fh:
    fh.write("\n".join(findings) + "\n")
print("```text\n" + "\n".join(findings) + "\n```\n")
cli("log", "--task", "audit-repo", "done", "Step 2: frontmatter checked in %d SKILL.md file(s); findings in audit-findings.txt" % len(skills))

print("Context is nearly full, so the agent saves a full checkpoint before it is cut off.\n")
state = {
    "goal": GOAL,
    "constraints": [
        {"text": "Read-only audit: do not edit any repo file; write findings only to audit-findings.txt", "source": "user",
         "quote": "just audit it, don't fix anything"},
        {"text": "Skip hidden folders", "source": "agent"},
    ],
    "done": ["Step 1 inventory", "Step 2 frontmatter check (%d SKILL.md file(s))" % len(skills)],
    "decisions": [{"decision": "Parse frontmatter with a small regex, no YAML library", "why": "keeps the audit dependency-free"}],
    "next_steps": ["Step 3: check every relative Markdown link in every .md file",
                   "Append the link findings to audit-findings.txt", "Report totals to the user"],
    "open_questions": ["Should anchors (#section) be checked too? Assumed no."],
    "facts_to_reverify": [{"claim": "SKILL.md frontmatter was valid", "how_to_check": "re-read the first 10 lines of each SKILL.md"}],
    "artifacts": [{"path": ".", "role": "the whole repo copy"},
                  {"path": "audit-findings.txt", "role": "findings so far"}],
}
rc, _ = cli("save", "--task", "audit-repo", "--agent", "example-agent", stdin=json.dumps(state))

print("## Interruption\n")
print("The session ends. While it is gone, another person edits the repo: they lengthen the SKILL.md description, "
      "rename examples/WORKED-EXAMPLE.md (which the README links to) and add a new CHANGELOG.md.\n")
sk = "residential-equipment-maintenance/SKILL.md"
txt = open(sk, encoding="utf-8").read()
open(sk, "w", encoding="utf-8").write(txt.replace("Residential only.", "Residential only. " + "Added by a teammate. " * 3, 1))
shutil.move("examples/WORKED-EXAMPLE.md", "examples/WORKED-EXAMPLE-v2.md")
with open("CHANGELOG.md", "w") as fh:
    fh.write("# Changelog\n\n- 2026-12-08 renamed the worked example\n")
print("A day later, the agent logs one more step of progress, then the session is cut off again before it can save.\n")
cli("log", "--task", "audit-repo", "done", "Started step 3: README.md links checked, all fine")

print("## Session 2: a fresh agent with no memory of session 1\n")
print("It is told only: \"continue the repo audit\". It runs:\n")
rc, brief = cli("resume", "--task", "audit-repo")

print("The brief tells the agent that the repo changed (SKILL.md edited, the worked example renamed, a new file), "
      "so it re-verifies step 2 (the saved facts_to_reverify entry) before it continues. Then it does step 3.\n")
findings2 = []
for f in skills:
    fm = frontmatter(f)
    desc = fm.get("description", "")
    findings2.append("%s: description=%d chars" % (f, len(desc)))
total, bad = check_links()
print("```text\nRe-checked frontmatter: " + "; ".join(findings2) + "\nRelative links checked: %d, broken: %d" % (total, len(bad)))
for b in bad:
    print("  BROKEN " + b)
print("```\n")
with open("audit-findings.txt", "a") as fh:
    fh.write("\nStep 3: %d relative links checked, %d broken\n" % (total, len(bad)) + "".join("BROKEN %s\n" % b for b in bad))
cli("log", "--task", "audit-repo", "decision", "Re-ran step 2 after drift :: SKILL.md changed since the checkpoint")
cli("save", "--task", "audit-repo", "--carry", "--agent", "example-agent", stdin=json.dumps({
    "status": "done",
    "next_steps": [],
    "done": ["Step 3: %d links checked, %d broken (re-verified step 2 first)" % (total, len(bad))],
    "artifacts": [{"path": "audit-findings.txt", "role": "final findings"}]}))
cli("list", "--task", "audit-repo")
cli("verify", "--task", "audit-repo")
