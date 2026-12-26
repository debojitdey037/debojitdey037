"""Rebuild the open-source section of README.md from your GitHub pull requests."""
import json, os, re, urllib.parse, urllib.request

USER = "debojitdey037"
PER_PROJECT = 4  # PR titles shown in each row
CNCF_ORGS = {"backstage", "kubescape", "meshery", "kyverno", "dapr", "openfga", "oras-project"}
EXCLUDE = {"kjaid0341-creator/VEHICLE-MANAGEMENT-", "arnavarya001/PeakCut-Clipping"}
START, END = "<!--OSS:START-->", "<!--OSS:END-->"


def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req) as res:
        return json.load(res)


def search(state):
    q = urllib.parse.quote(f"is:pr is:public author:{USER} -user:{USER} is:{state}")
    items, page = [], 1
    while True:
        data = get(f"/search/issues?q={q}&per_page=100&page={page}")
        items += data["items"]
        if not data["items"] or len(items) >= data["total_count"]:
            return [p for p in items if repo_of(p) not in EXCLUDE]
        page += 1


def repo_of(pr):
    return pr["repository_url"].split("/repos/")[1]


def clean(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;")
    return re.sub(r"([\[\]|*_`])", r"\\\1", text)


def see_all(state):
    q = urllib.parse.quote(f"is:pr author:{USER} -user:{USER} is:{state}")
    return f"https://github.com/pulls?q={q}"


def build(merged, opened):
    projects = {}
    for pr in sorted(merged, key=lambda p: p["closed_at"], reverse=True):
        projects.setdefault(repo_of(pr), []).append(pr)

    out = [
        "## 🧩 Open-source contributions", "",
        f"**{len(merged)} merged pull requests** across {len(projects)} upstream projects. "
        f"[See all merged PRs →]({see_all('merged')})", "",
        "| Project | Merged work |", "| --- | --- |",
    ]
    for repo, prs in sorted(projects.items(), key=lambda kv: -len(kv[1])):
        owner, name = repo.split("/")
        label = name if owner.lower() == name.lower() else repo
        about = clean(get(f"/repos/{repo}").get("description") or "")
        if len(about) > 50:
            about = about[:50].rsplit(" ", 1)[0].rstrip("\\") + "…"
        if owner.lower() in CNCF_ORGS:
            about = f"{about} (CNCF)".strip()
        project = f"[**{label}**](https://github.com/{repo})" + (f" · {about}" if about else "")
        work = [f"[{clean(p['title'])}]({p['html_url']})" for p in prs[:PER_PROJECT]]
        work.append(f"**{len(prs)} merged**")
        out.append(f"| {project} | {' · '.join(work)} |")

    if opened:
        repos = {repo_of(p) for p in opened}
        picks = " · ".join(
            f"[{repo_of(p).split('/')[1]} #{p['number']}]({p['html_url']})" for p in opened[:5])
        out += ["", f"<sub>**In review right now** — {len(opened)} open PRs across "
                    f"{len(repos)} projects, including: {picks}</sub>"]
    return "\n".join(out)


def main():
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    if START not in readme or END not in readme:
        raise SystemExit(f"Add {START} and {END} to README.md first.")
    block = f"{START}\n{build(search('merged'), search('open'))}\n{END}"
    new = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: block, readme, flags=re.S)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(new)


if __name__ == "__main__":
    main()
