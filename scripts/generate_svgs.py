import base64
import json
import math
import os
import urllib.request
from datetime import date, timedelta
from xml.sax.saxutils import escape

TOKEN = os.environ["GH_TOKEN"]
USERNAME = os.environ["GH_USERNAME"]
os.makedirs("assets", exist_ok=True)

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    url
    websiteUrl
    bio
    location
    avatarUrl(size: 160)
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        name
        url
        description
        stargazerCount
        forkCount
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""


def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "solar-system-profile",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())["data"]["user"]


def fetch_avatar_b64(url):
    try:
        with urllib.request.urlopen(url) as resp:
            return base64.b64encode(resp.read()).decode("ascii")
    except Exception:
        return ""


def starfield(w, h, count=45, seed=1):
    stars = []
    for i in range(count):
        x = ((i * 9301 + seed * 49297) % 233280) / 233280 * (w - 20) + 10
        y = ((i * 4253 + seed * 17389) % 233280) / 233280 * (h - 20) + 10
        r = 0.7 + (i % 3) * 0.45
        delay = (i % 7) * 0.6
        cls = ' class="star-twinkle"' if i % 2 == 0 else ""
        style = f' style="animation-delay: {delay:.1f}s"' if i % 2 == 0 else ""
        stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#cbd5e1" opacity="0.45"{cls}{style}/>')
    return "\n  ".join(stars)


