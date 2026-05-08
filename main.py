"""Mini Git — DAG 기반 커밋 그래프, 위상정렬 LOG, BFS PATH, 역색인 SEARCH.

표준 정렬 API(sorted/list.sort) 사용 금지. 자체 merge sort 구현.
"""
import shlex
import time
from collections import deque


class Commit:
    __slots__ = ("hash", "message", "author", "timestamp", "parents")

    def __init__(self, hash_, message, author, timestamp, parents):
        self.hash = hash_
        self.message = message
        self.author = author
        self.timestamp = timestamp
        self.parents = parents


def merge_sort(items, key=lambda x: x):
    """직접 구현한 안정 정렬 (O(n log n) 평균/최악)."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


class Repository:
    def __init__(self):
        self.commits = {}            # hash -> Commit
        self.branches = {}           # name -> hash (or None)
        self.head_branch = None
        self.author = None
        self._counter = 0
        self.kw_index = {}           # keyword -> set[hash]
        self.author_index = {}       # author -> list[hash]

    def _new_hash(self):
        self._counter += 1
        return f"{self._counter:06x}"

    # ---------- commands ----------
    def cmd_init(self, user):
        self.commits.clear()
        self.branches.clear()
        self.kw_index.clear()
        self.author_index.clear()
        self._counter = 0
        self.author = user
        self.branches["main"] = None
        self.head_branch = "main"
        return f"Initialized repository.\nCurrent branch: main\nCurrent user: {user}"

    def cmd_commit(self, message):
        if self.head_branch is None:
            return "(error) ERR no branch (run INIT first)"
        parent = self.branches[self.head_branch]
        parents = [parent] if parent else []
        h = self._new_hash()
        c = Commit(h, message, self.author, time.time(), parents)
        self.commits[h] = c
        self.branches[self.head_branch] = h
        # update inverted indexes
        for tok in message.lower().split():
            self.kw_index.setdefault(tok, set()).add(h)
        self.author_index.setdefault(self.author, []).append(h)
        return f"[{self.head_branch} {h}] {message}"

    def cmd_branch(self, name):
        if name in self.branches:
            return f"(error) Branch already exists: {name}"
        cur = self.branches.get(self.head_branch)
        if cur is None:
            return "(error) Cannot branch from empty repo"
        self.branches[name] = cur
        return f"Created branch: {name}"

    def cmd_switch(self, name):
        if name not in self.branches:
            return f"(error) Unknown branch: {name}"
        self.head_branch = name
        return f"Switched to branch: {name}"

    # Topological order: parent before child (Kahn's). Tiebreak by hash for determinism.
    def _topo_order(self):
        in_deg = {h: 0 for h in self.commits}
        children = {h: [] for h in self.commits}
        for h, c in self.commits.items():
            for p in c.parents:
                if p in self.commits:
                    in_deg[h] += 1
                    children[p].append(h)
        ready = merge_sort([h for h, d in in_deg.items() if d == 0])
        result = []
        while ready:
            h = ready.pop(0)
            result.append(h)
            for child in merge_sort(children[h]):
                in_deg[child] -= 1
                if in_deg[child] == 0:
                    # insert in sorted position (stable)
                    placed = False
                    for i, x in enumerate(ready):
                        if child < x:
                            ready.insert(i, child); placed = True; break
                    if not placed:
                        ready.append(child)
        return result

    def cmd_log(self, sort_by=None):
        if not self.commits:
            return "(no commits)"
        if sort_by is None:
            order = self._topo_order()
        elif sort_by == "date":
            order = merge_sort(list(self.commits.keys()),
                               key=lambda h: self.commits[h].timestamp)
        elif sort_by == "author":
            order = merge_sort(list(self.commits.keys()),
                               key=lambda h: self.commits[h].author)
        else:
            return f"(error) Invalid --sort-by value: {sort_by}"
        lines = []
        # build hash -> branch tag map
        branch_tags = {}
        for bn, bh in self.branches.items():
            if bh and bh not in branch_tags:
                branch_tags[bh] = bn
        for h in order:
            c = self.commits[h]
            ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(c.timestamp))
            tag = f" [{branch_tags[h]}]" if h in branch_tags else ""
            lines.append(f"commit {h} ({c.author}, {ts}){tag}\n  {c.message}")
        return "\n".join(lines)

    def cmd_path(self, h1, h2):
        if h1 not in self.commits:
            return f"(error) Unknown commit: {h1}"
        if h2 not in self.commits:
            return f"(error) Unknown commit: {h2}"
        if h1 == h2:
            return f"Path: {h1}"
        # Build undirected adjacency from parent edges.
        adj = {h: [] for h in self.commits}
        for h, c in self.commits.items():
            for p in c.parents:
                if p in self.commits:
                    adj[h].append(p)
                    adj[p].append(h)
        # BFS for distances from h1.
        dist = {h1: 0}
        q = deque([h1])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        if h2 not in dist:
            return "No path"
        target = dist[h2]
        # Enumerate all shortest paths via DFS following dist+1 edges.
        all_paths = []
        def dfs(node, path):
            if node == h2:
                all_paths.append(list(path)); return
            if len(path) - 1 >= target:
                return
            for v in merge_sort(adj[node]):
                if dist.get(v) == dist[node] + 1:
                    path.append(v); dfs(v, path); path.pop()
        dfs(h1, [h1])
        if not all_paths:
            return "No path"
        # Pick lexicographically smallest "h1->h2->..." string.
        path_strs = merge_sort(["->".join(p) for p in all_paths])
        return f"Path: {path_strs[0]}"

    def cmd_ancestors(self, h):
        if h not in self.commits:
            return f"(error) Unknown commit: {h}"
        seen = set()
        stack = list(self.commits[h].parents)
        while stack:
            u = stack.pop()
            if u in seen or u not in self.commits:
                continue
            seen.add(u)
            stack.extend(self.commits[u].parents)
        if not seen:
            return "(no ancestors)"
        return "\n".join(merge_sort(list(seen)))

    def cmd_search_keyword(self, kw):
        results = self.kw_index.get(kw.lower(), set())
        return self._format_search(results)

    def cmd_search_author(self, name):
        results = set(self.author_index.get(name, []))
        return self._format_search(results)

    def _format_search(self, hashes):
        if not hashes:
            return "Found 0 commits"
        sorted_hashes = merge_sort(list(hashes))
        n = len(sorted_hashes)
        head = f"Found {n} commit{'s' if n > 1 else ''}:"
        body = [f"- {h}: {self.commits[h].message}" for h in sorted_hashes]
        return head + "\n" + "\n".join(body)


# ---------- CLI ----------

USAGE = """\
Commands:
  INIT <user>
  COMMIT <message>
  BRANCH <name>
  SWITCH <name>
  LOG [--sort-by=date|author]
  PATH <hash1> <hash2>
  ANCESTORS <hash>
  SEARCH <keyword>
  SEARCH --author=<name>
  exit | quit
