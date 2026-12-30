import unittest

import update


def repo(name, *commits):
    nodes = [{"authoredDate": f"2026-12-{day}T00:00:00Z", "messageHeadline": title, "url": f"u{day}"} for day, title in commits]
    return {"name": name, "defaultBranchRef": {"target": {"history": {"nodes": nodes}}}}


class UpdateTest(unittest.TestCase):
    def test_recent_picks_one_real_change_per_repo(self):
        repos = [
            repo("one", (20, "feat: older"), (28, "fix(ui): newer [x] (#12)"), (29, "fix(deps): bump"), (30, "chore: tidy")),
            repo("two", (29, "docs: words")),
            repo("renovate-branch-limit", (30, "feat: hidden")),
        ]
        elsewhere = [{"createdAt": "2026-12-25T00:00:00Z", "title": "[Bug]: broken", "url": "u", "repository": {"nameWithOwner": "a/b"}}]
        self.assertEqual(update.recent(repos, elsewhere), "- [newer \\[x\\]](u28), one, 28 Dec\n- [broken](u), a/b, 25 Dec")

    def test_parse_total_stops_when_the_page_changes(self):
        self.assertEqual(update.parse_total("<h2>\n 7,418\n contributions\n in the last year</h2>"), 7418)
        with self.assertRaises(RuntimeError):
            update.parse_total("<h2>Contribution graph</h2>")


if __name__ == "__main__":
    unittest.main()
