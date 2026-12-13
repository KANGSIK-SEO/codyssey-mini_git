# Mini Git

DAG-based commit graph + topologically sorted LOG + BFS lexicographic PATH + inverted-index SEARCH.

## Key Implementation Points

- **No standard sorting APIs**: `sorted()` and `list.sort()` are not used. `merge_sort` is implemented from scratch.
- **DAG**: An acyclic graph where `Commit.parents` can have zero or more parents.
- **LOG**: Topological sort based on Kahn's algorithm; parents are printed before their children.
- **PATH**: Shortest distance via undirected BFS → enumerate all shortest paths via DFS → return the lexicographically smallest path.
- **SEARCH**: Uses an inverted index (`keyword/author -> commit hashes`), without traversing all commits.

## Run

```
python3 main.py
```

## Commands

```
INIT <user>           Initialize repository
COMMIT <message>      Commit (parented to HEAD)
BRANCH <name>         Create branch
SWITCH <name>         Switch branch
LOG [--sort-by=date|author]   Print in parent-child order or sorted
PATH <h1> <h2>        Undirected shortest path (lexicographic tiebreak)
ANCESTORS <h>         All ancestor hashes
SEARCH <kw>           Search messages by keyword (inverted index)
SEARCH --author=<n>   Search by author (inverted index)
exit | quit
```
