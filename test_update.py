import datetime
import unittest

import update


def repo(name, description, *commits):
    nodes = [{"authoredDate": f"2026-12-{day}T00:00:00Z", "messageHeadline": title, "url": f"u{day}"} for day, title in commits]
    return {"name": name, "description": description, "defaultBranchRef": {"target": {"history": {"nodes": nodes}}}}


class UpdateTest(unittest.TestCase):
    def test_recent_picks_one_real_change_per_repo(self):
        repos = [
            repo("one", "My [x] thing.", (20, "feat: older"), (28, "fix(ui): newer"), (29, "fix(deps): bump"), (30, "chore: tidy")),
            repo("two", None, (27, "feat: words")),
            repo("three", "Docs only", (29, "docs: words")),
            repo("renovate-branch-limit", None, (30, "feat: hidden")),
        ]
        elsewhere = [{"createdAt": "2026-12-25T00:00:00Z", "__typename": "Issue", "url": "u", "repository": {"nameWithOwner": "a/b"}}]
        self.assertEqual(
            update.recent(repos, elsewhere).split("\n"),
            [
                "- **[one](u28)**, my \\[x\\] thing, updated 28 Dec",
                "- **[two](u27)**, updated 27 Dec",
                "- **[a/b](u)**, opened an issue, 25 Dec",
            ],
        )

    def test_parse_total_stops_when_the_page_changes(self):
        self.assertEqual(update.parse_total("<h2>\n 7,418\n contributions\n in the last year</h2>"), 7418)
        with self.assertRaises(RuntimeError):
            update.parse_total("<h2>Contribution graph</h2>")

    def test_weekly_counts_seven_day_blocks_back_from_the_newest_day(self):
        first = datetime.date(2025, 12, 28)
        counts = [100, 100] + [0] * 357 + [1] * 7  # 366 days: the two oldest fall outside 52 blocks
        html = "".join(
            f'<td data-date="{first + datetime.timedelta(i)}" id="contribution-day-component-{i}-0">'
            f'<tool-tip for="contribution-day-component-{i}-0">{count or "No"} contributions on a day.</tool-tip>'
            for i, count in enumerate(counts)
        )
        weeks = update.weekly(html, 207)
        self.assertEqual((len(weeks), weeks[0][1], weeks[-1][1]), (52, 0, 7))
        self.assertEqual(weeks[-1][0][-1], first + datetime.timedelta(365))
        with self.assertRaises(RuntimeError):
            update.weekly(html, 208)


if __name__ == "__main__":
    unittest.main()
