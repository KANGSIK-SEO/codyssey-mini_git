"""Mini Git 단위 테스트. python -m unittest test_main"""
import unittest

from main import Repository, merge_sort


class TestMergeSort(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(merge_sort([]), [])

    def test_single(self):
        self.assertEqual(merge_sort([1]), [1])

    def test_already_sorted(self):
        self.assertEqual(merge_sort([1, 2, 3]), [1, 2, 3])

    def test_reverse(self):
        self.assertEqual(merge_sort([3, 2, 1]), [1, 2, 3])

    def test_with_key(self):
        items = [{"v": 3}, {"v": 1}, {"v": 2}]
        out = merge_sort(items, key=lambda x: x["v"])
        self.assertEqual([x["v"] for x in out], [1, 2, 3])


class TestRepository(unittest.TestCase):
    def setUp(self):
        self.r = Repository()
        self.r.cmd_init("Alice")

    def test_init_creates_main_branch(self):
        self.assertEqual(self.r.head_branch, "main")
        self.assertIn("main", self.r.branches)

    def test_commit_returns_branch_and_hash(self):
        out = self.r.cmd_commit("Initial commit")
        self.assertIn("[main", out)
        self.assertIn("Initial commit", out)

    def test_commit_without_init_fails(self):
        empty = Repository()
        self.assertIn("(error)", empty.cmd_commit("x"))

    def test_branch_from_empty_fails(self):
        # 첫 커밋 전 BRANCH 시도 → 에러
        self.assertIn("(error)", self.r.cmd_branch("feat"))

    def test_branch_and_switch(self):
        self.r.cmd_commit("c1")
        self.r.cmd_branch("feat")
        out = self.r.cmd_switch("feat")
        self.assertIn("feat", out)
        self.assertEqual(self.r.head_branch, "feat")

    def test_switch_unknown_branch(self):
        self.assertIn("Unknown branch", self.r.cmd_switch("nope"))

    def test_topological_log_order(self):
        # 부모가 자식보다 먼저 출력되어야 함
        h1 = self.r.cmd_commit("c1")
        h2 = self.r.cmd_commit("c2")
        h3 = self.r.cmd_commit("c3")
        log = self.r.cmd_log()
        # c1 의 등장 위치가 c2, c3 보다 앞
        i1 = log.find("c1"); i2 = log.find("c2"); i3 = log.find("c3")
        self.assertLess(i1, i2); self.assertLess(i2, i3)

    def test_path_self(self):
        self.r.cmd_commit("c1")
        h = next(iter(self.r.commits))
        self.assertEqual(self.r.cmd_path(h, h), f"Path: {h}")

    def test_path_linear(self):
        self.r.cmd_commit("c1"); self.r.cmd_commit("c2")
        a, b = sorted(self.r.commits.keys())
        out = self.r.cmd_path(a, b)
        self.assertIn("Path:", out)
        self.assertIn("->", out)

    def test_path_unknown_commit(self):
        self.assertIn("(error)", self.r.cmd_path("000999", "000998"))

    def test_search_keyword_uses_inverted_index(self):
        self.r.cmd_commit("Add login feature")
        self.r.cmd_commit("Fix payment bug")
        result = self.r.cmd_search_keyword("login")
        self.assertIn("Found 1 commit", result)
        self.assertIn("login", result.lower())

    def test_search_no_results(self):
        self.r.cmd_commit("c1")
        self.assertEqual(self.r.cmd_search_keyword("nonexistent"), "Found 0 commits")

    def test_ancestors_traversal(self):
        self.r.cmd_commit("c1"); self.r.cmd_commit("c2"); self.r.cmd_commit("c3")
        latest = self.r.branches["main"]
        out = self.r.cmd_ancestors(latest)
        # c1, c2 두 조상 (c3 자기 자신 제외)
        self.assertEqual(len(out.split("\n")), 2)


if __name__ == "__main__":
    unittest.main()
