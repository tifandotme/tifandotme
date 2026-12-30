#!/usr/bin/env python3
"""Writes README.md and images/ from public GitHub data. Standard library only.

Run it with: GITHUB_TOKEN=$(gh auth token) python3 update.py
"""

import datetime
import json
import os
import pathlib
import re
import urllib.request

USER = "tifandotme"
FIRST_YEAR = 2022
RECENT_LINES = 4
# Public repos that never get a line under the chart. Their stars and code still count.
NEVER_SHOW = {USER, "renovate-branch-limit"}

ROOT = pathlib.Path(__file__).parent
# Text, total and baseline colours, from tifan.me
COLORS = {"light": ("#0d0d0d", "#6e6e77", "#cccccc"), "dark": ("#d9d9d9", "#888891", "#3d444d")}
# Instrument Serif outlines (width, path) at 1000 units per em. GitHub blocks fonts in images.
GLYPHS = {
    "0": (460, "M230 -9Q172 -9 128.0 40.0Q84 89 60.0 173.0Q36 257 36 361Q36 465 60.0 548.5Q84 632 128.0 681.0Q172 730 230 730Q288 730 331.5 681.0Q375 632 399.5 548.5Q424 465 424 361Q424 257 399.5 173.0Q375 89 331.5 40.0Q288 -9 230 -9ZM230 18Q293 18 322.5 103.0Q352 188 352 361Q352 534 322.5 618.5Q293 703 230 703Q167 703 137.5 618.5Q108 534 108 361Q108 188 137.5 103.0Q167 18 230 18Z"),
    "1": (249, "M20 0Q5 0 5 11Q5 22 18 23L57 27Q78 29 85.5 37.0Q93 45 93 66V660Q93 677 83.5 682.5Q74 688 59 686L23 682Q5 681 5 695Q5 706 21 709Q74 718 99.0 726.5Q124 735 136 735Q157 735 157 713V66Q157 45 164.5 37.0Q172 29 193 27L226 23Q239 22 239 11Q239 0 224 0Z"),
    "2": (404, "M38 0Q20 0 20 13Q20 20 27 31L147 214Q222 328 255.5 410.5Q289 493 289 562Q289 624 263.5 657.0Q238 690 190 690Q142 690 103.0 656.5Q64 623 53 550Q50 534 38 534Q23 534 25 554Q32 620 59.5 658.5Q87 697 126.0 713.5Q165 730 205 730Q274 730 317.5 688.5Q361 647 361 573Q361 521 336.5 466.5Q312 412 269.5 347.5Q227 283 172 200L94 82Q88 73 93.5 66.5Q99 60 109 60H216Q254 60 279.0 68.5Q304 77 319.0 100.5Q334 124 342 168L351 215Q354 228 366 228Q380 228 378 211L366 23Q364 0 341 0Z"),
    "3": (371, "M135 -9Q83 -9 51.5 10.0Q20 29 20 60Q20 77 30.0 86.5Q40 96 56 96Q75 96 81.0 84.0Q87 72 90.0 57.0Q93 42 103.5 30.0Q114 18 141 18Q198 18 233.5 71.5Q269 125 269 212Q269 405 159 405Q119 405 91 386Q75 374 67 383Q61 393 75 407L147 475Q191 516 211.0 550.0Q231 584 231 618Q231 655 214.5 675.5Q198 696 169 696Q131 696 105.0 668.0Q79 640 71 591Q69 576 56 576Q42 576 44 594Q51 656 90.5 693.0Q130 730 188 730Q238 730 268.5 702.5Q299 675 299 629Q299 550 170 461L147 445Q143 442 144.5 438.5Q146 435 151 436Q168 441 185 441Q231 441 266.0 415.0Q301 389 321.0 342.5Q341 296 341 236Q341 188 324.0 144.0Q307 100 278.0 65.5Q249 31 212.0 11.0Q175 -9 135 -9Z"),
    "4": (393, "M170 0Q155 0 155 11Q155 22 168 23L211 29Q232 32 238.5 39.5Q245 47 245 66V196Q245 210 231 210H29Q10 210 10 227Q10 232 12.5 237.5Q15 243 19 252L259 710Q263 720 275 720H295Q313 720 304 703L64 280Q57 266 72 266H231Q245 266 245 280V476Q245 485 255 492L292 513Q299 517 304.0 514.5Q309 512 309 504V280Q309 266 323 266H367Q379 266 379 254V222Q379 210 367 210H323Q309 210 309 196V66Q309 45 315.5 38.0Q322 31 343 27L366 23Q379 20 379 11Q379 0 364 0Z"),
    "5": (382, "M132 -9Q105 -9 76.5 -1.0Q48 7 29.0 23.0Q10 39 10 62Q10 77 19.0 86.5Q28 96 43 96Q60 96 67.5 84.0Q75 72 81.0 57.0Q87 42 100.5 30.0Q114 18 143 18Q175 18 205.5 36.5Q236 55 256.5 97.0Q277 139 277 208Q277 303 232.0 354.5Q187 406 79 415Q64 417 67 431L120 707Q123 720 135 720H292Q309 720 316.5 726.5Q324 733 329.0 739.0Q334 745 342 745Q350 745 351.5 738.5Q353 732 351 724L336 672Q333 660 321 660H156Q144 660 141 647L112 494Q109 480 124 479Q203 470 252.5 434.5Q302 399 325.5 345.5Q349 292 349 229Q349 154 316.5 100.5Q284 47 234.5 19.0Q185 -9 132 -9Z"),
    "6": (404, "M206 -9Q156 -9 117.5 25.0Q79 59 57.5 120.0Q36 181 36 261Q36 343 59.5 420.5Q83 498 125.0 562.0Q167 626 222.5 670.0Q278 714 342 729Q352 731 356.5 727.0Q361 723 361 717Q361 707 350 704Q262 675 208.0 610.5Q154 546 128 442Q126 435 129.5 432.5Q133 430 139 434Q170 456 212 456Q259 456 296.0 426.5Q333 397 354.5 346.0Q376 295 376 229Q376 164 353.0 109.5Q330 55 291.5 23.0Q253 -9 206 -9ZM204 18Q255 18 279.5 68.5Q304 119 304 224Q304 331 281.0 381.0Q258 431 208 431Q102 431 102 218Q102 18 204 18Z"),
    "7": (364, "M99 0Q83 0 88 15L311 644Q316 660 300 660H78Q62 660 54.0 654.0Q46 648 41.0 641.5Q36 635 28 635Q20 635 18.5 641.5Q17 648 19 656L34 708Q37 720 49 720H346Q360 720 360 708Q360 700 352 675L138 11Q135 0 124 0Z"),
    "8": (433, "M215 -9Q157 -9 115.0 17.5Q73 44 50.5 85.5Q28 127 28 172Q28 234 63.0 282.5Q98 331 162 365Q168 368 168.0 372.5Q168 377 163 381Q107 419 80.0 467.5Q53 516 53 564Q53 614 77.5 651.0Q102 688 142.0 709.0Q182 730 229 730Q274 730 310.0 709.5Q346 689 367.0 653.5Q388 618 388 573Q388 521 356.0 476.5Q324 432 271 403Q265 400 265.0 395.5Q265 391 271 387Q344 341 374.5 292.5Q405 244 405 186Q405 130 380.0 86.0Q355 42 312.0 16.5Q269 -9 215 -9ZM226 415Q239 406 252 416Q290 443 309.5 485.0Q329 527 329 576Q329 634 303.5 668.5Q278 703 227 703Q175 703 143.5 672.0Q112 641 112 590Q112 560 120.5 531.0Q129 502 154.0 473.5Q179 445 226 415ZM217 18Q277 18 311.5 54.0Q346 90 346 151Q346 202 327.5 238.5Q309 275 278.0 302.5Q247 330 207 353Q194 362 181 353Q89 290 89 169Q89 131 101.0 96.0Q113 61 141.0 39.5Q169 18 217 18Z"),
    "9": (402, "M90 -8Q80 -10 75.5 -6.0Q71 -2 71 4Q71 13 82 18Q159 47 209.0 115.5Q259 184 278 302Q280 310 276.0 312.0Q272 314 266 309Q235 285 190 285Q143 285 106.0 314.0Q69 343 47.5 392.5Q26 442 26 502Q26 563 49.0 614.5Q72 666 110.5 698.0Q149 730 196 730Q247 730 285.0 696.0Q323 662 344.5 601.5Q366 541 366 460Q366 336 328.5 237.5Q291 139 228.5 76.0Q166 13 90 -8ZM98 507Q98 310 191 310Q242 310 268.0 363.0Q294 416 294 513Q294 606 269.5 654.5Q245 703 195 703Q98 703 98 507Z"),
    ",": (217, "M76 -156Q65 -167 57 -160Q48 -153 60 -141Q89 -112 101.0 -87.0Q113 -62 113 -35Q113 -19 105.0 -10.5Q97 -2 87.0 5.0Q77 12 69.0 21.5Q61 31 61 49Q61 69 74.5 82.5Q88 96 109 96Q134 96 148.5 78.0Q163 60 163 29Q163 -24 138.5 -73.5Q114 -123 76 -156Z"),
}

