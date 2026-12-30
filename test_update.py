import unittest

import update


def repo(name, *commits):
    nodes = [{"authoredDate": f"2026-12-{day}T00:00:00Z", "messageHeadline": title, "url": f"u{day}"} for day, title in commits]
    return {"name": name, "defaultBranchRef": {"target": {"history": {"nodes": nodes}}}}


def page(total):
    return (
        f"<h2>{total} contributions in 2026</h2>"
        '<td data-date="2026-01-07" id="a"></td><td data-date="2026-01-08" id="b"></td>'
        '<tool-tip for="a">No contributions on January 7th.</tool-tip><tool-tip for="b">3 contributions on January 8th.</tool-tip>'
    )


class UpdateTest(unittest.TestCase):
    def test_recent_picks_one_real_change_per_repo(self):
        repos = [
            repo("one", (20, "feat: older"), (28, "fix(ui): newer [x] (#12)"), (29, "fix(deps): bump"), (30, "chore: tidy")),
            repo("two", (29, "docs: words")),
            repo("renovate-branch-limit", (30, "feat: hidden")),
        ]
        elsewhere = [{"createdAt": "2026-12-25T00:00:00Z", "title": "[Bug]: broken", "url": "u", "repository": {"nameWithOwner": "a/b"}}]
        self.assertEqual(update.recent(repos, elsewhere), "- [newer \\[x\\]](u28), one, 28 Dec\n- [broken](u), a/b, 25 Dec")

    def test_parse_year_stops_when_the_page_does_not_add_up(self):
        days = update.parse_year(page(3), 2026)
        self.assertEqual(update.weeks(days)[:3], [0, 3, 0])
        with self.assertRaises(RuntimeError):
            update.parse_year(page(4), 2026)


if __name__ == "__main__":
    unittest.main()