def card_wrapper(w, h, inner, seed=1):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <style>
      @keyframes twinkle {{
        0%, 100% {{ opacity: 0.2; }}
        50% {{ opacity: 0.95; }}
      }}
      @keyframes sunPulse {{
        0%, 100% {{ opacity: 0.72; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes orbitFlow {{
        to {{ stroke-dashoffset: -28; }}
      }}
      @keyframes planetFloat {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
      }}
      .star-twinkle {{ animation: twinkle 3.6s ease-in-out infinite; }}
      .sun-pulse {{ animation: sunPulse 4s ease-in-out infinite; }}
      .orbit-flow {{ animation: orbitFlow 3s linear infinite; }}
      .planet-float {{ animation: planetFloat 4.5s ease-in-out infinite; }}
    </style>
    <radialGradient id="sunGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.6"/>
      <stop offset="55%" stop-color="#d97706" stop-opacity="0.2"/>
      <stop offset="100%" stop-color="#080c16" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="avatarClip">
      <circle cx="420" cy="215" r="30"/>
    </clipPath>
  </defs>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="#080c16" stroke="#182036" stroke-width="1.5"/>
  {starfield(w, h, count=max(20, (w * h) // 7000), seed=seed)}
  {inner}
</svg>"""


def build_solar_system(user, langs, top_repo, avatar_b64):
    cx, cy = 420, 215
    orbits = [(115, 58), (165, 82), (215, 106), (265, 130), (310, 152)]
    angles = [-65, 22, 118, 205, 290]

    orbit_svg = "\n  ".join(
        f'<ellipse class="orbit-flow" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#26314d" stroke-width="1" stroke-dasharray="3 4"/>'
        for rx, ry in orbits
    )

    avatar_tag = (
        f'<image href="data:image/png;base64,{avatar_b64}" x="{cx - 30}" y="{cy - 30}" width="60" height="60" clip-path="url(#avatarClip)"/>'
        if avatar_b64
        else f'<circle cx="{cx}" cy="{cy}" r="30" fill="#1e293b"/>'
    )

    planets_svg = []
    for idx, (name, pct, color) in enumerate(langs[:5]):
        rx, ry = orbits[idx]
        rad = math.radians(angles[idx])
        px = cx + rx * math.cos(rad)
        py = cy + ry * math.sin(rad)
        short = escape(name[:2].upper())
        delay = idx * 0.7
        planets_svg.append(f"""
  <g class="planet-float" style="animation-delay: {delay:.1f}s">
    <circle cx="{px:.1f}" cy="{py:.1f}" r="17" fill="{color}" stroke="#080c16" stroke-width="2"/>
    <text x="{px:.1f}" y="{py + 4:.1f}" text-anchor="middle" fill="#ffffff" font-family="monospace" font-size="11" font-weight="bold">{short}</text>
    <text x="{px:.1f}" y="{py + 31:.1f}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="11">{escape(name)} {pct}%</text>
  </g>""")

    comet = ""
    if top_repo:
        comet = f"""
  <g class="planet-float" style="animation-delay: 0.4s">
    <line x1="255" y1="158" x2="325" y2="178" stroke="#94a3b8" stroke-width="1.5" stroke-linecap="round"/>
    <circle cx="327" cy="179" r="3.5" fill="#f8fafc"/>
    <text x="336" y="176" fill="#e2e8f0" font-family="monospace" font-size="11">{escape(top_repo['name'])}</text>
  </g>"""

    inner = f"""
  <text x="26" y="34" fill="#94a3b8" font-family="monospace" font-size="12" letter-spacing="1.5">SOLAR SYSTEM · @{escape(user['login'])}</text>
  {orbit_svg}
  <circle class="sun-pulse" cx="{cx}" cy="{cy}" r="82" fill="url(#sunGlow)"/>
  {avatar_tag}
  <circle cx="{cx}" cy="{cy}" r="31" fill="none" stroke="#fbbf24" stroke-width="2"/>
  {comet}
  {''.join(planets_svg)}
  <text x="814" y="400" text-anchor="end" fill="#64748b" font-family="monospace" font-size="11">planets = languages · moons = repos · comets = recent pushes</text>"""
    return card_wrapper(840, 420, inner, seed=10)


def build_sun_bio(user, total_stars):
    bio = escape((user.get("bio") or "Building software in orbit.").strip()[:95])
    loc = escape(user.get("location") or "Earth")
    followers = user["followers"]["totalCount"]
    repos = user["repositories"]["totalCount"]
    inner = f"""
  <text x="28" y="38" fill="#fbbf24" font-family="monospace" font-size="12" font-weight="bold" letter-spacing="1.5">THE SUN</text>
  <text x="28" y="74" fill="#f1f5f9" font-family="sans-serif" font-size="16">{bio}</text>
  <text x="28" y="114" fill="#94a3b8" font-family="monospace" font-size="12">{loc} · {followers} followers · {repos} repositories · ★ {total_stars} stars</text>"""
    return card_wrapper(840, 140, inner, seed=20)


def build_moon(index, repo):
    name = escape(repo["name"][:28])
    desc = escape((repo.get("description") or "A project in progress.")[:52])
    stars = repo["stargazerCount"]
    forks = repo["forkCount"]
    lang = repo.get("primaryLanguage") or {"name": "Code", "color": "#38bdf8"}
    inner = f"""
  <text x="24" y="34" fill="#fbbf24" font-family="monospace" font-size="11" font-weight="bold" letter-spacing="1.5">MOON 0{index}</text>
  <circle cx="378" cy="30" r="7" fill="{lang['color']}" opacity="0.85"/>
  <ellipse cx="378" cy="30" rx="13" ry="3.5" fill="none" stroke="#94a3b8" stroke-width="1"/>
  <text x="24" y="68" fill="#f8fafc" font-family="monospace" font-size="15" font-weight="bold">{name}</text>
  <text x="24" y="92" fill="#94a3b8" font-family="sans-serif" font-size="12">{desc}</text>
  <text x="24" y="132" fill="#94a3b8" font-family="monospace" font-size="12">★ {stars}   ⑂ {forks}</text>
  <circle cx="135" cy="128" r="5" fill="{lang['color']}"/>
  <text x="146" y="132" fill="#cbd5e1" font-family="monospace" font-size="12">{escape(lang['name'])}</text>"""
    return card_wrapper(410, 155, inner, seed=30 + index)


def build_planets(langs):
    rows = []
    for i, (name, pct, color) in enumerate(langs[:5]):
        y = 66 + i * 34
        bar_w = max(8, int(520 * (pct / 100)))
        rows.append(f"""
  <rect x="28" y="{y - 12}" width="16" height="16" rx="4" fill="{color}"/>
  <text x="54" y="{y}" fill="#f1f5f9" font-family="sans-serif" font-size="13" font-weight="bold">{escape(name)}</text>
  <rect x="210" y="{y - 10}" width="520" height="12" rx="6" fill="#161f36"/>
  <rect x="210" y="{y - 10}" width="{bar_w}" height="12" rx="6" fill="{color}"/>
  <text x="812" y="{y}" text-anchor="end" fill="#cbd5e1" font-family="monospace" font-size="12">{pct}%</text>""")
    inner = f"""
  <text x="28" y="34" fill="#fbbf24" font-family="monospace" font-size="12" font-weight="bold" letter-spacing="1.5">PLANETS</text>
  {''.join(rows)}"""
    return card_wrapper(840, 240, inner, seed=40)


def build_orbit_log(calendar):
    weeks = calendar["weeks"][-26:]
    all_days = [d for w in calendar["weeks"] for d in w["contributionDays"]]

    longest = 0
    run = 0
    for d in all_days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    by_date = {d["date"]: d["contributionCount"] for d in all_days}
    cur = 0
    cursor = date.today()
    if by_date.get(cursor.isoformat(), 0) == 0:
        cursor -= timedelta(days=1)
    while by_date.get(cursor.isoformat(), 0) > 0:
        cur += 1
        cursor -= timedelta(days=1)

    cells = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            c = day["contributionCount"]
            fill = "#161f36" if c == 0 else "#1d4ed8" if c < 3 else "#3b82f6" if c < 7 else "#fbbf24"
            x = 28 + wi * 19
            y = 62 + di * 19
            cells.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{fill}"/>')

    inner = f"""
  <text x="28" y="36" fill="#fbbf24" font-family="monospace" font-size="12" font-weight="bold" letter-spacing="1.5">ORBIT LOG · 26 WEEKS</text>
  {''.join(cells)}
  <text x="585" y="76" fill="#94a3b8" font-family="monospace" font-size="11" letter-spacing="1">DAYS IN ORBIT</text>
  <text x="585" y="100" fill="#f8fafc" font-family="sans-serif" font-size="20" font-weight="bold">{cur} days</text>
  <text x="585" y="130" fill="#94a3b8" font-family="monospace" font-size="11" letter-spacing="1">LONGEST ORBIT</text>
  <text x="585" y="154" fill="#f8fafc" font-family="sans-serif" font-size="20" font-weight="bold">{longest} days</text>
  <text x="585" y="184" fill="#94a3b8" font-family="monospace" font-size="11" letter-spacing="1">REVOLUTIONS THIS YEAR</text>
  <text x="585" y="208" fill="#f8fafc" font-family="sans-serif" font-size="20" font-weight="bold">{calendar['totalContributions']}</text>"""
    return card_wrapper(840, 230, inner, seed=50)


def build_readme(user, moon_repos):
    top_url = moon_repos[0]["url"] if moon_repos else user["url"]
    links = [f'<a href="{user["url"]}">GitHub</a>']
    if user.get("websiteUrl"):
        site = user["websiteUrl"] if user["websiteUrl"].startswith("http") else f'https://{user["websiteUrl"]}'
        links.append(f'<a href="{site}">Website</a>')
    links.append(f'<a href="{user["url"]}?tab=repositories">All Repositories</a>')

    return f"""<div align="center">
  <a href="{top_url}">
    <img src="./assets/solar-system.svg" alt="Solar System" width="100%" />
  </a>
  <p><em>I am the sun; my languages are the planets and my projects their moons.</em></p>
  <a href="{user['url']}">
    <img src="./assets/sun-bio.svg" alt="The Sun" width="100%" />
  </a>
</div>

<table>
  <tr>
    <td width="50%">
      <a href="{moon_repos[0]['url']}">
        <img src="./assets/moon-1.svg" alt="Moon 01 - {moon_repos[0]['name']}" width="100%" />
      </a>
    </td>
    <td width="50%">
      <a href="{moon_repos[1]['url']}">
        <img src="./assets/moon-2.svg" alt="Moon 02 - {moon_repos[1]['name']}" width="100%" />
      </a>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <a href="{moon_repos[2]['url']}">
        <img src="./assets/moon-3.svg" alt="Moon 03 - {moon_repos[2]['name']}" width="100%" />
      </a>
    </td>
    <td width="50%">
      <a href="{moon_repos[3]['url']}">
        <img src="./assets/moon-4.svg" alt="Moon 04 - {moon_repos[3]['name']}" width="100%" />
      </a>
    </td>
  </tr>
</table>

<div align="center">
  <a href="{user['url']}?tab=repositories">
    <img src="./assets/planets.svg" alt="Planets" width="100%" />
  </a>
  <br />
  <a href="{user['url']}">
    <img src="./assets/orbit-log.svg" alt="Orbit Log" width="100%" />
  </a>
  <p>{' · '.join(links)}</p>
</div>
"""


def main():
    user = fetch_github_data()
    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)

    lang_bytes = {}
    lang_colors = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#38bdf8"

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
    langs = [(name, max(1, round(sz / total_bytes * 100)), lang_colors[name]) for name, sz in sorted_langs]

    avatar_b64 = fetch_avatar_b64(user["avatarUrl"])

    moon_repos = []
    for i in range(4):
        repo = (
            repos[i]
            if i < len(repos)
            else {
                "name": f"project-{i+1}",
                "url": user["url"],
                "description": "A project in progress.",
                "stargazerCount": 0,
                "forkCount": 0,
                "primaryLanguage": None,
            }
        )
        moon_repos.append(repo)
        with open(f"assets/moon-{i+1}.svg", "w") as f:
            f.write(build_moon(i + 1, repo))

    with open("assets/solar-system.svg", "w") as f:
        f.write(build_solar_system(user, langs, repos[0] if repos else None, avatar_b64))
    with open("assets/sun-bio.svg", "w") as f:
        f.write(build_sun_bio(user, total_stars))
    with open("assets/planets.svg", "w") as f:
        f.write(build_planets(langs))
    with open("assets/orbit-log.svg", "w") as f:
        f.write(build_orbit_log(user["contributionsCollection"]["contributionCalendar"]))
    with open("README.md", "w") as f:
        f.write(build_readme(user, moon_repos))


if __name__ == "__main__":
    main()