"""Run flake8-tmo on 32 popular projects, each at the commit that was its newest on December 29, 2026.

usage: python scan_projects.py > scan_projects.md   (needs flake8-tmo installed)

Use a new Python: one older than the syntax of a project cannot parse all of its files.
"""
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path

EXCLUDE = "tests,test,examples,example,docs,testing,scripts,benchmarks,benchmark,cookbook"
PROJECTS = {
    "apache/superset": "bee496ab302838a6230b627f965e5054f3a4033b",
    "getsentry/sentry": "9daf14768eedd421436cde835fde598ef6b4cb16",
    "PostHog/posthog": "91bf421c3992a75773e7b2a5194978f76b57fa22",
    "mlflow/mlflow": "e9e44f4835e3f648354723cfba41d34cd21af862",
    "dagster-io/dagster": "0706cc7f933f825ea3f66187156b1164620a7df9",
    "PrefectHQ/prefect": "8bf3b6013874753e0f6ec2883747a64369e9259b",
    "langgenius/dify": "071b28f2961ea101a2d2f62433d8ff035bca0546",
    "open-webui/open-webui": "8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4",
    "BerriAI/litellm": "3eab5fea2911a63d251f7d9a59fdee2661df22b0",
    "ray-project/ray": "7c61b6667574f3d017d5d6fb17ed84183253af35",
    "run-llama/llama_index": "84453fa82764fb8053e4ab9e32d68be486f1230d",
    "langchain-ai/langchain": "a561b67a812d4c5d4fb6fc2a108e7da8d6a1c68e",
    "langchain-ai/langgraph": "5069018864d5f07dd862dce5deceed63de5523da",
    "mem0ai/mem0": "01e71093f862b7a76d83384433f7be3a955da06e",
    "celery/kombu": "93f1a752d7d50ea26e850473edd560479a3fdfb9",
    "celery/celery": "a81ddb86eb84ee395cc776ee18caa4b226ffcfc5",
    "home-assistant/core": "373c94d9fb359549ceb48682f9a2d7804762b8bc",
    "saltstack/salt": "e25996f4fcc9b9639e6f518d04921b687a4d336e",
    "ansible-collections/community.general": "8427b628b71fea72c784b67b42d3056aefa4d4bc",
    "frappe/frappe": "a2ee06c498faeb71cebcb1ffd16c7b6ca69cd9a5",
    "netbox-community/netbox": "d0ccb7fe26ce1ce9397ea8c2a02857287a751dd1",
    "paperless-ngx/paperless-ngx": "63f3258b67a5eaebe405d8bbefd3f1ecdda133d5",
    "zulip/zulip": "f1ccab18986b911ad941f1c5567c33e926e014ae",
    "deepset-ai/haystack": "1a48575e134e80d0666cb22af7b8ffeeef4a9b61",
    "crewAIInc/crewAI": "7122963e4f05905a6c9581f8669830f362b4c5a6",
    "infiniflow/ragflow": "1bb52b867c61c113b5d909281ac341922a8ed0cd",
    "chroma-core/chroma": "de23e66316caa9edbc571427c9d9e617a8abf458",
    "feast-dev/feast": "9fecb8b0aa6866b78e7ab542c3690099609b300c",
    "great-expectations/great_expectations": "8af0e83b93a538f6a7e6438efdaa892ad2fb4f00",
    "LMCache/LMCache": "8cfce6020013085f8f28c8a1a1224fc32854d586",
    "vllm-project/vllm": "f3068dd7bc7eb2628c27b719caae32db0ee792d3",
    "sgl-project/sglang": "b65e8aa8d5a5ceb0d5c90a77297426ab99fec147",
}
# What the tool reads: the code, and the files that say which library versions a project allows.
WANTED = (".py", ".toml", ".txt", ".cfg", ".lock", "Pipfile")


def scan(project, commit, folder):
    url = f"https://codeload.github.com/{project}/tar.gz/{commit}"
    with urllib.request.urlopen(url, timeout=120) as r, tarfile.open(fileobj=r, mode="r|gz") as tar:
        for member in tar:
            if member.isfile() and member.name.endswith(WANTED):
                tar.extract(member, folder, filter="data")
    (root,) = Path(folder).iterdir()
    out = subprocess.run([sys.executable, "-P", "-m", "flake8_tmo", str(root), f"--exclude={EXCLUDE}"],
                         capture_output=True, text=True)
    if out.returncode not in (0, 1, 2):
        raise RuntimeError(f"{project}: {out.stderr}")
    reports = []
    for line in out.stdout.splitlines():
        path, row, _, text = line.removeprefix(f"{root}/").split(":", 3)
        reports.append((path, row, text.strip().split(" (for example")[0]))
    print(project, out.stderr, file=sys.stderr)
    return reports, out.returncode == 2


def run(item):
    with tempfile.TemporaryDirectory() as folder:
        return *item, *scan(*item, folder)


with ThreadPoolExecutor(4) as pool:
    results = list(pool.map(run, PROJECTS.items()))
found = [r for r in results if r[2]]
print(f"# Scan of {len(results)} projects\n\nMade by [`scan_projects.py`](scan_projects.py) with flake8-tmo "
      f"{version('flake8-tmo')} and Python {sys.version_info.major}.{sys.version_info.minor}.\n\n"
      f"**{len(found)} of {len(results)} projects have a report, {sum(len(r[2]) for r in results)} reports in all.** "
      "A report says that a call has no timeout. It does not say\nthat the call hangs in practice, and most of these "
      f"were not tried.\n\nDirectories with these names were skipped: {EXCLUDE.replace(',', ', ')}.\n\n"
      "| Project | Commit | Reports |\n|---|---|---|")
for project, commit, reports, unread in results:
    print(f"| {project} | [`{commit[:7]}`](https://github.com/{project}/tree/{commit}) | {len(reports)}"
          f"{' (not every file could be checked)' if unread else ''} |")
for project, commit, reports, _ in found:
    print(f"\n## {project}\n")
    for path, row, text in reports:
        print(f"- [`{path}:{row}`](https://github.com/{project}/blob/{commit}/{path}#L{row}) {text}")
