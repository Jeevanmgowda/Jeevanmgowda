"""Draw the public, signed-out contribution calendar using only Python's standard library."""
import datetime as dt
import math
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.key = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a:
            self.days[a["id"]] = dt.date.fromisoformat(a["data-date"])
        if tag == "tool-tip":
            self.key = a.get("for")

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.key = None

    def handle_data(self, text):
        if self.key:
            m = re.match(r"(No|[0-9,]+) contributions? on ", text.strip())
            if m:
                self.counts[self.key] = int(m[1].replace(",", "")) if m[1] != "No" else 0

    def data(self):
        rows = sorted((day, self.counts[key]) for key, day in self.days.items())
        if not 365 <= len(rows) <= 378 or (rows[-1][0] - rows[0][0]).days != len(rows)-1:
            raise ValueError("Incomplete calendar. Keeping the previous graph.")
        return rows


def render(rows):
    total = sum(n for day, n in rows)
    start, end = rows[0][0], rows[-1][0]
    label = f"{total:,} public contributions from {start} to {end}"
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 415" width="1200" height="415" role="img" aria-label="{label}">
<title>{label}</title>
<style>text{{font-family:Segoe UI,Arial,sans-serif;fill:#b6c6ee}}@media(prefers-reduced-motion:no-preference){{.bar{{transform-box:fill-box;transform-origin:bottom;animation:rise .9s cubic-bezier(.2,.7,.3,1) backwards}}}}@keyframes rise{{from{{transform:scaleY(.72);opacity:.75}}to{{transform:scaleY(1);opacity:1}}}}</style>
<rect width="1200" height="415" rx="26" fill="#090d1b"/>
<text x="42" y="52" font-size="23" letter-spacing="3">PUBLIC ACTIVITY</text>
<text x="42" y="112" font-size="46" font-weight="700" style="fill:white">{total:,} contributions</text>
<text x="42" y="154" font-size="25">{start:%d %b %Y} – {end:%d %b %Y}</text>"""]
    colors = [("#1c2741","#11192b","#151e35"),("#506ea8","#293d71","#374f90"),("#679aff","#294baf","#4267cb"),("#a297ff","#5744c8","#7861e4"),("#e6caff","#8f53da","#b178f2")]
    for i,(day,n) in enumerate(rows):
        w,r = divmod(i,7)
        x,y=128+19*w-12*r,228+12*r
        h = min(195, round(24 * math.log2(n + 1)))
        top,left,right=colors[0 if not n else 1 if n<4 else 2 if n<12 else 3 if n<35 else 4]
        motion=f'class="bar" style="animation-delay:{w*14}ms"' if n else ""
        svg.append(f'<g transform="translate({x} {y})"><title>{day} · {n}</title><g {motion}><path fill="{left}" d="M0 0h17v-{h+3}H0Z"/><path fill="{right}" d="M17 0l10 -10v-{h+3}l-10 10Z"/><path fill="{top}" d="M0 -{h+3}h17l10 -10H10Z"/></g></g>')
        if day.day <= 7 and r==0 and w>0:
            svg.append(f'<text font-size="19" x="{x-78}" y="332">{day:%b}</text>')
    svg.append('<text x="42" y="387" font-size="21">One column per week · Height uses a logarithmic scale</text>')
    for j,palette in enumerate(colors):
        svg.append(f'<rect x="{838+j*39}" y="367" width="30" height="22" rx="4" fill="{palette[0]}"/>')
    svg.append('<text x="776" y="386" font-size="21">Less</text><text x="1042" y="386" font-size="21">More</text></svg>')
    return "\n".join(svg)+"\n"


if __name__ == "__main__":
    request = Request("https://github.com/users/Jeevanmgowda/contributions",headers={"User-Agent":"Jeevanmgowda-profile-calendar","Accept-Language":"en-US"})
    cal = Calendar()
    with urlopen(request, timeout=30) as response:
        cal.feed(response.read().decode())
    Path("activity.svg").write_text(render(cal.data()),encoding="utf-8")
