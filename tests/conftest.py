"""An in-memory GitHub REST API for httpx.MockTransport, so GitHub tests never
touch the network."""

import base64
import json
import re
from urllib.parse import unquote

import httpx
import pytest

from linus.github import GitHub


class FakeGitHub:
    """Just enough of the REST API for publish, GitHubSource and the report."""

    def __init__(self, login: str = "maintainer") -> None:
        self.login = login
        self.repos: dict[str, dict] = {}
        self.requests: list[httpx.Request] = []
        self.fail: re.Pattern | None = None  # paths matching this answer 502
        self.remaining = 4999  # sent back as X-RateLimit-Remaining
        self.moved: dict[str, str] = {}  # old OWNER/REPO -> new, answered with a 301 like GitHub

    def add_repo(self, full: str) -> dict:
        repo = {"full_name": full, "default_branch": "main", "labels": [], "issues": [], "comments": [],
                "next": 1, "files": {}, "permissions": {"push": True}}
        self.repos[full] = repo
        return repo

    def client(self, token: str = "tok") -> GitHub:
        return GitHub(token, transport=httpx.MockTransport(self.handle), sleep=lambda s: None)

    def add_issue(self, full: str, title: str, author: str = "newdev", association: str = "NONE", *,
                  pr: bool = False, body: str = "", labels: tuple[str, ...] = (), created_at: str = "",
                  state: str = "open", merged_at: str | None = None, user_type: str = "User") -> dict:
        """An issue (or PR) opened by someone, as GitHub lists it."""
        repo = self.repos[full]
        n = repo["next"]
        item = {"number": n, "title": title, "body": body, "state": state,
                "user": {"login": author, "type": user_type}, "author_association": association,
                "labels": [{"name": name} for name in labels], "comments": 0,
                "html_url": f"https://github.com/{full}/{'pull' if pr else 'issues'}/{n}",
                "created_at": created_at or "2026-11-20T10:00:00Z"}
        if pr:
            item |= {"pull_request": {}, "merged_at": merged_at, "head": {"ref": f"pr-{n}", "sha": f"sha-{n}"},
                     "base": {"ref": "main", "sha": ""}}
        repo["next"] += 1
        repo["issues"].append(item)
        return item

    def add_comment(self, full: str, number: int, author: str, association: str, *, user_type: str = "User",
                    created_at: str = "2026-11-21T10:00:00Z", body: str = "thanks") -> dict:
        repo = self.repos[full]
        comment = {"id": len(repo["comments"]) + 1, "issue": number, "body": body, "created_at": created_at,
                   "user": {"login": author, "type": user_type}, "author_association": association}
        repo["comments"].append(comment)
        self._issue(repo, number)["comments"] += 1
        return comment

    def add_review(self, full: str, number: int, author: str, association: str, *, state: str = "COMMENTED",
                   submitted_at: str = "2026-11-21T10:00:00Z") -> dict:
        review = {"pr": number, "state": state, "submitted_at": submitted_at,
                  "user": {"login": author, "type": "User"}, "author_association": association}
        self.repos[full].setdefault("reviews", []).append(review)
        return review

    def handle(self, request: httpx.Request) -> httpx.Response:
        response = self._handle(request)
        response.headers["x-ratelimit-remaining"] = str(self.remaining)
        return response

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path, method = unquote(request.url.path), request.method
        if self.fail and self.fail.search(path):
            return httpx.Response(502, json={"message": "bad gateway"})
        body = json.loads(request.content) if request.content else {}
        q = dict(request.url.params)
        if path == "/user":
            return httpx.Response(200, json={"login": self.login})
        if path == "/user/repos" and method == "POST":
            repo = self.add_repo(f"{self.login}/{body['name']}")
            repo["created"] = body
            return httpx.Response(201, json={"full_name": repo["full_name"]})
        m = re.match(r"^/repos/([^/]+/[^/]+)(/.*)?$", path)
        if m and m.group(1) in self.moved:
            target = f"https://api.github.com/repos/{self.moved[m.group(1)]}{m.group(2) or ''}"
            return httpx.Response(301, headers={"location": target}, json={"message": "Moved Permanently"})
        if not m or m.group(1) not in self.repos:
            return httpx.Response(404, json={"message": "Not Found"})
        repo, rest = self.repos[m.group(1)], m.group(2) or ""
        return self._route(repo, method, rest, body, q)

    def _issue(self, repo: dict, number: int) -> dict:
        return next(i for i in repo["issues"] if i["number"] == number)

    def _route(self, repo, method, rest, body, q) -> httpx.Response:
        ok = lambda data, status=200: httpx.Response(status, json=data)  # noqa: E731
        if rest == "":
            if method == "PATCH":
                repo.update(body)
            return ok({"full_name": repo["full_name"], "default_branch": repo["default_branch"],
                       "permissions": repo["permissions"], "private": False,
                       "description": repo.get("description", ""), "topics": repo.get("topics", []),
                       "license": repo.get("license"), "archived": repo.get("archived", False),
                       "language": repo.get("language"), "owner": {"type": repo.get("owner_type", "User")},
                       "created_at": repo.get("created_at", "2026-06-01T00:00:00Z"),
                       "stargazers_count": repo.get("stars", 0), "forks_count": repo.get("forks", 0),
                       "html_url": f"https://github.com/{repo['full_name']}"})
        if rest == "/readme":
            if "readme" not in repo:
                return httpx.Response(404, json={"message": "Not Found"})
            path, text = repo["readme"]
            return ok({"path": path, "size": len(text.encode()), "encoding": "base64",
                       "content": base64.b64encode(text.encode()).decode()})
        if m := re.match(r"^/git/ref/heads/(.+)$", rest):
            branches = repo.setdefault("branches", {"main": "sha-main"})
            if m.group(1) not in branches:
                return httpx.Response(404, json={"message": "Not Found"})
            return ok({"ref": f"refs/heads/{m.group(1)}", "object": {"sha": branches[m.group(1)]}})
        if m := re.match(r"^/git/commits/([^/]+)$", rest):
            return ok({"sha": m.group(1), "tree": {"sha": f"tree-of-{m.group(1)}"}})
        if rest == "/git/trees" and method == "POST":
            repo.setdefault("trees", []).append(body)
            return ok({"sha": f"tree{len(repo['trees'])}"}, 201)
        if rest == "/git/commits" and method == "POST":
            repo.setdefault("commits", []).append(body)
            return ok({"sha": f"commit{len(repo['commits'])}"}, 201)
        if m := re.match(r"^/git/refs/heads/(.+)$", rest):
            if method == "DELETE":
                repo.setdefault("branches", {}).pop(m.group(1), None)
                return httpx.Response(204)
        if rest == "/git/refs" and method == "POST":
            paths = [e["path"] for e in repo["trees"][-1]["tree"]]
            if repo.get("deny_workflows") and any(p.startswith(".github/workflows/") for p in paths):
                return httpx.Response(404, json={"message": "Resource not accessible by integration"})
            repo.setdefault("branches", {"main": "sha-main"})[body["ref"].removeprefix("refs/heads/")] = body["sha"]
            return ok({"ref": body["ref"], "object": {"sha": body["sha"]}}, 201)
        if re.match(r"^/compare/[^/]+$", rest):
            return ok(repo.get("compare", {"ahead_by": 0}))
        if m := re.match(r"^/commits/([^/]+)/check-runs$", rest):
            return ok(repo.get("check_runs", {}).get(m.group(1), {"total_count": 0, "check_runs": []}))
        if rest == "/contributors":
            return ok(repo.get("contributors", []))
        if rest in ("/releases", "/tags"):
            return ok(repo.get(rest[1:], []))
        if rest == "/private-vulnerability-reporting":
            status = repo.get("pvr_status", 200)
            if status != 200:
                return httpx.Response(status, json={"message": "Must have admin rights to Repository."})
            return ok({"enabled": repo.get("pvr", False)})
        if m := re.match(r"^/pulls/(\d+)$", rest):
            item = next((i for i in repo["issues"] if i["number"] == int(m.group(1)) and "pull_request" in i), None)
            return ok(item) if item else httpx.Response(404, json={"message": "Not Found"})
        if m := re.match(r"^/pulls/(\d+)/files$", rest):
            return ok(repo.get("pr_files", {}).get(int(m.group(1)), []))
        if m := re.match(r"^/pulls/(\d+)/reviews$", rest):
            return ok([r for r in repo.get("reviews", []) if r["pr"] == int(m.group(1))])
        if m := re.match(r"^/contents/(.+)$", rest):
            if m.group(1) not in repo["files"]:
                return httpx.Response(404, json={"message": "Not Found"})
            content = base64.b64encode(repo["files"][m.group(1)].encode()).decode()
            return ok({"type": "file", "path": m.group(1), "content": content, "encoding": "base64"})
        if re.match(r"^/git/trees/[^/]+$", rest):
            if repo.get("empty"):
                return httpx.Response(409, json={"message": "Git Repository is empty."})
            return ok({"tree": [{"path": f, "type": "blob"} for f in sorted(repo["files"])],
                       "truncated": repo.get("truncated", False)})
        if rest == "/labels":
            if method == "POST":
                repo["labels"].append(body)
                return ok(body, 201)
            return ok(repo["labels"])
        if rest in ("/issues", "/pulls"):
            if method == "POST":
                item = {"number": repo["next"], "title": body["title"], "body": body.get("body"),
                        "user": {"login": self.login}, "labels": [{"name": n} for n in body.get("labels", [])],
                        "html_url": f"https://github.com/{repo['full_name']}/issues/{repo['next']}",
                        "created_at": "2026-10-12T10:00:00Z"}
                if rest == "/pulls":
                    item |= {"pull_request": {}, "head": {"ref": body["head"], "sha": body.get("sha", "")},
                             "base": {"ref": body["base"], "sha": ""}, "draft": body.get("draft", False),
                             "state": "open"}
                repo["next"] += 1
                repo["issues"].append(item)
                return ok(item, 201)
            items = repo["issues"]
            if q.get("state") in ("open", "closed"):
                items = [i for i in items if i.get("state", "open") == q["state"]]
            if rest == "/pulls":
                items = [i for i in items if "pull_request" in i]
            if "labels" in q:
                items = [i for i in items if q["labels"] in {lb["name"] for lb in i["labels"]}]
            if "creator" in q:
                items = [i for i in items if i["user"]["login"] == q["creator"]]
            if "head" in q:
                items = [i for i in items if i.get("head", {}).get("ref") == q["head"].split(":", 1)[-1]]
            return ok(items)
        if m := re.match(r"^/issues/(\d+)$", rest):
            issue = self._issue(repo, int(m.group(1)))
            issue.update(body)
            return ok(issue)
        if m := re.match(r"^/issues/(\d+)/comments$", rest):
            n = int(m.group(1))
            if method == "POST":
                comment = {"id": len(repo["comments"]) + 1, "issue": n, "body": body["body"],
                           "user": {"login": self.login}}
                repo["comments"].append(comment)
                return ok(comment, 201)
            return ok([c for c in repo["comments"] if c["issue"] == n])
        if m := re.match(r"^/issues/comments/(\d+)$", rest):
            comment = repo["comments"][int(m.group(1)) - 1]
            comment["body"] = body["body"]
            return ok(comment)
        if m := re.match(r"^/issues/(\d+)/labels(?:/(.+))?$", rest):
            issue = self._issue(repo, int(m.group(1)))
            if method == "POST":
                issue["labels"] += [{"name": n} for n in body["labels"]]
            elif method == "DELETE":
                issue["labels"] = [lb for lb in issue["labels"] if lb["name"] != m.group(2)]
            return ok(issue["labels"])
        return httpx.Response(404, json={"message": f"no route {method} {rest}"})

    def comments(self, full: str, number: int) -> list[str]:
        return [c["body"] for c in self.repos[full]["comments"] if c["issue"] == number]

    def labels_of(self, full: str, number: int) -> set[str]:
        return {lb["name"] for lb in self._issue(self.repos[full], number)["labels"]}


@pytest.fixture
def fake_github() -> FakeGitHub:
    return FakeGitHub()