"""


def parse_line(line):
    try:
        toks = shlex.split(line)
    except ValueError as e:
        return None, f"(error) Parse error: {e}"
    if not toks:
        return None, None
    return (toks[0].upper(), toks[1:]), None


def dispatch(repo, cmd, args):
    if cmd == "INIT":
        if len(args) != 1: return "(error) ERR wrong number of arguments for 'INIT'"
        return repo.cmd_init(args[0])
    if cmd == "COMMIT":
        if len(args) != 1: return "(error) ERR wrong number of arguments for 'COMMIT'"
        return repo.cmd_commit(args[0])
    if cmd == "BRANCH":
        if len(args) != 1: return "(error) ERR wrong number of arguments for 'BRANCH'"
        return repo.cmd_branch(args[0])
    if cmd == "SWITCH":
        if len(args) != 1: return "(error) ERR wrong number of arguments for 'SWITCH'"
        return repo.cmd_switch(args[0])
    if cmd == "LOG":
        sort_by = None
        for a in args:
            if a.startswith("--sort-by="):
                sort_by = a.split("=", 1)[1]
            else:
                return f"(error) Invalid arg: {a}"
        return repo.cmd_log(sort_by=sort_by)
    if cmd == "PATH":
        if len(args) != 2: return "(error) ERR wrong number of arguments for 'PATH'"
        return repo.cmd_path(args[0], args[1])
    if cmd == "ANCESTORS":
        if len(args) != 1: return "(error) ERR wrong number of arguments for 'ANCESTORS'"
        return repo.cmd_ancestors(args[0])
    if cmd == "SEARCH":
        if len(args) == 1 and args[0].startswith("--author="):
            return repo.cmd_search_author(args[0].split("=", 1)[1])
        if len(args) == 1:
            return repo.cmd_search_keyword(args[0])
        return "(error) ERR wrong number of arguments for 'SEARCH'"
    if cmd == "HELP":
        return USAGE
    return f"(error) ERR unknown command '{cmd}'"


def main():
    repo = Repository()
    print("mini-git v0.1 (HELP for commands)")
    while True:
        try:
            line = input("mini-git> ").strip()
        except (EOFError, KeyboardInterrupt):
            print(); break
        if not line: continue
        if line.lower() in ("exit", "quit"):
            break
        parsed, err = parse_line(line)
        if err:
            print(err); continue
        cmd, args = parsed
        try:
            print(dispatch(repo, cmd, args))
        except Exception as e:
            print(f"(error) {e}")


if __name__ == "__main__":
    main()