# isFork, isArchived and privacy are filtered here, so a repo that goes private drops out.
QUERY = """
query($user: String!) {
  user(login: $user) {
    id
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      pageInfo { hasNextPage }
      nodes {
        name
        stargazerCount
        languages(first: 100) { edges { size node { name } } }
      }
    }
  }
  prs: search(type: ISSUE, query: "author:USER is:pr is:public") { issueCount }
  merged: search(type: ISSUE, query: "author:USER is:pr is:merged is:public") { issueCount }
  issues: search(type: ISSUE, query: "author:USER is:issue is:public") { issueCount }
  elsewhere: search(type: ISSUE, first: 1, query: "author:USER -user:USER is:public sort:created-desc") {
    nodes {
      ... on Issue { title url createdAt repository { nameWithOwner } }
      ... on PullRequest { title url createdAt repository { nameWithOwner } }
    }
  }
}
""".replace("USER", USER)

# shortcut: a feature or fix older than your last 100 commits in a repo is missed, page the history then
COMMITS = """
query($user: String!, $id: ID!) {
  user(login: $user) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, isArchived: false, privacy: PUBLIC) {
      nodes {
        name
        defaultBranchRef {
          target { ... on Commit { history(first: 100, author: {id: $id}) { nodes { messageHeadline url authoredDate } } } }
        }
      }
    }
  }
}
"""


