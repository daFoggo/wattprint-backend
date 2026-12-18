"""Put tech-stack logos beside node names in the report diagrams, then render every diagram to PNG.

Logos are Simple Icons (CC0), the same pinned set as the Web slides. Chrome measures each name with the
real font, so the logo and the name stay centred where the name was. Running it twice changes nothing:
a placed logo keeps the name's first position in data-x.

Run: python docs/course/soa/report/logos.py (needs Google Chrome and network).
"""

import html
import json
import re
import sys
import subprocess
import tempfile
import urllib.request
from pathlib import Path

IMG = Path(__file__).parent / "img"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CDN = "https://cdn.jsdelivr.net/npm/simple-icons@16.40.0"
DARKER = {"timescale": "141E35"}  # brand colours too light on white paper
APP = ["nextdotjs", "expo"]
LOGOS = {
    "ch03-kien-truc-tong-the.svg": {
        "Web Next.js và Android Expo": APP,
        "Keycloak 26.4.7": ["keycloak"],
        "Envoy Gateway v1.34.1 · cổng 21093 (điểm vào duy nhất)": ["envoyproxy"],
        "account": ["fastapi"],
        "energy (4 tiến trình)": ["fastapi"],
        "copilot": ["fastapi"],
        "text2sql (+ worker)": ["fastapi"],
        "notification": ["fastapi"],
        "FCM": ["firebase"],
        "RabbitMQ 4 · exchange wattprint.events": ["rabbitmq"],
    },
    "ch02-luong-chinh.svg": {
        "Phát lại công tơ (replay)": ["python"],
        "Tách thiết bị (nilm)": ["pytorch"],
        "Dịch vụ energy (api)": ["fastapi"],
        "Phân tích nền (insight)": ["python"],
        "Người dùng (Web & Expo)": APP,
        "Trợ lý Wappi (copilot + text2sql)": ["openrouter"],
        "Thông báo (notification)": ["firebase"],
    },
    "h4-1-request-path.svg": {
        "Ứng dụng": APP,
        "Envoy": ["envoyproxy"],
        "Keycloak": ["keycloak"],
        "account": ["fastapi"],
        "service đích": ["fastapi"],
    },
    "h5-2-events.svg": {
        "Bên phát": ["fastapi"],
        "RabbitMQ": ["rabbitmq"],
        "Consumer": ["fastapi"],
        "tb_processed_message": ["postgresql"],
    },
    "h5-4-wappi.svg": {
        "Ứng dụng": APP,
        "copilot": ["fastapi"],
        "LLM": ["openrouter"],
        "energy": ["fastapi"],
    },
}

# Runs in Chrome: for each name, measure it, put the logos left of it and centre the pair on the old x.
JS = """
document.fonts.ready.then(() => {
  const svg = document.querySelector('svg');
  svg.querySelectorAll('.tech-logo').forEach(e => e.remove());
  for (const [name, icons] of Object.entries(PLAN)) {
    const hits = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim() === name);
    if (hits.length !== 1) { document.title = 'FAIL ' + hits.length + ' ' + name; return; }
    const t = hits[0];
    if (!t.dataset.x) { t.dataset.x = t.getAttribute('x'); t.dataset.anchor = t.getAttribute('text-anchor') || 'start'; }
    t.setAttribute('x', t.dataset.x); t.setAttribute('text-anchor', t.dataset.anchor);
    const box = t.getBBox(), size = Math.round(parseFloat(t.getAttribute('font-size')) * 1.4), gap = 6;
    const marks = icons.length * size + (icons.length - 1) * 4 + gap;
    const left = t.dataset.anchor === 'middle' ? +t.dataset.x - (marks + box.width) / 2 : +t.dataset.x;
    icons.forEach((ic, i) => {
      const m = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      m.setAttribute('class', 'tech-logo'); m.setAttribute('viewBox', '0 0 24 24');
      m.setAttribute('x', (left + i * (size + 4)).toFixed(1));
      m.setAttribute('y', (box.y + box.height / 2 - size / 2).toFixed(1));
      m.setAttribute('width', size); m.setAttribute('height', size);
      m.innerHTML = `<path fill="#${ic.hex}" d="${ic.d}"/>`;
      t.after(m);
    });
    t.setAttribute('x', (left + marks).toFixed(1)); t.setAttribute('text-anchor', 'start');
  }
  document.title = 'OK';
  document.body.dataset.done = '1';
});
"""


