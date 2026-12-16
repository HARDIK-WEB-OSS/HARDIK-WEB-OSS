"""Draws the GitHub stats charts in the README from public GitHub data."""
import collections
import datetime
import json
import os
import pathlib
import re
import urllib.request

USER = "HARDIK-WEB-OSS"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "stats"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
THEMES = {
    "dark": dict(ink="#f0f6fc", mute="#9198a1", edge="#3d444d", bar="#4493f8"),
    "light": dict(ink="#1f2328", mute="#59636e", edge="#d1d9e0", bar="#0969da"),
}


def get(url):
    request = urllib.request.Request(url)
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def contributions():
    page = get(f"https://github.com/users/{USER}/contributions")
    dates = {i: d for d, i in re.findall(r'data-date="([\d-]+)" id="([^"]+)"', page)}
    days = {}
    for i, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page):
        if i in dates:
            n = re.match(r"([\d,]+) contribution", tip)
            days[dates[i]] = int(n[1].replace(",", "")) if n else 0
    if len(days) < 300:
        raise SystemExit("Could not read the contribution calendar; keeping the old charts.")
    return dict(sorted(days.items()))


def languages():
    repos = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner"))
    own = [r for r in repos if not r["fork"]]
    return len(own), collections.Counter(r["language"] for r in own if r["language"])


def txt(x, y, s, size, fill, weight=400, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{s}</text>')


def panel(name, theme, title, body):
    edge = THEMES[theme]["edge"]
    (OUT / f"{name}-{theme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="410" height="210" viewBox="0 0 410 210" '
        f'font-family="{FONT}" role="img"><title>{title}</title>'
        f'<rect x=".5" y=".5" width="409" height="209" rx="6" fill="none" stroke="{edge}"/>{body}</svg>\n',
        encoding="utf-8", newline="\n")


def column(x, y, w, h, fill):
    r = min(3, h)
    return (f'<path fill="{fill}" d="M{x:.1f} {y + h:.1f}V{y + r:.1f}q0-{r} {r}-{r}h{w - 2 * r:.1f}'
            f'q{r} 0 {r} {r}V{y + h:.1f}z"/>')


def main():
    days = contributions()
    repo_count, langs = languages()
    total, active = sum(days.values()), sum(v > 0 for v in days.values())
    run = best = 0
    for v in days.values():
        run = run + 1 if v else 0
        best = max(best, run)
    months = collections.Counter()
    for d, v in days.items():
        months[d[:7]] += v
    months = sorted(months.items())[-12:]
    top = max(v for _, v in months) or 1

    OUT.mkdir(parents=True, exist_ok=True)
    for theme, c in THEMES.items():
        b = txt(20, 42, f"{total:,}", 28, c["ink"], 600)
        b += txt(20, 63, "contributions in the last year", 13, c["mute"])
        b += txt(390, 36, f"{active} active days", 13, c["mute"], anchor="end")
        b += txt(390, 56, f"{best}-day longest streak", 13, c["mute"], anchor="end")
        step = 370 / len(months)
        for i, (m, v) in enumerate(months):
            h, x = 80 * v / top, 20 + i * step + 4
            mid = x + (step - 8) / 2
            if v:
                b += column(x, 178 - h, step - 8, h, c["bar"])
            if v == top or i == len(months) - 1:
                b += txt(mid, 172 - h, v, 11, c["ink"], 600, "middle")
            label = datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%b")
            b += txt(mid, 195, label, 11, c["mute"], anchor="middle")
        b += f'<path d="M20 178.5H390" stroke="{c["edge"]}"/>'
        panel("activity", theme, f"{total:,} contributions in the last year, by month", b)

        b = txt(20, 42, repo_count, 28, c["ink"], 600)
        b += txt(20, 63, "repositories of my own, by main language", 13, c["mute"])
        rows = langs.most_common(5)
        for i, (lang, n) in enumerate(rows):
            y, w = 84 + i * 23, max(4, 240 * n / rows[0][1])
            b += txt(20, y + 11, lang, 12, c["ink"])
            b += f'<path fill="{c["bar"]}" d="M110 {y + 1}h{w - 3:.1f}q3 0 3 3v6q0 3-3 3h-{w - 3:.1f}z"/>'
            b += txt(110 + w + 8, y + 11, n, 12, c["mute"])
        panel("languages", theme, f"{repo_count} repositories by main language", b)
    print(total, "contributions,", repo_count, "repositories")


if __name__ == "__main__":
    main()
