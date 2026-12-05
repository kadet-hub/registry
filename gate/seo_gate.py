#!/usr/bin/env python3
"""The result of seo-guard for one pull request, as a check fork registrations pass (CI-5a).

Runs from the base commit's checkout in a pull_request job and reads the pull
request only through the API. Needs gh with GH_TOKEN (pull-requests and
actions read), REPO, PR and HEAD_SHA. Exits 0 when the pull request passes.
Prints no text the pull request controls, such as file or branch names.
"""

import json
import os
import re
import subprocess
import sys
import time

SEO_GUARD = ".github/workflows/seo-guard.yml"
ENTRY = re.compile(r"(?:generators|recipes)/[^/]+\.yaml")
POLL = 30  # seconds between two reads of the runs
DEADLINE = 20 * 60  # seo-guard stops itself after 10 minutes
BACKOFF = (5, 10)  # seconds before the second and third try of a read
TRANSIENT = {None, 408, 429}  # None: no HTTP status, such as a network error; 5xx as well


class ApiError(Exception):
    """A failed API read; carries the HTTP status only, never the response body."""

    def __init__(self, status):
        super().__init__(f"HTTP {status}" if status else "no HTTP response")
        self.status = status


def gh(path, paginate=False):
    """The JSON of one API path; with paginate, the items of every page."""
    cmd = ["gh", "api", *(["--paginate", "--jq", ".[]"] if paginate else []), path]
    done = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if done.returncode:
        status = re.search(r"\(HTTP (\d{3})\)", done.stderr)
        raise ApiError(int(status.group(1)) if status else None)
    try:
        return [json.loads(line) for line in done.stdout.splitlines() if line.strip()] if paginate else json.loads(done.stdout)
    except ValueError:
        raise ApiError(None) from None


class Failed(Exception):
    """A read that ends the check; its text names the read and the HTTP status."""


def read(api, sleep, what, path, paginate=False):
    """api(path), read again after BACKOFF on a transient failure; the third failure in a row ends the check."""
    for tries, wait in enumerate((*BACKOFF, None), 1):
        try:
            return api(path, paginate=True) if paginate else api(path)
        except ApiError as e:
            if not (e.status in TRANSIENT or e.status >= 500):
                raise Failed(f"reading {what} failed with {e}") from None
            if wait is None:
                raise Failed(f"reading {what} failed {tries} times, last with {e}") from None
            sleep(wait)


def kind(files):
    """The kind of change: wiring (seo-guard's workflow), entries (nothing else) or site."""
    paths = {p for f in files for p in (f["filename"], f.get("previous_filename")) if p}
    if SEO_GUARD in paths:
        return "wiring"
    return "entries" if all(ENTRY.fullmatch(p) for p in paths) else "site"


def verdict(runs, sha, repo, branch):
    """("wait" | "pass" | "fail", message) from the newest seo-guard run of this pull request's head."""
    own = [r for r in runs
           if r.get("path") == SEO_GUARD and r.get("event") == "pull_request" and r.get("head_sha") == sha
           and r.get("head_branch") == branch and (r.get("head_repository") or {}).get("full_name") == repo]
    if not own:
        return "wait", f"no seo-guard run for {sha} yet"
    run = max(own, key=lambda r: r["id"])
    if run.get("status") != "completed":
        return "wait", f"seo-guard is {run.get('status')}: {run.get('html_url')}"
    if run.get("conclusion") == "success":
        return "pass", f"seo-guard passed on {sha}: {run.get('html_url')}"
    return "fail", f"seo-guard ended with {run.get('conclusion')} on {sha}: {run.get('html_url')}; re-run it, then this check"


def decide(env, api=gh, sleep=time.sleep, clock=time.monotonic):
    """("pass" | "fail", message) for the pull request env names; a failed API read fails."""
    try:
        return judge(env, api, sleep, clock)
    except Failed as e:
        return "fail", str(e)


def judge(env, api, sleep, clock):
    repo, pr, sha = env["REPO"], env["PR"], env["HEAD_SHA"]
    if not (re.fullmatch(r"[0-9a-f]{40}", sha) and pr.isdigit() and re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", repo)):
        return "fail", "REPO, PR or HEAD_SHA is malformed"
    files = read(api, sleep, "the changed files", f"repos/{repo}/pulls/{pr}/files?per_page=100", paginate=True)
    info = read(api, sleep, "the pull request", f"repos/{repo}/pulls/{pr}")  # after the files, so a push in between shows as a moved head
    if info["head"]["sha"] != sha:
        return "fail", f"the head moved on from {sha}; the run for the new head decides"
    if len(files) != info["changed_files"]:
        return "fail", f"the API listed {len(files)} of {info['changed_files']} changed files"
    what = kind(files)
    if what == "wiring":
        return "fail", (f"this pull request changes {SEO_GUARD}, so seo-guard ran the pull request's own version; "
                        "the maintainer reviews it and merges through the admin bypass (CI-5a)")
    if what == "entries":
        return "pass", "only entries change, and the fixture build reads none"
    if (info["head"].get("repo") or {}).get("full_name") != repo:
        return "fail", "a fork pull request changes more than entries, and its seo-guard run waits for an approval maintainers do not give"
    runs = f"repos/{repo}/actions/workflows/seo-guard.yml/runs?head_sha={sha}&event=pull_request&per_page=100"
    end = clock() + DEADLINE
    while True:
        state, message = verdict(read(api, sleep, "the seo-guard runs", runs)["workflow_runs"], sha, repo, info["head"]["ref"])
        if state != "wait":
            return state, message
        if clock() >= end:
            return "fail", f"{message} after {DEADLINE // 60} minutes; re-run this check once seo-guard has finished"
        print(message, flush=True)
        sleep(POLL)


def main():
    try:
        state, message = decide(os.environ)
    except Exception as e:  # noqa: BLE001 one error line, no traceback that could carry a response body
        state, message = "fail", f"stopped on {type(e).__name__}"
    print(f"CI-5a: {message}" if state == "pass" else f"::error::CI-5a: {message}")
    return 0 if state == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