# Runs in Chrome on every diagram: a text or logo that leaves its box, sits on a box edge, or covers another one.
CHECK = """
document.fonts.ready.then(() => {
  const svg = document.querySelector('svg'), vb = svg.getBoundingClientRect(), bad = [];
  const r = e => e.getBoundingClientRect();
  const marks = [...svg.querySelectorAll('text, svg.tech-logo')].filter(e => r(e).width > 0);
  const boxes = [...svg.querySelectorAll('rect')].map(e => [e, r(e)]).filter(([, b]) => b.width > 0 && b.height > 0);
  const name = e => (e.textContent.trim() || e.getAttribute('class')).slice(0, 40);
  for (const m of marks) {
    const b = r(m), cx = b.x + b.width / 2, cy = b.y + b.height / 2;
    if (b.left < vb.left || b.right > vb.right || b.top < vb.top || b.bottom > vb.bottom) bad.push('off canvas: ' + name(m));
    const holders = boxes.filter(([, k]) => cx > k.left && cx < k.right && cy > k.top && cy < k.bottom)
                         .sort((p, q) => p[1].width * p[1].height - q[1].width * q[1].height);
    if (holders.length) {
      const [e, k] = holders[0], stroked = getComputedStyle(e).stroke !== 'none';
      const pad = stroked ? 4 : -0.5;
      if (b.left < k.left + pad || b.right > k.right - pad || b.top < k.top + pad - 2 || b.bottom > k.bottom - pad + 2)
        bad.push((stroked ? 'edge/overflow: ' : 'overflow: ') + name(m));
    }
  }
  for (let i = 0; i < marks.length; i++) for (let j = i + 1; j < marks.length; j++) {
    const a = r(marks[i]), b = r(marks[j]);
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 1 && h > 2) bad.push('overlap: ' + name(marks[i]) + ' <> ' + name(marks[j]));
  }
  document.body.dataset.issues = JSON.stringify(bad);
});
"""


def check(src, tmp):
    """Print every layout issue CHECK finds; returns how many."""
    n = 0
    for f in sorted(IMG.glob("*.svg")):
        w, h = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', f.read_text(encoding="utf-8")).groups()
        src.write_text(page(f.read_text(encoding="utf-8"), f"<script>{CHECK}</script>"), encoding="utf-8")
        out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}", f"--window-size={w},{h}",
                              "--virtual-time-budget=8000", "--dump-dom", src.as_uri()],
                             check=True, capture_output=True, timeout=120).stdout.decode("utf-8")
        issues = json.loads(html.unescape(re.search(r'data-issues="([^"]*)"', out)[1]))
        n += len(issues)
        print(f.name, "ok" if not issues else "", *issues, sep="\n  " if issues else " ")
    return n


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode()


def chrome(args, tmp):
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}",
                    "--virtual-time-budget=8000", *args], check=True, capture_output=True, timeout=120)


def page(svg, script=""):
    return ("<!doctype html><meta charset=utf-8><style>html,body{margin:0;background:#fff;overflow:hidden}"
            f"svg{{display:block}}</style>{svg}{script}")


def main():
    hexes = {i["slug"]: i["hex"] for i in json.loads(get(f"{CDN}/data/simple-icons.json"))}
    slugs = {s for plan in LOGOS.values() for icons in plan.values() for s in icons}
    icons = {s: {"hex": DARKER.get(s, hexes[s]), "d": re.search(r' d="([^"]+)"', get(f"{CDN}/icons/{s}.svg"))[1]}
             for s in slugs}
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "p.html"
        for name, plan in LOGOS.items():
            f = IMG / name
            data = {k: [icons[s] for s in v] for k, v in plan.items()}
            src.write_text(page(f.read_text(encoding="utf-8"), f"<script>const PLAN={json.dumps(data)};{JS}</script>"),
                           encoding="utf-8")
            out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}",
                                  "--virtual-time-budget=8000", "--dump-dom", src.as_uri()],
                                 check=True, capture_output=True, timeout=120).stdout.decode("utf-8")
            assert 'data-done="1"' in out, f"{name}: {re.search(r'<title>([^<]*)', out)}"
            svg = re.search(r"<svg.*</svg>", out, re.S)[0]
            f.write_text(svg + "\n", encoding="utf-8", newline="\n")
            print(name, len(plan), "names")
        for f in sorted(IMG.glob("*.svg")):
            w, h = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', f.read_text(encoding="utf-8")).groups()
            src.write_text(page(f.read_text(encoding="utf-8")), encoding="utf-8")
            chrome(["--force-device-scale-factor=2", f"--window-size={w},{h}",
                    f"--screenshot={f.with_suffix('.png')}", src.as_uri()], tmp)
            print(f.with_suffix(".png").name, w, h)
        assert check(src, tmp) == 0, "fix the layout issues above"


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        with tempfile.TemporaryDirectory() as t:
            sys.exit(check(Path(t) / "p.html", t) > 0)
    main()