def fetch(url, body=None):
    headers = {"User-Agent": USER}
    if body:
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
        body = json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=30) as response:
        return response.read().decode()


def graphql(query, **variables):
    result = json.loads(fetch("https://api.github.com/graphql", {"query": query, "variables": variables}))
    if "errors" in result:
        raise RuntimeError(result["errors"])
    return result["data"]


def parse_year(html, year):
    """Returns {date: count} for one year of the public contribution graph."""
    dates = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", html):
        date = re.search(r'data-date="([\d-]+)"', cell)[1]
        dates[re.search(r'\bid="([^"]+)"', cell)[1]] = date
    days = {}
    for cell, label in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([^<]*)<', html):
        if cell in dates and dates[cell].startswith(str(year)):
            count = label.split()[0].replace(",", "")
            days[dates[cell]] = 0 if count == "No" else int(count)
    # GitHub can change this page at any time. Stop then, so the last good README stays up.
    total = int(re.search(r"([\d,]+)\s+contributions?\s+in", html)[1].replace(",", ""))
    if not days or sum(days.values()) != total:
        raise RuntimeError(f"{year}: read {sum(days.values())} contributions, GitHub says {total}")
    return days


def weeks(days):
    counts = [0] * 53
    for date, count in days.items():
        counts[(datetime.date.fromisoformat(date).timetuple().tm_yday - 1) // 7] += count
    return counts


def text(value, x, y, size, fill, right=False):
    scale = size / 1000
    if right:
        x -= sum(GLYPHS[char][0] for char in value) * scale
    paths = []
    for char in value:
        width, path = GLYPHS[char]
        paths.append(f'<path transform="translate({x:.1f} {y:.1f}) scale({scale} -{scale})" d="{path}"/>')
        x += width * scale
    return f'<g fill="{fill}">{"".join(paths)}</g>'


def chart(years, ink, muted, line):
    """Draws one row of weekly bars per year, newest first, all on the same scale."""
    rows = [(year, weeks(days), sum(days.values())) for year, days in sorted(years.items(), reverse=True)]
    scale = 210 / max(max(counts) for _, counts, _ in rows)
    y, out = 0, []
    for year, counts, total in rows:
        y += max(56, max(counts) * scale + 22)
        out.append(text(str(year), 0, y, 36, ink))
        for week, count in enumerate(counts):
            if count:
                height = max(count * scale, 2)
                out.append(f'<rect x="{100 + week * 11.8:.1f}" y="{y - height:.1f}" width="8" height="{height:.1f}" fill="{ink}"/>')
        out.append(f'<path d="M100 {y + 1.5:.1f}H725" stroke="{line}"/>')
        out.append(text(f"{total:,}", 846, y, 36, muted, right=True))
    height = round(y + 8)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="846" height="{height}" viewBox="0 0 846 {height}" role="img">'
        f"<title>Contributions per week since {rows[-1][0]}</title>{''.join(out)}</svg>\n"
    )


