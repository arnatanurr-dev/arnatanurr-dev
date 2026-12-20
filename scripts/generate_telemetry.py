import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GH_USERNAME", "arnatanurr-dev")
TOKEN = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"))

# Verified private portfolio baseline (7 private full-stack/mobile app builds + 1 archive repo)
PRIVATE_REPOS_BASELINE = 8
PRIVATE_COMMITS_BASELINE = 38
PRIVATE_LANG_WEIGHTS = {
    "Dart / Flutter": 385000,
    "TypeScript": 265000,
    "PostgreSQL / SQL": 115000,
    "Python": 82000,
    "JavaScript": 64000,
    "CSS / HTML": 48000,
}

LANG_COLORS = {
    "TypeScript": ("#c8a46b", "#ebd09c"),
    "Dart / Flutter": ("#7cb8d8", "#b4ddf2"),
    "PostgreSQL / SQL": ("#b8926a", "#dfbe98"),
    "Python": ("#a9b87a", "#d2deaa"),
    "JavaScript": ("#d4b468", "#f2d896"),
    "CSS / HTML": ("#9d8ec7", "#c6bbe8"),
}


def api_get(url):
    headers = {
        "User-Agent": "arnatanurr-telemetry-sync",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_metrics():
    public_repos = 2
    private_repos = PRIVATE_REPOS_BASELINE
    total_stars = 0
    total_commits = PRIVATE_COMMITS_BASELINE
    followers = 0
    lang_bytes = dict(PRIVATE_LANG_WEIGHTS)

    try:
        user = api_get(f"https://api.github.com/users/{USERNAME}")
        public_repos = int(user.get("public_repos", 2))
        followers = int(user.get("followers", 0))
        if user.get("owned_private_repos") is not None:
            private_repos = max(int(user["owned_private_repos"]), 0)

        repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
        public_commits = 0
        for rp in repos:
            total_stars += int(rp.get("stargazers_count", 0))
            name = rp.get("name", "")
            # Count commits on public repos
            try:
                commits = api_get(f"https://api.github.com/repos/{USERNAME}/{name}/commits?per_page=100")
                if isinstance(commits, list):
                    public_commits += len(commits)
            except Exception:
                pass
            # Merge public language bytes
            try:
                lmap = api_get(rp["languages_url"])
                for k, v in lmap.items():
                    if k in ("TypeScript", "TSX"):
                        lang_bytes["TypeScript"] = lang_bytes.get("TypeScript", 0) + v
                    elif k == "Dart":
                        lang_bytes["Dart / Flutter"] = lang_bytes.get("Dart / Flutter", 0) + v
                    elif k in ("SQL", "PLpgSQL"):
                        lang_bytes["PostgreSQL / SQL"] = lang_bytes.get("PostgreSQL / SQL", 0) + v
                    elif k == "Python":
                        lang_bytes["Python"] = lang_bytes.get("Python", 0) + v
                    elif k == "JavaScript":
                        lang_bytes["JavaScript"] = lang_bytes.get("JavaScript", 0) + v
                    elif k in ("CSS", "HTML", "SCSS"):
                        lang_bytes["CSS / HTML"] = lang_bytes.get("CSS / HTML", 0) + v
            except Exception:
                pass

        total_commits = PRIVATE_COMMITS_BASELINE + public_commits
    except Exception as exc:
        print(f"Fallback telemetry used (API notice: {exc})")

    total_repos = public_repos + private_repos

    # Normalize top 6 languages to percentages
    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
    langs_pct = []
    for name, val in sorted_langs:
        pct = round((val / total_bytes) * 100.0, 1)
        langs_pct.append((name, pct))

    return {
        "total_repos": total_repos,
        "public_repos": public_repos,
        "private_repos": private_repos,
        "total_commits": total_commits,
        "total_stars": total_stars,
        "followers": followers,
        "langs": langs_pct,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def render_stats_svg(m):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="592" height="244" viewBox="0 0 592 244" role="img" aria-label="GitHub Telemetry — Arnata Nur Rasyid">
  <defs>
    <linearGradient id="stBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b0b0e"/>
      <stop offset="55%" stop-color="#101015"/>
      <stop offset="100%" stop-color="#0c0b0e"/>
    </linearGradient>
    <radialGradient id="ringGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#c8a46b" stop-opacity="0.28"/>
      <stop offset="65%" stop-color="#c8a46b" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#c8a46b" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="brassArc" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f3d9a4"/>
      <stop offset="55%" stop-color="#c8a46b"/>
      <stop offset="100%" stop-color="#7c633b"/>
    </linearGradient>
    <pattern id="stGrid" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M 28 0 L 0 0 0 28" fill="none" stroke="#ffffff" stroke-opacity="0.028" stroke-width="1"/>
    </pattern>
    <clipPath id="stClip"><rect x="0" y="0" width="592" height="244" rx="16"/></clipPath>
    <filter id="stGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .serif {{ font-family: Georgia, 'Times New Roman', serif; }}
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}

      @keyframes spinCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes spinCCW {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
      @keyframes sweepTop {{
        0% {{ transform: translateX(-180px); opacity: 0; }}
        20% {{ opacity: 0.5; }}
        80% {{ opacity: 0.5; }}
        100% {{ transform: translateX(640px); opacity: 0; }}
      }}
      @keyframes pulseLive {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
      @keyframes coreBreath {{ 0%, 100% {{ transform: scale(0.96); opacity: 0.85; }} 50% {{ transform: scale(1.06); opacity: 1; }} }}

      .ring-cw {{ transform-box: fill-box; transform-origin: center; animation: spinCW 18s linear infinite; }}
      .ring-ccw {{ transform-box: fill-box; transform-origin: center; animation: spinCCW 12s linear infinite; }}
      .orbit-dot {{ transform-box: fill-box; transform-origin: 478px 136px; animation: spinCW 7.5s linear infinite; }}
      .core-aura {{ transform-box: fill-box; transform-origin: center; animation: coreBreath 4.2s ease-in-out infinite; }}
      .scan {{ animation: sweepTop 7.5s linear infinite; }}
      .live-dot {{ animation: pulseLive 2.2s ease-in-out infinite; }}
    </style>
  </defs>

  <g clip-path="url(#stClip)">
    <rect x="0" y="0" width="592" height="244" fill="url(#stBg)"/>
    <rect x="0" y="0" width="592" height="244" fill="url(#stGrid)"/>
    <rect class="scan" x="0" y="0" width="160" height="2" fill="#c8a46b"/>

    <!-- Header -->
    <text x="26" y="34" class="mono" font-size="10" font-weight="600" letter-spacing="1.5" fill="#c8a46b">05 · GITHUB TELEMETRY</text>
    <rect x="454" y="19" width="112" height="22" rx="11" fill="#15151b" stroke="#c8a46b" stroke-opacity="0.35" stroke-width="1"/>
    <circle class="live-dot" cx="468" cy="30" r="3" fill="#4ade80"/>
    <text x="478" y="33.5" class="mono" font-size="9" font-weight="600" letter-spacing="1.0" fill="#e2d9c8">AUTO-SYNC</text>
    <line x1="26" y1="50" x2="566" y2="50" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>

    <!-- Left Telemetry Metric Rows -->
    <g>
      <!-- Row 1 -->
      <rect x="26" y="64" width="332" height="30" rx="8" fill="#14141a" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>
      <circle cx="42" cy="79" r="3" fill="#c8a46b"/>
      <text x="54" y="83" class="sans" font-size="12" fill="#c4bcb0">Repositories ({m["public_repos"]} Public · {m["private_repos"]} Private)</text>
      <text x="344" y="83" text-anchor="end" class="mono" font-size="12.5" font-weight="700" fill="#f4f2ed">{m["total_repos"]}</text>

      <!-- Row 2 -->
      <rect x="26" y="100" width="332" height="30" rx="8" fill="#14141a" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>
      <circle cx="42" cy="115" r="3" fill="#ebd09c"/>
      <text x="54" y="119" class="sans" font-size="12" fill="#c4bcb0">Total Commits (Synced Portfolio)</text>
      <text x="344" y="119" text-anchor="end" class="mono" font-size="12.5" font-weight="700" fill="#c8a46b">{m["total_commits"]}+</text>

      <!-- Row 3 -->
      <rect x="26" y="136" width="332" height="30" rx="8" fill="#14141a" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>
      <circle cx="42" cy="151" r="3" fill="#c8a46b"/>
      <text x="54" y="155" class="sans" font-size="12" fill="#c4bcb0">Shipped Web &amp; Flutter App Builds</text>
      <text x="344" y="155" text-anchor="end" class="mono" font-size="12.5" font-weight="700" fill="#f4f2ed">7 Apps</text>

      <!-- Row 4 -->
      <rect x="26" y="172" width="332" height="30" rx="8" fill="#14141a" stroke="#ffffff" stroke-opacity="0.06" stroke-width="1"/>
      <circle cx="42" cy="187" r="3" fill="#ebd09c"/>
      <text x="54" y="191" class="sans" font-size="12" fill="#c4bcb0">AI Video Productions &amp; Pipelines</text>
      <text x="344" y="191" text-anchor="end" class="mono" font-size="12.5" font-weight="700" fill="#f4f2ed">40+ / 9d</text>
    </g>

    <!-- Bottom Sync Footer -->
    <text x="26" y="224" class="mono" font-size="9" letter-spacing="0.9" fill="#7d7a73">GITHUB ACTIONS SYNC · {m["updated"]} · STARS {m["total_stars"]}</text>

    <!-- Right Animated Brass Orbital Rank Gauge -->
    <g>
      <circle class="core-aura" cx="478" cy="136" r="72" fill="url(#ringGlow)"/>

      <!-- Outer dashed rotating ring -->
      <g class="ring-cw">
        <circle cx="478" cy="136" r="62" fill="none" stroke="#c8a46b" stroke-opacity="0.28" stroke-width="1.2" stroke-dasharray="4 6"/>
      </g>

      <!-- Mid solid brass progress arc rotating smoothly -->
      <g class="ring-ccw">
        <circle cx="478" cy="136" r="50" fill="none" stroke="#ffffff" stroke-opacity="0.07" stroke-width="5"/>
        <circle cx="478" cy="136" r="50" fill="none" stroke="url(#brassArc)" stroke-width="5" stroke-linecap="round" stroke-dasharray="220 96" filter="url(#stGlow)"/>
      </g>

      <!-- Orbiting bright brass telemetry node -->
      <g class="orbit-dot">
        <circle cx="478" cy="74" r="3.6" fill="#fff0ce" filter="url(#stGlow)"/>
      </g>

      <!-- Inner medallion -->
      <circle cx="478" cy="136" r="37" fill="#111116" stroke="#c8a46b" stroke-opacity="0.35" stroke-width="1"/>
      <text x="478" y="135" text-anchor="middle" class="serif" font-size="22" font-weight="700" fill="#f4f2ed">A+</text>
      <text x="478" y="151" text-anchor="middle" class="mono" font-size="8.2" font-weight="600" letter-spacing="1.2" fill="#c8a46b">STUDIO</text>

      <text x="478" y="224" text-anchor="middle" class="mono" font-size="9" letter-spacing="1.1" fill="#9a9892">ACTIVE · 2026</text>
    </g>

    <rect x="0.5" y="0.5" width="591" height="243" rx="16" fill="none" stroke="#ffffff" stroke-opacity="0.11" stroke-width="1"/>
  </g>
</svg>
'''


def render_langs_svg(m):
    bar_x = 26
    bar_w = 540
    total_pct = sum(p for _, p in m["langs"]) or 100.0

    # 1. Full-width 100% stacked spectrum bar segments
    stack_segs = []
    cur_x = float(bar_x)
    for idx, (lang, pct) in enumerate(m["langs"]):
        c1, c2 = LANG_COLORS.get(lang, ("#c8a46b", "#ebd09c"))
        seg_w = round(bar_w * (pct / total_pct), 2)
        if idx == len(m["langs"]) - 1:
            seg_w = round(bar_x + bar_w - cur_x, 2)
        stack_segs.append(
            f'        <rect x="{cur_x:.2f}" y="64" width="{max(seg_w, 2):.2f}" height="12" fill="{c2}"/>'
        )
        cur_x += seg_w

    # 2. 2-column x 3-row recessed glowing language tiles
    max_pct = max((p for _, p in m["langs"]), default=1.0)
    tiles_svg = []
    defs_grads = []
    for idx, (lang, pct) in enumerate(m["langs"]):
        c1, c2 = LANG_COLORS.get(lang, ("#c8a46b", "#ebd09c"))
        col = idx % 2
        row = idx // 2
        tx = 26 + col * 276
        ty = 92 + row * 46
        tw = 264
        inner_w = tw - 28
        # Relative bar scale (visually rich, accurate proportion to top lang)
        rel_w = max(26.0, round(inner_w * (pct / max_pct), 1))
        gid = f"lg{idx}"
        clip_id = f"lclip{idx}"
        delay = round(idx * 0.42, 2)

        defs_grads.append(
            f'''    <linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <clipPath id="{clip_id}">
      <rect x="{tx + 14}" y="{ty + 27}" width="{rel_w}" height="5" rx="2.5"/>
    </clipPath>'''
        )

        tiles_svg.append(
            f'''    <g>
      <rect x="{tx}" y="{ty}" width="{tw}" height="38" rx="9" fill="#14141a" stroke="#ffffff" stroke-opacity="0.065" stroke-width="1"/>
      <circle cx="{tx + 18}" cy="{ty + 15}" r="3.2" fill="{c2}"/>
      <text x="{tx + 29}" y="{ty + 18.5}" class="sans" font-size="11.5" font-weight="600" fill="#ece8df">{lang}</text>
      <text x="{tx + tw - 14}" y="{ty + 18.5}" text-anchor="end" class="mono" font-size="11" font-weight="700" fill="#c8a46b">{pct:.1f}%</text>

      <rect x="{tx + 14}" y="{ty + 27}" width="{inner_w}" height="5" rx="2.5" fill="#1d1d25"/>
      <rect x="{tx + 14}" y="{ty + 27}" width="{rel_w}" height="5" rx="2.5" fill="url(#{gid})"/>
      <g clip-path="url(#{clip_id})">
        <rect class="tile-shim" style="animation-delay: {delay}s;" x="{tx - 56}" y="{ty + 26}" width="64" height="7" fill="url(#barShimmer)"/>
      </g>
    </g>'''
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="592" height="244" viewBox="0 0 592 244" role="img" aria-label="Most Used Languages — Arnata Nur Rasyid">
  <defs>
    <linearGradient id="lnBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b0b0e"/>
      <stop offset="55%" stop-color="#101015"/>
      <stop offset="100%" stop-color="#0c0b0e"/>
    </linearGradient>
    <linearGradient id="barShimmer" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#fff8e8" stop-opacity="0.78"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <pattern id="lnGrid" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M 28 0 L 0 0 0 28" fill="none" stroke="#ffffff" stroke-opacity="0.028" stroke-width="1"/>
    </pattern>
    <clipPath id="lnClip"><rect x="0" y="0" width="592" height="244" rx="16"/></clipPath>
    <clipPath id="stackClip"><rect x="{bar_x}" y="64" width="{bar_w}" height="12" rx="6"/></clipPath>
{chr(10).join(defs_grads)}
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}

      @keyframes stackWave {{
        0% {{ transform: translateX(0px); opacity: 0; }}
        18% {{ opacity: 0.95; }}
        75% {{ opacity: 0.95; }}
        100% {{ transform: translateX(660px); opacity: 0; }}
      }}
      @keyframes tileWave {{
        0% {{ transform: translateX(0px); opacity: 0; }}
        20% {{ opacity: 0.9; }}
        75% {{ opacity: 0.9; }}
        100% {{ transform: translateX(300px); opacity: 0; }}
      }}
      @keyframes topLine {{
        0% {{ transform: translateX(-180px); opacity: 0; }}
        25% {{ opacity: 0.5; }}
        75% {{ opacity: 0.5; }}
        100% {{ transform: translateX(640px); opacity: 0; }}
      }}
      .stack-shim {{ animation: stackWave 4.8s ease-in-out infinite; }}
      .tile-shim {{ animation: tileWave 4.4s ease-in-out infinite; }}
      .scan {{ animation: topLine 8.2s linear 1.5s infinite; }}
    </style>
  </defs>

  <g clip-path="url(#lnClip)">
    <rect x="0" y="0" width="592" height="244" fill="url(#lnBg)"/>
    <rect x="0" y="0" width="592" height="244" fill="url(#lnGrid)"/>
    <rect class="scan" x="0" y="0" width="160" height="2" fill="#c8a46b"/>

    <!-- Header -->
    <text x="26" y="34" class="mono" font-size="10" font-weight="600" letter-spacing="1.5" fill="#c8a46b">06 · MOST USED LANGUAGES</text>
    <text x="566" y="34" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.0" fill="#8f8c85">FULL-STACK · MOBILE · AI</text>
    <line x1="26" y1="50" x2="566" y2="50" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>

    <!-- Full-Width Stacked Language Spectrum Bar with Shimmer -->
    <g clip-path="url(#stackClip)">
      <rect x="{bar_x}" y="64" width="{bar_w}" height="12" fill="#18181f"/>
{chr(10).join(stack_segs)}
      <rect class="stack-shim" x="{bar_x - 110}" y="63" width="110" height="14" fill="url(#barShimmer)"/>
    </g>

    <!-- 2x3 Recessed Glowing Language Tiles -->
{chr(10).join(tiles_svg)}

    <rect x="0.5" y="0.5" width="591" height="243" rx="16" fill="none" stroke="#ffffff" stroke-opacity="0.11" stroke-width="1"/>
  </g>
</svg>
'''


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    metrics = fetch_github_metrics()
    stats_path = os.path.join(OUTPUT_DIR, "stats-card.svg")
    langs_path = os.path.join(OUTPUT_DIR, "langs-card.svg")
    with open(stats_path, "w", encoding="utf-8") as f:
        f.write(render_stats_svg(metrics))
    with open(langs_path, "w", encoding="utf-8") as f:
        f.write(render_langs_svg(metrics))
    print("Generated:", stats_path, langs_path)
    print("Metrics:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
