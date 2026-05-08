# Mini Git

DAG 기반 커밋 그래프 + 위상정렬 LOG + BFS 사전순 PATH + 역색인 SEARCH.

## 핵심 구현 포인트

- **표준 정렬 API 금지**: `sorted()`, `list.sort()` 사용 안 함. `merge_sort`로 직접 구현.
- **DAG**: `Commit.parents`로 0개 이상 부모를 가지는 비순환 그래프.
- **LOG**: Kahn's 알고리즘 기반 위상정렬, 부모가 자식보다 먼저 출력.
- **PATH**: 무방향 BFS로 최단 거리 → DFS로 모든 최단 경로 열거 → 사전순 가장 작은 경로 반환.
- **SEARCH**: 역색인(`keyword/author -> commit hashes`) 사용, 전체 커밋 순회 X.

## 실행

```
python3 main.py
```

## 명령

```
INIT <user>           저장소 초기화
COMMIT <message>      커밋 (HEAD 부모로)
BRANCH <name>         브랜치 생성
SWITCH <name>         브랜치 전환
LOG [--sort-by=date|author]   부모-자식 순서 또는 정렬 출력
PATH <h1> <h2>        무방향 최단 경로 (사전순 tiebreak)
ANCESTORS <h>         모든 조상 hash
SEARCH <kw>           메시지 키워드 검색 (역색인)
SEARCH --author=<n>   작성자 검색 (역색인)
exit | quit
```
