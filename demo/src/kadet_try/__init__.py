"""The demo of https://kadet-hub.org/try/ (CAT-85). Standard library only.

Usage: kadet-try [--manifests]

Compiles the uptime-kuma recipe with Kapitan and prints the manifests, then asks
for another size of its data volume, compiles again and prints what changed.
--manifests prints the manifests alone, for kubectl. Runs in a throwaway
container of Kapitan's image and writes to a temporary directory.
"""

import difflib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

RECIPE = "ghcr.io/kadet-hub/recipes/uptime-kuma:1.0.1@sha256:dfa63d2f7c6eb147ca0ea28d8f5d5f0f1bb2a5cba4fac9ba5bbe3fbc8d7a51d8"
HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = "inventory/targets/uptime-kuma.yml"
SIZE = "                storage: "


def say(text=""):
    print(text, file=sys.stderr, flush=True)


def get(url, digest=None, **headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as response:
        data = response.read()
    if digest and "sha256:" + hashlib.sha256(data).hexdigest() != digest:
        sys.exit(f"kadet-try: {url} does not have the digest {digest}")
    return data


def pull(source, directory):
    """Unpack the layer of an OCI artifact, checked against the digest in its pin. Kapitan's image lacks oras for its own fetch."""
    repository, digest = re.fullmatch(r"ghcr\.io/([^:@]+):[^@]+@(sha256:[0-9a-f]{64})", source).groups()  # ty: ignore[missing-union-attribute]
    say(f"Fetching {source}")
    token = json.loads(get(f"https://ghcr.io/token?scope=repository:{repository}:pull"))["token"]
    registry, login = f"https://ghcr.io/v2/{repository}", {"Authorization": f"Bearer {token}"}
    manifest = json.loads(get(f"{registry}/manifests/{digest}", digest, Accept="application/vnd.oci.image.manifest.v1+json", **login))
    layer = manifest["layers"][0]["digest"]
    with tarfile.open(fileobj=io.BytesIO(get(f"{registry}/blobs/{layer}", layer, **login))) as tar:
        tar.extractall(directory, filter="data")


def compiled(project):
    """Compile the project; {path: text} of the files it wrote."""
    done = subprocess.run(["kapitan", "compile"], check=False, cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if done.returncode:
        sys.exit(f"{done.stdout}\nkadet-try: kapitan compile exited with status {done.returncode}")
    files = {}
    for directory, _, names in os.walk(os.path.join(project, "compiled")):
        for name in names:
            path = os.path.join(directory, name)
            with open(path, encoding="utf-8") as f:
                files[os.path.relpath(path, project)] = f.read()
    return dict(sorted(files.items()))


def ask():
    try:
        return input("Another size for the data volume, such as 5Gi, or Enter to quit: ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def main():
    alone = sys.argv[1:] == ["--manifests"]
    if sys.argv[1:] and not alone:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as project:
        shutil.copytree(os.path.join(HERE, "project"), project, dirs_exist_ok=True)
        recipe = os.path.join(project, "inventory", "classes", "recipes", "uptime-kuma")
        pull(RECIPE, recipe)
        with open(os.path.join(recipe, "init.yml"), encoding="utf-8") as f:
            # The generators the recipe pins.
            for source, path in re.findall(r"source: (ghcr\.io/\S+)\n\s+output_path: (\S+)", f.read()):
                pull(source, os.path.join(project, path))
        before = compiled(project)
        if alone:
            print("---\n".join(before.values()), end="")
            return
        with open(os.path.join(project, TARGET), encoding="utf-8") as f:
            target = f.read()
        say(f"\n# {TARGET}\n{target}")
        for path, text in before.items():
            say(f"# {path}\n{text}")
        while size := ask():
            with open(os.path.join(project, TARGET), "w", encoding="utf-8") as f:
                # json.dumps: YAML reads the quoted value as a string, whatever was typed.
                f.writelines(SIZE + json.dumps(size) + "\n" if line.startswith(SIZE) else line for line in target.splitlines(True))
            after = compiled(project)
            for path, text in after.items():
                say("".join(difflib.unified_diff(before[path].splitlines(True), text.splitlines(True), path, path, n=2)))
            before = after