def clean(title):
    """Drops 'fix(scope):', '[Bug]:' and a trailing '(#12)' or '(ABC-12)', then escapes Markdown."""
    title = re.sub(r"^(\[\w+\]:?|(feat|fix|bug|feature)(\([^)]*\))?!?:)\s*", "", title, flags=re.I)
    title = re.sub(r"\s*\((#|[A-Z]+-)\d+\)$", "", title)
    return re.sub(r"([\\`*_\[\]<>])", r"\\\1", title)


def recent(repos, elsewhere):
    """Newest feature or fix per own repo, plus the newest thing opened in someone else's."""
    items = [(node["createdAt"], node["title"], node["url"], node["repository"]["nameWithOwner"]) for node in elsewhere]
    for repo in repos:
        if repo["name"] in NEVER_SHOW or not repo["defaultBranchRef"]:
            continue
        commits = [
            (commit["authoredDate"], commit["messageHeadline"], commit["url"], repo["name"])
            for commit in repo["defaultBranchRef"]["target"]["history"]["nodes"]
            if re.match(r"(feat|fix)(\((?!deps)[^)]*\))?!?:", commit["messageHeadline"])
        ]
        items += [max(commits)] if commits else []
    lines = []
    for date, title, url, repo in sorted(items, reverse=True)[:RECENT_LINES]:
        day = datetime.date.fromisoformat(date[:10])
        lines.append(f"- [{clean(title)}]({url}), {repo}, {day.day} {day:%b}")
    return "\n".join(lines)


def main():
    this_year = datetime.datetime.now(datetime.UTC).year
    years = {
        year: parse_year(fetch(f"https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31"), year)
        for year in range(FIRST_YEAR, this_year + 1)
    }
    data = graphql(QUERY, user=USER)
    active = graphql(COMMITS, user=USER, id=data["user"]["id"])["user"]["repositories"]["nodes"]
    if data["user"]["repositories"]["pageInfo"]["hasNextPage"]:
        raise RuntimeError("More than 100 public repos: page the query, or the totals are too low")

    repos = data["user"]["repositories"]["nodes"]
    stars = sum(repo["stargazerCount"] for repo in repos)
    sizes = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            if edge["node"]["name"] not in ("HTML", "CSS"):
                sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]
    top = sorted(sizes, key=sizes.get, reverse=True)[:4]
    languages = " · ".join(f"{name} {100 * sizes[name] / sum(sizes.values()):.0f}%" for name in top)

    totals = ", ".join(f"{year}: {sum(days.values()):,}" for year, days in sorted(years.items(), reverse=True))
    readme = f"""\
<!-- Written by update.py every day. Edit the text there, not here. -->

<p><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/years-dark.svg">
  <img src="./images/years-light.svg" alt="Contributions per week, one row per year. {totals}" width="100%">
</picture></p>

Contributions per week since {FIRST_YEAR}.

All time, public repos: **{stars}** stars · **{data["prs"]["issueCount"]}** pull requests, {data["merged"]["issueCount"]} merged · **{data["issues"]["issueCount"]}** issues<br>{languages}

{recent(active, data["elsewhere"]["nodes"])}

[tifan.me](https://tifan.me)
"""
    for theme, colors in COLORS.items():
        (ROOT / f"images/years-{theme}.svg").write_text(chart(years, *colors))
    (ROOT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
