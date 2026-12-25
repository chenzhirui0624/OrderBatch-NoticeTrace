"""Local deployment checks. The fixed research corpus is tested separately."""

import http.client
import itertools
import json
import random
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from planner import sample, solve
from server import Handler, LocalHTTP


def brute(data):
    """Independently enumerate all cuts of a short sequence."""
    keys, weights, count = data["keys"], data["weights"], data["count"]
    n = len(keys)
    candidates = []
    for k in range(
        (n - 1) // count + 1, min(n, (n - 1) // count + 1 + data["slack"]) + 1
    ):
        for cuts in itertools.combinations(range(1, n), k - 1):
            ends = cuts + (n,)
            start = 0
            cost = 0
            for end in ends:
                if end - start > count:
                    break
                if keys[start:end] not in data["cached"]:
                    cost += sum(weights[start:end]) + data["setup"]
                start = end
            else:
                candidates.append((cost, k, tuple(-x for x in ends)))
    cost, _, negated = min(candidates)
    return cost, [-x for x in negated]


class PlannerTest(unittest.TestCase):
    def test_examples(self):
        for name, cost, ends in [
            ("overlap", 8, [2, 5, 6, 8]),
            ("threshold", 2, [1, 2, 3]),
            ("repeated", 7, [2, 3, 5, 7, 10]),
        ]:
            plan = solve(sample(name))["plan"]
            self.assertEqual((plan["cost"], plan["ends"]), (cost, ends))

    def test_overlap(self):
        r = solve(sample("overlap"))
        self.assertEqual(
            [r["baseline"]["cost"], r["savings"], r["plan"]["reused"]], [34, 26, 3]
        )
        self.assertEqual([g["end"] for g in r["offers"] if g["chosen"]], [2, 5, 8])

    def test_threshold(self):
        for slack, cost in enumerate([11, 11, 2, 2]):
            r = solve(dict(sample("threshold"), slack=slack))
            self.assertEqual(r["plan"]["cost"], cost)
            self.assertEqual(r["offers"][0]["minimum_slack"], 2)

    def test_tie(self):
        r = solve({"keys": list("ABC"), "count": 2, "cached": [list("AB"), list("BC")]})
        self.assertEqual(r["plan"]["ends"], [2, 3])

    def test_equal_free_cost_is_not_a_credit(self):
        r = solve({"keys": ["a"], "weights": [0], "cached": [["a"]], "setup": 0})
        self.assertEqual(r["plan"]["cost"], 0)
        self.assertEqual(r["offers"], [])

    def test_duplicate_and_oversized_cache(self):
        data = {
            "keys": ["a", "b", "a"],
            "count": 1,
            "cached": [["a"], ["a"], ["a", "b"]],
        }
        self.assertEqual(len(solve(data)["offers"]), 2)

    def test_opaque_identifiers(self):
        data = {"keys": ["甲,乙", "<b>数据</b>", "☁"], "cached": [["甲,乙"]]}
        self.assertEqual(solve(data)["input"]["keys"], data["keys"])

    def test_invalid(self):
        for bad in [
            None,
            [],
            {},
            {"keys": []},
            {"keys": [""]},
            {"keys": [" a"]},
            {"keys": ["\n"]},
            {"keys": ["a"] * 161},
            {"keys": ["a", "a"], "weights": [2, 3]},
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                solve(bad)
        for field, bad in [
            ("weights", [0]),
            ("extra", 1),
            ("keys", ["x" * 81]),
            ("count", True),
            ("count", 0),
            ("setup", -1),
            ("setup", 10**9 + 1),
            ("slack", 17),
            ("cached", ["a"]),
            ("cached", [[]]),
            ("cached", [["x"]] * 161),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                solve({**sample("overlap"), field: bad})

    def test_numeric_bounds(self):
        r = solve(
            {"keys": ["a"] * 160, "weights": [10**9] * 160, "count": 1, "setup": 10**9}
        )
        self.assertEqual(r["plan"]["cost"], 320000000000)
        self.assertEqual(r["group_limit"], 160)

    def test_against_enumeration(self):
        rng = random.Random(3721)
        for _ in range(160):
            n = rng.randint(1, 8)
            keys = rng.choices("abcd", k=n)
            prices = {c: rng.randint(0, 9) for c in "abcd"}
            cached = [
                keys[i:j]
                for i in range(n)
                for j in range(i + 1, n + 1)
                if rng.random() < 0.3
            ]
            data = {
                "keys": keys,
                "weights": [prices[x] for x in keys],
                "cached": cached,
                "count": rng.randint(1, n),
                "setup": rng.randrange(5),
                "slack": rng.randrange(5),
            }
            r = solve(data)["plan"]
            self.assertEqual((r["cost"], r["ends"]), brute(data), data)


class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = LocalHTTP(("127.0.0.1", 0), Handler)
        cls.srv.pages = {"/": (b"ok", "text/plain")}
        cls.srv.allowed = {f"127.0.0.1:{cls.srv.server_port}"}
        cls.worker = threading.Thread(
            target=cls.srv.serve_forever, args=(0.05,), daemon=True
        )
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.worker.join(2)

    def request(self, method="GET", path="/", data=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=4)
        try:
            conn.request(method, path, body=data, headers=headers or {})
            resp = conn.getresponse()
            return resp.status, resp.read(), dict(resp.getheaders())
        finally:
            conn.close()

    def post(self, data, **headers):
        return self.request(
            "POST", "/api/plan", data, {"Content-Type": "application/json", **headers}
        )

    def test_random_private_files_unavailable(self):
        for path in [
            "/study",
            "/history/",
            "/..%2Fstart.sh",
            "/work/runtime/",
            "/SHA256SUMS.txt",
            "/.git/config",
            "/app/run.py",
            "/../README.md",
        ]:
            self.assertEqual(self.request(path=path)[0], 404)

    def test_get_and_head(self):
        status, data, headers = self.request()
        self.assertEqual((status, data), (200, b"ok"))
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(self.request("HEAD")[:2], (200, b""))

    def test_foreign_host(self):
        self.assertEqual(self.request(headers={"Host": "example.org"})[0], 403)

    def test_cross_site_request(self):
        self.assertEqual(self.post(b"{}", Origin="https://example.org")[0], 403)

    def test_json_request(self):
        status, data, _ = self.post(json.dumps(sample("overlap")).encode("utf-8"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["plan"]["cost"], 8)

    def test_invalid_request(self):
        for payload in (b"[", b"null", b"\xff", b'{"keys":[]}', b"[" * 2000):
            self.assertEqual(self.post(payload)[0], 400)
        self.assertEqual(self.request("POST", "/api/plan", b"{}")[0], 415)
        self.assertEqual(self.post(b"{}", **{"Content-Length": "131073"})[0], 413)
        self.assertEqual(self.request("POST", "/nope", b"{}")[0], 404)


if __name__ == "__main__":
    unittest.main()
