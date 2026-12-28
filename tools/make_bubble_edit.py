"""Build a HyperFrames project: footage + iMessage-style English captions,
an end replay of the English phrases, music at 20%, pop SFX and the follow card.
Usage: python3 make_bubble_edit.py spec.json
"""
import json, os, shutil, sys

spec = json.load(open(sys.argv[1]))
P = spec["project"]
os.makedirs(f"{P}/compositions", exist_ok=True)
os.makedirs(f"{P}/assets/sfx", exist_ok=True)
os.makedirs(f"{P}/assets/fonts", exist_ok=True)
CAFE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hf-cafe-video")
for f in os.listdir(f"{CAFE}/assets/sfx"):
    shutil.copy(f"{CAFE}/assets/sfx/{f}", f"{P}/assets/sfx/{f}")
for f in os.listdir(f"{CAFE}/assets/fonts"):
    shutil.copy(f"{CAFE}/assets/fonts/{f}", f"{P}/assets/fonts/{f}")
shutil.copy(f"{CAFE}/assets/pfp.jpg", f"{P}/assets/pfp.jpg")
fol = open(f"{CAFE}/compositions/follow.html").read()
n = int(spec.get("followers", 325))
fol = fol.replace('<span id="fo-n1">325</span><span id="fo-n2">326</span>', f'<span id="fo-n1">{n}</span><span id="fo-n2">{n + 1}</span>')
open(f"{P}/compositions/follow.html", "w").write(fol)
shutil.copy(f"{CAFE}/.gitignore", f"{P}/.gitignore")

FOOT = spec["footage_duration"]
groups = spec["groups"]          # [{id, kind: sent|recv|fast, words: [[w,t],...], end, key, strike}]
replay = spec["replay"]          # [[srcStart, srcEnd], ...] in source time, each one English phrase
GAP = 0.05

# Replay timeline: clips placed back to back after the footage.
R0 = round(FOOT, 3)                        # replay starts as the footage ends
t = R0
rclips = []
for (a, b) in replay:
    rclips.append((t, a, b))
    t += (b - a) + GAP
REND = t + 0.3
FOLLOW = REND
TOTAL = round(FOLLOW + 3.8, 2)

CLEAR = 0.3  # replay captions leave before the next replay clip
# Replay caption groups: copy every group whose words fall inside a replay clip.
rgroups = []
for k, (ts, a, b) in enumerate(rclips):
    for g in groups:
        if g["kind"] == "fast":
            continue
        g0 = g["words"][0][1]
        if a - 0.01 <= g0 <= b:
            off = ts - a
            rgroups.append(dict(g, id=f"r{k}{g['id']}", kind="sent",
                                words=[[w, round(x + off, 3)] for w, x in g["words"]],
                                end=round(min(g["end"], b - (CLEAR if k < len(rclips) - 1 else 0)) + off, 3), start=round(ts, 3)))
            break

def clean(w):
    return w.strip(",.?!")

def is_key(g, w):
    return clean(w) in g.get("key", [])

def style_a(g):
    """Word-by-word pop captions; the spoken word sits on a yellow pill (key word: gold gradient)."""
    gid, fast = g["id"], g["kind"] == "fast"
    s = g.get("start", g["words"][0][1] - 0.15)
    end = g["end"] + 0.25
    spans = []
    for i, (w, _) in enumerate(g["words"]):
        pill = "" if fast else f'<span id="{gid}-p{i}" class="pill{" key" if is_key(g, w) else ""}"></span>'
        spans.append(f'<span id="{gid}-w{i}" class="cw">{pill}<span id="{gid}-t{i}" class="ct">{w}</span></span>')
    lab = f'<div id="{gid}-lab" class="clab">{g["label"]}</div>' if g.get("label") else ""
    strike = f'<div id="{gid}-x" class="cstrike" data-layout-allow-occlusion></div>' if g.get("strike") else ""
    track = 1 if fast else 0
    html = (f'    <div id="{gid}" class="clip cap" data-start="{round(s,3)}" data-duration="{round(end - s,3)}" data-track-index="{track}">\n'
            f'      {lab}\n'
            f'      <div id="{gid}-in" class="cap-in{" fast" if fast else ""}" data-layout-allow-overlap><span id="{gid}-line" class="cline">{" ".join(spans)}{strike}</span></div>\n'
            f'    </div>')
    js = []
    if g.get("label"):
        js.append(f'    tl.fromTo("#{gid}-lab", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power2.out" }}, {round(s,3)});')
    W = g["words"]
    for i, (w, t) in enumerate(W):
        tn = W[i + 1][1] if i + 1 < len(W) else None
        js.append(f'    tl.fromTo("#{gid}-w{i}", {{ opacity: 0, y: 70, scale: 0.7 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.2, ease: "back.out(2)" }}, {round(t-0.03,3)});')
        if fast:
            js.append(f'    tl.fromTo("#{gid}-t{i}", {{ color: "#ffd23f" }}, {{ color: "#ffffff", duration: 0.25, ease: "none" }}, {round(t+0.12,3)});')
            continue
        js.append(f'    tl.fromTo("#{gid}-p{i}", {{ scale: 0 }}, {{ scale: 1, duration: 0.14, ease: "back.out(2)" }}, {round(t,3)});')
        js.append(f'    tl.fromTo("#{gid}-t{i}", {{ color: "#ffffff" }}, {{ color: "#0b0b0b", duration: 0.06, ease: "none" }}, {round(t,3)});')
        if tn is not None:
            off = max(tn, t + 0.15)
            col = "#ffd23f" if is_key(g, w) else "#ffffff"
            js.append(f'    tl.to("#{gid}-p{i}", {{ scale: 0, duration: 0.1, ease: "power2.in" }}, {round(off,3)});')
            js.append(f'    tl.to("#{gid}-t{i}", {{ color: "{col}", duration: 0.06, ease: "none" }}, {round(off,3)});')
    if g.get("strike"):
        js.append(f'    tl.fromTo("#{gid}-x", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.25, ease: "power3.out" }}, {round(g["end"]-0.15,3)});')
    js.append(f'    tl.to("#{gid}-in", {{ opacity: 0, y: -60, scale: 0.94, duration: 0.18, ease: "power2.in" }}, {round(end-0.19,3)});')
    if g.get("label"):
        js.append(f'    tl.to("#{gid}-lab", {{ opacity: 0, duration: 0.15, ease: "power2.in" }}, {round(end-0.19,3)});')
    return s, html, js

def style_b(g):
    """Repeat: one huge word at a time (key word in gold gradient) plus a karaoke pill of the full line."""
    gid = g["id"]
    s = g["words"][0][1] - 0.12
    end = g["end"] + 0.25
    W = g["words"]
    bigs, kara = [], []
    for i, (w, _) in enumerate(W):
        word = clean(w).upper()
        size = min(330, int(1800 / (0.7 * max(1, len(word)))))
        bigs.append(f'<div id="{gid}-b{i}" class="bigw{" key" if is_key(g, w) else ""}" style="font-size: {size}px"><span>{word}</span></div>')
        kara.append(f'<span id="{gid}-k{i}" class="kw">{w}</span>')
    html = (f'    <div id="{gid}" class="clip cap" data-start="{round(s,3)}" data-duration="{round(end - s,3)}" data-track-index="2">\n'
            f'      <div id="{gid}-in" class="big-in" data-layout-allow-overlap>\n'
            f'        {"".join(bigs)}\n'
            f'        <div class="kara-row"><div id="{gid}-kara" class="kara">{" ".join(kara)}</div></div>\n'
            f'      </div>\n'
            f'    </div>')
    js = [f'    tl.fromTo("#{gid}-kara", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power2.out" }}, {round(s,3)});']
    for i, (w, t) in enumerate(W):
        tn = W[i + 1][1] if i + 1 < len(W) else None
        ent = 0.18 if tn is None else max(0.06, min(0.18, tn - t - 0.06))
        js.append(f'    tl.fromTo("#{gid}-b{i}", {{ opacity: 0, scale: 0.55, y: 110 }}, {{ opacity: 1, scale: 1, y: 0, duration: {round(ent,3)}, ease: "back.out(1.8)" }}, {round(t-0.03,3)});')
        if tn is not None:
            js.append(f'    tl.to("#{gid}-b{i}", {{ opacity: 0, scale: 1.12, y: -90, duration: 0.06, ease: "power2.in" }}, {round(max(tn - 0.03, t - 0.03 + ent + 0.001),3)});')
        col = "#ffd23f" if is_key(g, w) else "#ffffff"
        js.append(f'    tl.fromTo("#{gid}-k{i}", {{ color: "rgba(255,255,255,0.45)" }}, {{ color: "{col}", duration: 0.08, ease: "none" }}, {round(t,3)});')
    js.append(f'    tl.to("#{gid}-in", {{ opacity: 0, y: -60, duration: 0.18, ease: "power2.in" }}, {round(end-0.19,3)});')
    return s, html, js

def style_g(g, rep):
    """Glam caption: bold white words flip in; the key word lands in gold-pink italic.
    Repeats also draw an underline swoosh with sparkles."""
    gid = g["id"]
    s = g.get("start", g["words"][0][1] - 0.15)
    end = g["end"] + 0.25
    parts = []
    for i, (w, _) in enumerate(g["words"]):
        cls = "gk" if is_key(g, w) else "gl"
        parts.append(f'<span id="{gid}-w{i}" class="{cls}">{w}</span>')
    extra = ""
    if rep:
        extra = (f'<svg id="{gid}-sw" class="gsw" viewBox="0 0 1000 120" width="1000" height="120" data-layout-ignore>'
                 f'<path id="{gid}-path" d="M20 80 C 260 20, 600 20, 980 70" stroke="url(#gGrad)" stroke-width="22" stroke-linecap="round" fill="none" stroke-dasharray="1100" stroke-dashoffset="1100"/></svg>'
                 + "".join(f'<div id="{gid}-st{k}" class="gstar" data-layout-ignore></div>' for k in range(4)))
    html = (f'    <div id="{gid}" class="clip cap" data-start="{round(s,3)}" data-duration="{round(end - s,3)}" data-track-index="{2 if rep else 0}">\n'
            f'      <div id="{gid}-in" class="g-in" data-layout-allow-overlap><div class="gline">{" ".join(parts)}</div>{extra}</div>\n'
            f'    </div>')
    js = []
    kt = None
    for i, (w, t) in enumerate(g["words"]):
        if is_key(g, w):
            kt = kt or t
            js.append(f'    tl.fromTo("#{gid}-w{i}", {{ opacity: 0, scale: 0.5, scaleX: 1.35, y: 40 }}, {{ opacity: 1, scale: 1, scaleX: 1, y: 0, duration: 0.32, ease: "back.out(2.2)" }}, {round(t-0.03,3)});')
            js.append(f'    tl.fromTo("#{gid}-w{i}", {{ backgroundPosition: "0% 50%" }}, {{ backgroundPosition: "100% 50%", duration: {round(max(0.3, end - t),3)}, ease: "none" }}, {round(t-0.03,3)});')
        else:
            js.append(f'    tl.fromTo("#{gid}-w{i}", {{ opacity: 0, y: 70, rotationX: -70, transformPerspective: 900 }}, {{ opacity: 1, y: 0, rotationX: 0, duration: 0.26, ease: "back.out(1.8)" }}, {round(t-0.03,3)});')
    if rep and kt is not None:
        js.append(f'    tl.to("#{gid}-path", {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.35, ease: "power3.out" }}, {round(kt+0.12,3)});')
        for k, (dx, dy) in enumerate([(-560, -170), (560, -190), (-470, 150), (500, 130)]):
            js.append(f'    tl.fromTo("#{gid}-st{k}", {{ opacity: 0, scale: 0, rotation: 0, x: {dx}, y: {dy} }}, {{ opacity: 1, scale: 1, rotation: 90, duration: 0.25, ease: "back.out(3)" }}, {round(kt+0.15+k*0.05,3)});')
            js.append(f'    tl.to("#{gid}-st{k}", {{ opacity: 0, scale: 0.3, rotation: 180, duration: 0.25, ease: "power2.in" }}, {round(kt+0.45+k*0.05,3)});')
    js.append(f'    tl.to("#{gid}-in", {{ opacity: 0, y: -60, scale: 0.94, duration: 0.18, ease: "power2.in" }}, {round(end-0.19,3)});')
    return s, html, js

KAR = spec.get("caption_style") == "karaoke"
html, js, sfx = [], [], []
for g, is_rep in [(g, False) for g in groups] + [(g, True) for g in rgroups]:
    if KAR:
        s, h, j = style_b(g) if (is_rep or g.get("big")) else style_a(g)
        gid, gend = g["id"], g["end"] + 0.25
        h = h[: h.rfind("    </div>")] + f'      <div id="{gid}-tag" class="ltag"><span>ENGLISH</span></div>\n    </div>'
        j.append(f'    tl.fromTo("#{gid}-tag", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.2, ease: "back.out(2.5)" }}, {round(s,3)});')
        j.append(f'    tl.to("#{gid}-tag", {{ opacity: 0, duration: 0.15, ease: "power2.in" }}, {round(gend-0.19,3)});')
        if g.get("emoji"):
            h = h[: h.rfind("    </div>")] + f'      <div class="cemo-row" data-layout-allow-overlap><span id="{gid}-emo" class="cemo">{g["emoji"]}</span></div>\n    </div>'
            j.append(f'    tl.fromTo("#{gid}-emo", {{ opacity: 0, scale: 0, rotation: -25, y: 60 }}, {{ opacity: 1, scale: 1, rotation: 0, y: 0, duration: 0.35, ease: "back.out(3)" }}, {round(s+0.05,3)});')
            j.append(f'    tl.to("#{gid}-emo", {{ rotation: 10, duration: 0.18, ease: "sine.inOut", yoyo: true, repeat: 3 }}, {round(s+0.45,3)});')
            j.append(f'    tl.to("#{gid}-emo", {{ opacity: 0, scale: 0.5, duration: 0.15, ease: "power2.in" }}, {round(gend-0.19,3)});')
    elif g["kind"] == "fast" or g.get("strike"):
        s, h, j = style_a(g)
    else:
        s, h, j = style_g(g, g["kind"] == "recv")
    html.append(h)
    js += j
    sfx.append((g["id"], "pop" if g["kind"] != "recv" else "pop2", round(s - 0.02, 3), 0.5))
    for w, t in g["words"]:
        if is_key(g, w) and g["kind"] != "fast":
            sfx.append((g["id"] + "-key", "pop2" if g["kind"] == "recv" else "pop", round(t - 0.02, 3), 0.45))
            break

sl = spec.get("salam")
if sl:
    s0, s1 = sl["start"], sl["end"]
    html.append(f'''    <div id="salam" class="clip" data-start="{s0}" data-duration="{round(s1 - s0, 3)}" data-track-index="3">
      <div class="lang-top"><span id="sl-tag" class="lang-ar">ARABIC</span></div>
      <div class="ar-box-row" data-layout-allow-overlap><span id="sl-box" class="ar-box" dir="rtl">سلام</span><div id="sl-sub" class="sl-sub">SALAM</div></div>
    </div>''')
    js += [f'    tl.fromTo("#sl-tag", {{ opacity: 0, y: -40 }}, {{ opacity: 1, y: 0, duration: 0.22, ease: "power2.out" }}, {s0});',
           f'    tl.fromTo("#sl-box", {{ opacity: 0, scale: 0.3, rotation: -6 }}, {{ opacity: 1, scale: 1, rotation: 0, duration: 0.32, ease: "back.out(2.6)" }}, {round(s0+0.03,3)});',
           f'    tl.fromTo("#sl-sub", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power2.out" }}, {round(s0+0.2,3)});',
           f'    tl.to(["#sl-tag", "#sl-box", "#sl-sub"], {{ opacity: 0, scale: 0.85, duration: 0.16, ease: "power2.in" }}, {round(s1-0.18,3)});']
    sfx.append(("salam", "pop", round(s0 + 0.03, 3), 0.5))
for i, at in enumerate(spec.get("arabic_titles", [])):
    a0, a1 = at["start"], at["end"]
    html.append(f'''    <div id="at{i}" class="clip" data-start="{a0}" data-duration="{round(a1 - a0, 3)}" data-track-index="3">
      <div class="lang-top"><span id="at{i}-box" class="lang-ar">ARABIC</span></div>
    </div>''')
    js += [f'    tl.fromTo("#at{i}-box", {{ opacity: 0, y: -40, scale: 0.7 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.25, ease: "back.out(2.2)" }}, {a0});',
           f'    tl.to("#at{i}-box", {{ opacity: 0, scale: 0.85, duration: 0.15, ease: "power2.in" }}, {round(a1-0.17,3)});']
for i, ct in enumerate(spec.get("cta", [])):
    c0 = round(ct - 0.1, 3)
    hearts = "".join(f'<span id="ct{i}-h{k}" class="ct-heart" data-layout-ignore>❤</span>' for k in range(6))
    html.append(f'''    <div id="ct{i}" class="clip" data-start="{c0}" data-duration="3.0" data-track-index="3">
      <div class="ct-row" data-layout-allow-overlap>
        <span id="ct{i}-card" class="ct-card"><span id="ct{i}-like" class="ct-btn"><span id="ct{i}-th" class="ct-ic">👍</span> Like</span><span id="ct{i}-fol" class="ct-btn ct-fol"><span id="ct{i}-f1">+ Follow</span><span id="ct{i}-f2" class="ct-f2">✓ Following</span></span></span>
        {hearts}
        <span id="ct{i}-hand" class="ct-hand" data-layout-ignore>👆</span>
      </div>
    </div>''')
    js += [f'    tl.fromTo("#ct{i}-card", {{ opacity: 0, scale: 0.5, y: 80 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.35, ease: "back.out(2.2)" }}, {c0});',
           f'    tl.fromTo("#ct{i}-hand", {{ opacity: 0, x: 120, y: 420 }}, {{ opacity: 1, x: -330, y: 110, duration: 0.4, ease: "power2.out" }}, {round(c0+0.3,3)});',
           f'    tl.to("#ct{i}-hand", {{ scale: 0.82, duration: 0.08, ease: "power2.in", yoyo: true, repeat: 1 }}, {round(c0+0.72,3)});',
           f'    tl.to("#ct{i}-like", {{ backgroundColor: "#1877f2", color: "#ffffff", duration: 0.1, ease: "none" }}, {round(c0+0.78,3)});',
           f'    tl.fromTo("#ct{i}-th", {{ scale: 1 }}, {{ scale: 1.6, duration: 0.14, ease: "power2.out", yoyo: true, repeat: 1 }}, {round(c0+0.78,3)});',
           f'    tl.to("#ct{i}-hand", {{ x: 300, y: 110, duration: 0.35, ease: "power2.inOut" }}, {round(c0+1.15,3)});',
           f'    tl.to("#ct{i}-hand", {{ scale: 0.82, duration: 0.08, ease: "power2.in", yoyo: true, repeat: 1 }}, {round(c0+1.52,3)});',
           f'    tl.to("#ct{i}-fol", {{ backgroundColor: "#1877f2", color: "#ffffff", duration: 0.1, ease: "none" }}, {round(c0+1.58,3)});',
           f'    tl.to("#ct{i}-f1", {{ opacity: 0, duration: 0.08, ease: "none" }}, {round(c0+1.58,3)});',
           f'    tl.fromTo("#ct{i}-f2", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.2, ease: "back.out(2.5)" }}, {round(c0+1.6,3)});',
           f'    tl.to("#ct{i}-hand", {{ opacity: 0, y: 360, duration: 0.3, ease: "power2.in" }}, {round(c0+2.0,3)});',
           f'    tl.to("#ct{i}-card", {{ opacity: 0, scale: 0.85, y: 40, duration: 0.25, ease: "power2.in" }}, {round(c0+2.7,3)});']
    for k in range(6):
        ang = -150 + k * 24
        import math
        dx, dy = round(math.cos(math.radians(ang)) * 330), round(math.sin(math.radians(ang)) * 330)
        js.append(f'    tl.fromTo("#ct{i}-h{k}", {{ opacity: 0, x: -330, y: 0, scale: 0.4 }}, {{ opacity: 1, x: {-330 + dx}, y: {dy}, scale: 1.2, duration: 0.45, ease: "power2.out" }}, {round(c0+0.8+k*0.02,3)});')
        js.append(f'    tl.to("#ct{i}-h{k}", {{ opacity: 0, duration: 0.25, ease: "power2.in" }}, {round(c0+1.25+k*0.02,3)});')
    sfx += [(f"ct{i}-pop", "pop", c0, 0.5), (f"ct{i}-c1", "click", round(c0 + 0.76, 3), 0.8), (f"ct{i}-p1", "pop2", round(c0 + 0.8, 3), 0.45),
            (f"ct{i}-c2", "click", round(c0 + 1.56, 3), 0.8), (f"ct{i}-ding", "ding", round(c0 + 1.62, 3), 0.45)]

# Section badges (01/02/03) with meaning cards, plus light-streak cuts.
sections = spec.get("sections", [])
if sections:
    sh, sj = [], []
    for i, sec in enumerate(sections):
        sid = f"sc{i}"; a, b = sec["start"], sec["end"]
        sh.append(f'''    <div id="{sid}" class="clip sc" data-start="{a}" data-duration="{round(b-a,3)}" data-track-index="{i%3}">
      <div id="{sid}-num" class="sc-num" data-layout-allow-overlap><span class="sc-num-o">{sec["num"]}</span><span class="sc-num-f" data-layout-allow-occlusion>{sec["num"]}</span></div>
      <div id="{sid}-card" class="sc-card" style="--accent: {sec.get("color", "#ffd23f")}">
        <div class="sc-lab">{sec["label"]}</div>
        <div class="sc-mean" style="font-size: {min(76, int(1040 / (0.62 * len(sec["meaning"]))))}px">{sec["meaning"]}</div>
      </div>
    </div>''')
        sj.append(f'    tl.fromTo("#{sid}-num", {{ opacity: 0, x: -520, skewX: -18, scaleX: 1.5 }}, {{ opacity: 1, x: 0, skewX: 0, scaleX: 1, duration: 0.42, ease: "expo.out" }}, {a});')
        sj.append(f'    tl.fromTo("#{sid}-card", {{ opacity: 0, x: 900, rotationY: -35, transformPerspective: 1600 }}, {{ opacity: 1, x: 0, rotationY: 0, duration: 0.5, ease: "back.out(1.4)" }}, {round(a+0.12,3)});')
        sj.append(f'    tl.to(["#{sid}-num", "#{sid}-card"], {{ opacity: 0, x: -200, duration: 0.18, ease: "power2.in" }}, {round(b-0.2,3)});')
        sfx.append((f"{sid}-whoosh", "whoosh", round(a - 0.08, 3), 0.35))
        sfx.append((f"{sid}-pop", "pop", round(a + 0.05, 3), 0.45))
    sec_doc = f'''<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .sc {{ position: absolute; inset: 0; }}
    .sc-num {{ position: absolute; left: 180px; top: 400px; width: 520px; height: 360px; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 360px; line-height: 1; letter-spacing: -14px; }}
    .sc-num span {{ position: absolute; left: 0; top: 0; }}
    .sc-num-o {{ color: transparent; -webkit-text-stroke: 6px rgba(255, 255, 255, 0.85); transform: translate(22px, 22px); }}
    .sc-num-f {{ background: linear-gradient(160deg, #fff1c9 0%, #ffd23f 30%, #ff9f43 60%, #ff3d7f 100%); -webkit-background-clip: text; background-clip: text; color: transparent; filter: drop-shadow(0 18px 40px rgba(0, 0, 0, 0.5)); }}
    .sc-card {{ position: absolute; left: 720px; top: 440px; width: 1160px; height: 300px; padding: 58px 0 0 70px; border-radius: 60px; background: rgba(15, 16, 22, 0.72); border: 3px solid rgba(255, 255, 255, 0.14); box-shadow: 0 40px 100px rgba(0, 0, 0, 0.45), inset 12px 0 0 var(--accent); white-space: nowrap; }}
    .sc-lab {{ font-family: "Montserrat", sans-serif; font-weight: 800; font-size: 58px; line-height: 1.2; letter-spacing: 6px; color: #ffd23f; }}
    .sc-mean {{ margin-top: 14px; font-family: "Montserrat", sans-serif; font-weight: 800; font-size: 76px; line-height: 1.2; color: #ffffff; }}
  </style>
  <div id="root" data-composition-id="sections" data-width="2160" data-height="3840">
{chr(10).join(sh)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join(sj)}
    window.__timelines["sections"] = tl;
  </script>
</template>
'''
    open(f"{P}/compositions/sections.html", "w").write(sec_doc)

# Hook: kicker tag, big "A vs B" title, and a question - the first thing people see.
hook = spec.get("hook")
if hook and hook.get("fast"):
    hs, he = hook.get("start", 0.05), hook["end"]
    title = hook["a"] + (f' vs {hook["b"]}' if hook.get("b") else "")
    tfs = min(190, int(1700 / (0.7 * max(1, len(title)))))
    html.append(f'''    <div id="hook" class="clip" data-start="{hs}" data-duration="{round(he - hs, 3)}" data-track-index="4">
      <div id="hk2-flash"></div>
      <div id="hk2-tag"><span id="hk2-tag-in">ENGLISH LESSON</span></div>
      <div id="hk2-title" data-layout-allow-overlap><span id="hk2-box"><span id="hk2-t" style="font-size: {tfs}px">{title}</span><span id="hk2-shine" data-layout-ignore></span></span></div>
    </div>''')
    js += [
        f'    tl.fromTo("#hk2-flash", {{ opacity: 0 }}, {{ opacity: 0.55, duration: 0.06, ease: "none" }}, {hs});',
        f'    tl.to("#hk2-flash", {{ opacity: 0, duration: 0.3, ease: "power2.out" }}, {round(hs+0.06,3)});',
        f'    tl.fromTo("#hk2-tag-in", {{ opacity: 0, y: -90, rotation: -8 }}, {{ opacity: 1, y: 0, rotation: -3, duration: 0.28, ease: "back.out(2.6)" }}, {round(hs+0.04,3)});',
        f'    tl.fromTo("#hk2-box", {{ scaleX: 0, scaleY: 0.6, opacity: 0 }}, {{ scaleX: 1, scaleY: 1, opacity: 1, duration: 0.3, ease: "expo.out" }}, {round(hs+0.1,3)});',
        f'    tl.fromTo("#hk2-t", {{ opacity: 0, y: 60, scale: 1.4 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(2)" }}, {round(hs+0.2,3)});',
        f'    tl.fromTo("#hk2-shine", {{ x: -1600 }}, {{ x: 1600, duration: 0.5, ease: "power2.inOut" }}, {round(hs+0.45,3)});',
        f'    tl.to("#hk2-box", {{ scale: 1.06, duration: 0.16, ease: "sine.inOut", yoyo: true, repeat: 1 }}, {round(hs+0.75,3)});',
        f'    tl.to(["#hk2-tag-in", "#hk2-box"], {{ opacity: 0, scale: 1.15, y: -50, duration: 0.2, ease: "power2.in", stagger: 0.03 }}, {round(he-0.24,3)});',
    ]
    sfx += [("hk-whoosh", "whoosh", round(hs, 3), 0.35), ("hk-pop-a", "pop", round(hs + 0.1, 3), 0.5)]
elif hook:
    hs, he = hook.get("start", 0.12), hook["end"]
    a_word, b_word = hook["a"], hook.get("b")
    c_word = hook.get("c")
    n_chars = len(a_word) + len(b_word or "")
    hk_fs = min(260, int(260 * 8 / n_chars)) if n_chars > 8 else 260
    hk_st = f' style="font-size: {hk_fs}px"' if hk_fs != 260 else ""
    c_html = (f'\n      <div id="hk-l2" data-layout-allow-overlap><span id="hk-vs2">vs</span><span id="hk-c" class="hk-w">{c_word}</span></div>' if c_word else "")
    q_style = ' style="top: 2330px"' if c_word else ""
    b_html = f'<span id="hk-vs">vs</span><span id="hk-b" class="hk-w"{hk_st}>{b_word}</span>' if b_word else ""
    html.append(f'''    <div id="hook" class="clip" data-start="{hs}" data-duration="{round(he - hs, 3)}" data-track-index="4">
      <div id="hk-kick"><span id="hk-kick-in">ENGLISH LESSON</span></div>
      <div id="hk-title" data-layout-allow-overlap><span id="hk-a" class="hk-w"{hk_st}>{a_word}</span>{b_html}</div>{c_html}
      <div id="hk-q"{q_style}>{hook["question"]}</div>
    </div>''')
    js += [
        f'    tl.fromTo("#hk-kick-in", {{ opacity: 0, scale: 1.8, rotation: 10 }}, {{ opacity: 1, scale: 1, rotation: -3, duration: 0.22, ease: "power4.in" }}, {hs});',
        f'    tl.fromTo("#hk-a", {{ opacity: 0, x: -700, skewX: -14 }}, {{ opacity: 1, x: 0, skewX: 0, duration: 0.36, ease: "expo.out" }}, {round(hs+0.2,3)});',
        *([f'    tl.fromTo("#hk-b", {{ opacity: 0, x: 700, skewX: 14 }}, {{ opacity: 1, x: 0, skewX: 0, duration: 0.36, ease: "expo.out" }}, {round(hs+0.45,3)});',
           f'    tl.fromTo("#hk-vs", {{ opacity: 0, scale: 3, rotation: -20 }}, {{ opacity: 1, scale: 1, rotation: 0, duration: 0.3, ease: "back.out(2.4)" }}, {round(hs+0.75,3)});'] if b_word else
          [f'    tl.to("#hk-a", {{ scale: 1.08, duration: 0.2, ease: "sine.inOut", yoyo: true, repeat: 3 }}, {round(hs+0.7,3)});']),
        *([f'    tl.fromTo("#hk-c", {{ opacity: 0, y: 260, scale: 1.4 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.36, ease: "expo.out" }}, {round(hs+1.0,3)});',
           f'    tl.fromTo("#hk-vs2", {{ opacity: 0, scale: 3, rotation: 20 }}, {{ opacity: 1, scale: 1, rotation: 0, duration: 0.3, ease: "back.out(2.4)" }}, {round(hs+1.2,3)});'] if c_word else []),
        f'    tl.fromTo("#hk-q", {{ opacity: 0, y: 50 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power3.out" }}, {round(hs+(1.5 if c_word else 1.1),3)});',
        *([f'    tl.to("#hk-vs", {{ scale: 1.15, duration: 0.18, ease: "sine.inOut", yoyo: true, repeat: 3 }}, {round(hs+1.6,3)});'] if b_word else []),
        f'    tl.to(["#hk-kick-in", "#hk-title", "#hk-q"{', "#hk-l2"' if c_word else ''}], {{ opacity: 0, y: -80, scale: 0.9, duration: 0.2, ease: "power2.in", stagger: 0.04 }}, {round(he-0.3,3)});',
    ]
    sfx += [("hk-whoosh", "whoosh", round(hs, 3), 0.35), ("hk-pop-a", "pop", round(hs + 0.2, 3), 0.5)]
    if b_word:
        sfx += [("hk-pop-b", "pop", round(hs + 0.45, 3), 0.5), ("hk-vs", "pop2", round(hs + 0.75, 3), 0.5)]
    if c_word:
        sfx += [("hk-pop-c", "pop", round(hs + 1.0, 3), 0.5), ("hk-vs2", "pop2", round(hs + 1.2, 3), 0.45)]

# Replay title
html.append(f'''    <div id="replay-tag" class="clip" data-start="{R0}" data-duration="{round(REND - R0,3)}" data-track-index="3">
      <div id="replay-in"><span id="replay-ic">↻</span> REPLAY · say it with me</div>
    </div>''')
js.append(f'    tl.fromTo("#replay-in", {{ opacity: 0, scale: 0.5, y: -60 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.4, ease: "back.out(2)" }}, {R0});')
js.append(f'    tl.fromTo("#replay-ic", {{ rotation: 0 }}, {{ rotation: 360, duration: 0.8, ease: "power2.inOut" }}, {R0});')
sfx.append(("replay", "whoosh", round(R0, 3), 0.35))

# B-roll motion-graphic cutaways (spec "broll": [{start, end, kind, ...}]), shown over the
# lower half while she explains in Darija (no captions then).
BR_CSS = """
    .br { position: absolute; left: 0; right: 0; top: 0; height: 3840px; }
    .br-card { position: absolute; left: 260px; right: 260px; top: 2230px; padding: 60px 70px 70px; border-radius: 80px; text-align: center;
      background: linear-gradient(160deg, rgba(20, 16, 24, 0.92), rgba(20, 16, 24, 0.82)); border: 8px solid #ffd23f;
      box-shadow: 0 40px 120px rgba(0, 0, 0, 0.55), 0 0 80px rgba(255, 210, 63, 0.25); overflow: hidden; }
    .br-lab { font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 70px; letter-spacing: 14px; color: #ffd23f; line-height: 1; }
    .br-ic { display: inline-block; font-size: 220px; line-height: 1.1; filter: drop-shadow(0 12px 30px rgba(0, 0, 0, 0.5)); }
    .br-num { position: relative; height: 230px; margin-top: 10px; font-family: "Poppins", sans-serif; font-weight: 900; font-size: 210px; line-height: 230px; color: #ffffff; }
    .br-num span { position: absolute; left: 0; right: 0; top: 0; }
    .br-sub { margin-top: 18px; font-family: "Montserrat", sans-serif; font-weight: 800; font-size: 70px; color: rgba(255, 255, 255, 0.85); line-height: 1.2; }
    .br-coin { position: absolute; top: 2050px; font-size: 130px; line-height: 1; }
    .br-bars { position: relative; height: 720px; margin-top: 40px; }
    .br-bar { position: absolute; bottom: 110px; width: 360px; border-radius: 40px 40px 14px 14px; transform-origin: 50% 100%; }
    .br-b1 { left: 120px; height: 300px; background: rgba(255, 255, 255, 0.35); }
    .br-b2 { right: 120px; height: 600px; background: linear-gradient(0deg, #ff9f43, #ffd23f); box-shadow: 0 0 60px rgba(255, 210, 63, 0.45); }
    .br-bl { position: absolute; bottom: 0; width: 360px; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 64px; letter-spacing: 6px; color: #ffffff; line-height: 90px; }
    .br-arrow { position: absolute; left: 50%; top: 40px; margin-left: -110px; font-size: 220px; line-height: 1; }
    .br-rays { position: absolute; left: 50%; top: 50%; width: 2400px; height: 2400px; margin: -1200px 0 0 -1200px; opacity: 0.22;
      background: repeating-conic-gradient(#ffd23f 0deg 10deg, rgba(0, 0, 0, 0) 10deg 30deg); border-radius: 50%; }
    .br-big { position: relative; font-family: "Poppins", sans-serif; font-weight: 900; font-size: 150px; line-height: 1.1; color: #ffffff; text-shadow: 0 10px 40px rgba(0, 0, 0, 0.6); }
    .br-cm { position: relative; text-align: left; padding: 46px 50px; border-radius: 50px; background: rgba(255, 255, 255, 0.97); }
    .br-av { display: inline-block; width: 120px; height: 120px; border-radius: 50%; vertical-align: middle; background: linear-gradient(135deg, #ffd23f, #ff3d7f); }
    .br-nm { display: inline-block; margin-left: 30px; vertical-align: middle; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 60px; color: #141018; }
    .br-tx { margin-top: 30px; font-family: "Poppins", sans-serif; font-weight: 800; font-size: 84px; color: #141018; line-height: 1.25; white-space: nowrap; }
    .br-tx span { opacity: 0; }
    .br-cur { display: inline-block; width: 10px; height: 84px; margin-left: 6px; vertical-align: -10px; background: #ff3d7f; }
    .br-down { display: inline-block; margin-top: 40px; font-size: 150px; line-height: 1; }
    .br-tv { position: relative; margin: 20px auto 0; width: 900px; height: 560px; border-radius: 50px; border: 26px solid #141018; overflow: hidden;
      background: repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.18) 0 6px, rgba(0, 0, 0, 0.18) 6px 12px), linear-gradient(135deg, #4da3ff, #ff3d7f); }
    .br-q { position: absolute; left: 0; right: 0; top: 70px; font-family: "Poppins", sans-serif; font-weight: 900; font-size: 330px; line-height: 1; color: #ffffff; text-shadow: 0 10px 40px rgba(0, 0, 0, 0.5); }
    .br-artc { padding: 50px 60px 54px; }
    .br-art { display: block; width: 1300px; height: 728px; margin: 24px auto 0; overflow: visible; }
    .br-rm { position: absolute; font-size: 200px; line-height: 1; }
"""
for i, b in enumerate(spec.get("broll", [])):
    a0, a1, kind, bid = b["start"], b["end"], b["kind"], f"br{i}"
    out = round(a1 - 0.25, 3)
    inner, bj = "", []
    if kind == "count":
        steps = b["steps"]
        nums = "".join(f'<span id="{bid}-n{k}">{v}</span>' for k, v in enumerate(steps))
        coins = "".join(f'<span id="{bid}-c{k}" class="br-coin" style="left: {300 + k * 280}px" data-layout-ignore>{b.get("coin", "🪙")}</span>' for k in range(6))
        inner = f'''<div id="{bid}-card" class="br-card"><div class="br-lab">{b["label"]}</div><div id="{bid}-ic" class="br-ic">{b["icon"]}</div><div class="br-num">{nums}</div><div class="br-sub">{b["sub"]}</div></div>{coins}'''
        bj.append(f'    tl.set("#{bid} .br-num span", {{ opacity: 0 }}, {a0});')
        dt = min(0.45, (a1 - a0 - 1.2) / max(1, len(steps)))
        for k in range(len(steps)):
            t = round(a0 + 0.45 + k * dt, 3)
            bj.append(f'    tl.fromTo("#{bid}-n{k}", {{ opacity: 0, y: 120, scale: 0.7 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.22, ease: "back.out(2.5)" }}, {t});')
            if k < len(steps) - 1:
                bj.append(f'    tl.to("#{bid}-n{k}", {{ opacity: 0, y: -120, duration: 0.18, ease: "power2.in" }}, {round(t + dt - 0.05, 3)});')
            sfx.append((f"{bid}-t{k}", "pop2" if k < len(steps) - 1 else "ding", round(t, 3), 0.35))
        for k in range(6):
            t = round(a0 + 0.3 + k * 0.12, 3)
            bj.append(f'    tl.fromTo("#{bid}-c{k}", {{ opacity: 0, y: -500, rotation: -40 }}, {{ opacity: 1, y: {930 + (k % 3) * 50}, rotation: {30 * (1 if k % 2 else -1)}, duration: 0.6, ease: "bounce.out" }}, {t});')
            bj.append(f'    tl.to("#{bid}-c{k}", {{ opacity: 0, y: 1500, duration: 0.5, ease: "power2.in" }}, {round(out - 0.3, 3)});')
        bj.append(f'    tl.to("#{bid}-ic", {{ rotation: 8, scale: 1.08, duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: {int((a1 - a0) / 0.3) - 2} }}, {round(a0 + 0.4, 3)});')
    elif kind == "bars":
        inner = f'''<div id="{bid}-card" class="br-card"><div class="br-lab">{b["label"]}</div><div class="br-bars"><div id="{bid}-b1" class="br-bar br-b1"></div><div id="{bid}-b2" class="br-bar br-b2"></div><div class="br-bl" style="left: 120px">{b["l1"]}</div><div class="br-bl" style="right: 120px">{b["l2"]}</div><div id="{bid}-ar" class="br-arrow">📈</div></div><div class="br-sub">{b["sub"]}</div></div>'''
        bj += [f'    tl.fromTo("#{bid}-b1", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.5, ease: "power3.out" }}, {round(a0 + 0.35, 3)});',
               f'    tl.fromTo("#{bid}-b2", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.9, ease: "elastic.out(1, 0.6)" }}, {round(a0 + 0.8, 3)});',
               f'    tl.fromTo("#{bid}-ar", {{ opacity: 0, scale: 0, rotation: -30 }}, {{ opacity: 1, scale: 1, rotation: 0, duration: 0.4, ease: "back.out(3)" }}, {round(a0 + 1.4, 3)});',
               f'    tl.to("#{bid}-ar", {{ y: -30, duration: 0.35, ease: "sine.inOut", yoyo: true, repeat: {max(1, int((a1 - a0 - 2) / 0.35))} }}, {round(a0 + 1.8, 3)});']
        sfx += [(f"{bid}-w", "whoosh", round(a0 + 0.75, 3), 0.3), (f"{bid}-d", "ding", round(a0 + 1.4, 3), 0.35)]
    elif kind == "badge":
        inner = f'''<div id="{bid}-card" class="br-card"><div id="{bid}-rays" class="br-rays"></div><div id="{bid}-ic" class="br-ic">{b["icon"]}</div><div class="br-big">{b["text"]}</div><div class="br-sub">{b["sub"]}</div></div>'''
        bj += [f'    tl.fromTo("#{bid}-rays", {{ rotation: 0 }}, {{ rotation: 90, duration: {round(a1 - a0, 3)}, ease: "none" }}, {a0});',
               f'    tl.fromTo("#{bid}-ic", {{ scale: 0, rotation: -30 }}, {{ scale: 1, rotation: 0, duration: 0.45, ease: "back.out(3)" }}, {round(a0 + 0.2, 3)});']
        sfx.append((f"{bid}-d", "ding", round(a0 + 0.25, 3), 0.35))
    elif kind == "comment":
        chars = "".join(f'<span id="{bid}-k{k}">{"&nbsp;" if ch == " " else ch}</span>' for k, ch in enumerate(b["text"]))
        inner = f'''<div id="{bid}-card" class="br-card"><div class="br-lab">{b["label"]}</div><div class="br-cm" style="margin-top: 40px"><span class="br-av"></span><span class="br-nm">{b.get("name", "You")}</span><div class="br-tx">{chars}<span id="{bid}-cur" class="br-cur" style="opacity: 1"></span></div></div><div id="{bid}-dn" class="br-down">👇</div></div>'''
        n = len(b["text"]); ty = min(0.06, (a1 - a0 - 1.5) / max(1, n))
        for k in range(n):
            bj.append(f'    tl.set("#{bid}-k{k}", {{ opacity: 1 }}, {round(a0 + 0.5 + k * ty, 3)});')
        bj += [f'    tl.to("#{bid}-cur", {{ opacity: 0, duration: 0.01, yoyo: true, repeat: {int((a1 - a0) / 0.25)}, repeatDelay: 0.24 }}, {a0});',
               f'    tl.fromTo("#{bid}-dn", {{ y: -20 }}, {{ y: 30, duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: {int((a1 - a0) / 0.3)} }}, {a0});']
        sfx.append((f"{bid}-c", "click", round(a0 + 0.5, 3), 0.4))
    elif kind == "art":
        from broll_art import art
        svg, aj, afx = art(b["art"], bid, a0, a1)
        inner = f'''<div id="{bid}-card" class="br-card br-artc"><div class="br-lab">{b["label"]}</div>{svg}<div class="br-sub">{b["sub"]}</div></div>'''
        bj += aj
        sfx += [(f"{bid}-a{k}", f, t, 0.35) for k, (f, t) in enumerate(afx)]
    elif kind == "tv":
        inner = f'''<div id="{bid}-card" class="br-card"><div class="br-lab">{b["label"]}</div><div class="br-tv"><div id="{bid}-q" class="br-q">?</div></div><span id="{bid}-rm" class="br-rm" style="left: 120px; top: 560px" data-layout-ignore>{b.get("icon", "🔍")}</span><div class="br-sub">{b["sub"]}</div></div>'''
        bj += [f'    tl.fromTo("#{bid}-q", {{ scale: 0.6, rotation: -15 }}, {{ scale: 1.1, rotation: 15, duration: 0.4, ease: "sine.inOut", yoyo: true, repeat: {int((a1 - a0) / 0.4)} }}, {a0});',
               f'    tl.fromTo("#{bid}-rm", {{ x: 0, y: 0 }}, {{ x: 1100, y: -120, duration: {round((a1 - a0) / 2, 3)}, ease: "sine.inOut", yoyo: true, repeat: 1 }}, {a0});']
    html.append(f'''    <div id="{bid}" class="clip br" data-start="{a0}" data-duration="{round(a1 - a0, 3)}" data-track-index="4">
      {inner}
    </div>''')
    js.append(f'    tl.fromTo("#{bid}-card", {{ opacity: 0, y: 500, scale: 0.8, rotation: -4 }}, {{ opacity: 1, y: 0, scale: 1, rotation: 0, duration: 0.45, ease: "back.out(1.8)" }}, {a0});')
    js += bj
    js.append(f'    tl.to("#{bid}-card", {{ opacity: 0, y: 300, scale: 0.85, duration: 0.22, ease: "power2.in" }}, {out});')
    sfx.append((f"{bid}-in", "whoosh", round(a0 - 0.05, 3), 0.3))

cap = f'''<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .cap {{ position: absolute; left: 0; right: 0; top: 0; height: 3840px; overflow: visible; }}
    .cap-in {{ position: absolute; left: 160px; right: 160px; top: 2080px; text-align: center; }}
    .cline {{ position: relative; display: inline; font-family: "Poppins", sans-serif; font-weight: 900; font-size: 150px; line-height: 1.34; }}
    .cap-in.fast {{ top: 1900px; }}
    .cap-in.fast .cline {{ font-size: 104px; font-weight: 800; line-height: 1.3; }}
    .cw {{ position: relative; display: inline-block; margin: 0 6px; }}
    @font-face {{ font-family: "Cairo"; src: url("assets/fonts/cairo-900.woff2") format("woff2"); font-weight: 900; }}
    #hk2-flash {{ position: absolute; inset: 0; background: #ffffff; opacity: 0; }}
    #hk2-tag {{ position: absolute; left: 0; right: 0; top: 1560px; text-align: center; }}
    #hk2-tag-in {{ display: inline-block; padding: 20px 60px; border-radius: 999px; background: #141018; color: #ffd23f; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 62px; letter-spacing: 12px; line-height: 1; box-shadow: 0 14px 40px rgba(0, 0, 0, 0.45); }}
    #hk2-title {{ position: absolute; left: 0; right: 0; top: 1730px; text-align: center; white-space: nowrap; }}
    #hk2-box {{ position: relative; display: inline-block; overflow: hidden; padding: 34px 70px 38px; border-radius: 48px; background: #ffd23f; box-shadow: 0 30px 80px rgba(0, 0, 0, 0.5); }}
    #hk2-t {{ position: relative; display: inline-block; font-family: "Montserrat", sans-serif; font-weight: 900; line-height: 1; letter-spacing: -2px; color: #141018; }}
    #hk2-shine {{ position: absolute; top: -40px; bottom: -40px; left: 50%; width: 260px; margin-left: -130px; transform: rotate(18deg); background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.75), rgba(255,255,255,0)); }}
    .ar-head {{ position: absolute; left: 0; right: 0; top: 230px; text-align: center; }}
    .ar-h {{ display: inline-block; font-family: "Cairo", sans-serif; font-weight: 900; font-size: 150px; line-height: 1.35; color: #ffffff; text-shadow: 0 6px 0 rgba(0, 0, 0, 0.35), 0 14px 40px rgba(0, 0, 0, 0.65); }}
    .ar-line {{ width: 520px; height: 18px; margin: 4px auto 0; border-radius: 9px; background: #ffd23f; transform-origin: 50% 50%; }}
    .ar-tag-old {{ display: none; }}
    .ar-tag-old span {{ display: inline-block; padding: 14px 44px; border-radius: 999px; background: rgba(20, 16, 24, 0.85); color: #ffffff; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 50px; letter-spacing: 8px; line-height: 1; }}
    .ar-box-row {{ position: absolute; left: 0; right: 0; top: 1950px; text-align: center; }}
    .ar-box {{ display: inline-block; padding: 18px 64px 36px; border-radius: 40px; background: #ffd23f; color: #141018; font-family: "Cairo", sans-serif; font-weight: 900; font-size: 170px; line-height: 1.3; box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45); }}
    .ct-row {{ position: absolute; left: 0; right: 0; top: 2380px; text-align: center; }}
    .ct-card {{ display: inline-block; padding: 34px 40px; border-radius: 60px; background: rgba(255, 255, 255, 0.96); box-shadow: 0 30px 80px rgba(0, 0, 0, 0.45); white-space: nowrap; }}
    .ct-btn {{ position: relative; display: inline-block; margin: 0 18px; padding: 30px 64px; border-radius: 40px; background: #e7ecf3; color: #141018; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 92px; line-height: 1; vertical-align: middle; }}
    .ct-ic {{ display: inline-block; }}
    .ct-fol {{ min-width: 620px; text-align: center; }}
    .ct-f2 {{ position: absolute; left: 0; right: 0; top: 30px; text-align: center; opacity: 0; }}
    .ct-heart {{ position: absolute; left: 50%; top: 40px; margin-left: -40px; font-size: 90px; color: #ff3d7f; opacity: 0; }}
    .ct-hand {{ position: absolute; left: 50%; top: 120px; margin-left: -70px; font-size: 170px; opacity: 0; }}
    .sl-sub {{ margin-top: 18px; font-family: "Montserrat", sans-serif; font-weight: 800; font-size: 56px; letter-spacing: 14px; color: #ffffff; text-shadow: 0 4px 16px rgba(0, 0, 0, 0.6); }}
    .cemo-row {{ position: absolute; left: 0; right: 0; top: 1800px; text-align: center; }}
    .cemo {{ display: inline-block; font-size: 190px; line-height: 1; filter: drop-shadow(0 10px 24px rgba(0, 0, 0, 0.45)); }}
    .lang-top {{ position: absolute; left: 0; right: 0; top: 190px; text-align: center; }}
    .lang-ar {{ display: inline-block; padding: 14px 44px; border-radius: 999px; background: rgba(20, 16, 24, 0.82); color: #ffffff; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 50px; letter-spacing: 8px; line-height: 1; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); }}
    .ltag {{ position: absolute; left: 0; right: 0; top: 190px; text-align: center; }}
    .ltag span {{ display: inline-block; padding: 14px 44px; border-radius: 999px; background: #ffd23f; color: #141018; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 50px; letter-spacing: 8px; line-height: 1; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); }}
    .pill {{ position: absolute; left: -24px; right: -24px; top: 14px; bottom: 6px; border-radius: 34px; background: #ffd23f; }}
    .pill.key {{ background: linear-gradient(135deg, #ffe066, #ff9f1c); }}
    .ct {{ position: relative; color: #ffffff; text-shadow: 0 8px 34px rgba(0, 0, 0, 0.6), 0 2px 4px rgba(0, 0, 0, 0.5); }}
    .cstrike {{ position: absolute; left: -30px; right: -30px; top: 50%; height: 30px; margin-top: -15px; border-radius: 15px; background: #ff3b30; transform-origin: 0 50%; }}
    .clab {{ position: absolute; left: 0; right: 0; top: 1540px; width: fit-content; margin: 0 auto; padding: 18px 50px; border-radius: 999px; background: #e0241b; text-align: center; font-family: "Poppins", sans-serif; font-weight: 800; font-size: 76px; letter-spacing: 6px; line-height: 1.2; color: #ffffff; }}
    .big-in {{ position: absolute; left: 0; right: 0; top: 0; height: 3840px; }}
    .bigw {{ position: absolute; left: 0; right: 0; top: 2000px; text-align: center; font-family: "Poppins", sans-serif; font-weight: 900; line-height: 1; letter-spacing: -4px; opacity: 0; }}
    .bigw span {{ color: #ffffff; text-shadow: 0 14px 50px rgba(0, 0, 0, 0.6), 0 3px 6px rgba(0, 0, 0, 0.45); }}
    .bigw.key span {{ background: linear-gradient(180deg, #fff1a8 0%, #ffd23f 45%, #ff8a00 100%); -webkit-background-clip: text; background-clip: text; color: transparent; text-shadow: none; filter: drop-shadow(0 14px 40px rgba(0, 0, 0, 0.55)); }}
    .kara-row {{ position: absolute; left: 0; right: 0; top: 2440px; text-align: center; }}
    .kara {{ display: inline-block; max-width: 1840px; padding: 26px 56px; border-radius: 60px; background: rgba(11, 11, 11, 0.6); font-family: "Poppins", sans-serif; font-weight: 800; font-size: 84px; line-height: 1.3; }}
    .kw {{ display: inline-block; color: rgba(255, 255, 255, 0.45); }}
    #hook {{ position: absolute; left: 0; right: 0; top: 0; height: 3840px; }}
    #hk-kick {{ position: absolute; left: 0; right: 0; top: 1480px; text-align: center; }}
    #hk-kick-in {{ display: inline-block; padding: 22px 64px; background: #ffd23f; color: #0b0b0b; font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 74px; letter-spacing: 12px; line-height: 1; box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35); }}
    #hk-title {{ position: absolute; left: 0; right: 0; top: 1700px; text-align: center; white-space: nowrap; font-family: "Montserrat", sans-serif; font-weight: 900; line-height: 1; }}
    .hk-w {{ display: inline-block; font-size: 260px; letter-spacing: -6px; color: #ffffff; text-shadow: 0 16px 50px rgba(0, 0, 0, 0.6); }}
    #hk-vs {{ display: inline-block; margin: 0 40px; font-family: "Playfair Display", serif; font-style: italic; font-size: 200px; background: linear-gradient(100deg, #ffd23f, #ff9f43 50%, #ff3d7f); -webkit-background-clip: text; background-clip: text; color: transparent; filter: drop-shadow(0 0 3px rgba(0, 0, 0, 0.95)) drop-shadow(0 0 22px rgba(0, 0, 0, 0.8)); }}
    #hk-l2 {{ position: absolute; left: 0; right: 0; top: 1990px; text-align: center; white-space: nowrap; font-family: "Montserrat", sans-serif; font-weight: 900; line-height: 1; }}
    #hk-vs2 {{ display: inline-block; margin: 0 40px; font-family: "Playfair Display", serif; font-style: italic; font-size: 200px; background: linear-gradient(100deg, #ffd23f, #ff9f43 50%, #ff3d7f); -webkit-background-clip: text; background-clip: text; color: transparent; filter: drop-shadow(0 0 3px rgba(0, 0, 0, 0.95)) drop-shadow(0 0 22px rgba(0, 0, 0, 0.8)); }}
    #hk-q {{ position: absolute; left: 0; right: 0; top: 2030px; text-align: center; font-family: "Montserrat", sans-serif; font-weight: 800; font-size: 96px; line-height: 1.2; color: #ffd23f; text-shadow: 0 0 4px rgba(0, 0, 0, 0.9), 0 8px 30px rgba(0, 0, 0, 0.7); }}
    #replay-tag {{ position: absolute; left: 0; right: 0; top: 0; height: 3840px; }}
    #replay-in {{
      position: absolute; left: 0; right: 0; top: 520px; margin: 0 auto; width: 1500px; padding: 34px 0; border-radius: 999px; text-align: center;
      background: linear-gradient(100deg, #d81b60, #e8590c); font-family: "Poppins", sans-serif; font-weight: 900; font-size: 92px; line-height: 1; color: #fff;
      box-shadow: 0 30px 80px rgba(255, 61, 127, 0.45);
    }}
    #replay-ic {{ display: inline-block; }}
    .g-in {{ position: absolute; left: 140px; right: 140px; top: 1720px; text-align: center; }}
    .gline {{ font-family: "Montserrat", sans-serif; font-weight: 900; font-size: 150px; line-height: 1.25; color: #ffffff; }}
    .gl {{ display: inline-block; text-shadow: 0 12px 40px rgba(0, 0, 0, 0.6); }}
    .gk {{
      display: inline-block; padding: 0 24px 20px; font-family: "Playfair Display", serif; font-style: italic; font-weight: 900; font-size: 250px; line-height: 1.05;
      background: linear-gradient(100deg, #fff1c9 0%, #ffd23f 25%, #ff9f43 50%, #ff3d7f 75%, #ffd23f 100%); background-size: 200% 100%;
      -webkit-background-clip: text; background-clip: text; color: transparent;
      filter: drop-shadow(0 0 3px rgba(0, 0, 0, 0.95)) drop-shadow(0 0 22px rgba(0, 0, 0, 0.8)) drop-shadow(0 14px 30px rgba(0, 0, 0, 0.6));
    }}
    .gsw {{ position: absolute; left: 50%; margin-left: -500px; bottom: -70px; }}
    .gstar {{ position: absolute; left: 50%; top: 50%; margin-left: -36px; margin-top: -36px; width: 72px; height: 72px; background: #ffd23f; clip-path: polygon(50% 0, 61% 39%, 100% 50%, 61% 61%, 50% 100%, 39% 61%, 0 50%, 39% 39%); opacity: 0; }}
{BR_CSS}
  </style>
  <div id="root" data-composition-id="captions" data-width="2160" data-height="3840">
    <svg width="0" height="0" style="position: absolute"><defs><linearGradient id="gGrad" x1="0" x2="1" y1="0" y2="0"><stop offset="0%" stop-color="#ffd23f" /><stop offset="55%" stop-color="#ff9f43" /><stop offset="100%" stop-color="#ff3d7f" /></linearGradient></defs></svg>
{chr(10).join(html)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
    window.__timelines["captions"] = tl;
  </script>
</template>
'''
open(f"{P}/compositions/captions.html", "w").write(cap)

F = FOLLOW
for (i, f, s, v) in [("fo-whoosh", "whoosh", F + 0.02, 0.35), ("fo-pop", "pop", F + 0.12, 0.5), ("fo-avatar", "pop2", F + 0.48, 0.45),
                     ("fo-click", "click", F + 1.85, 0.8), ("fo-ding", "ding", F + 1.91, 0.5), ("fo-toast", "pop", F + 2.05, 0.45), ("fo-exit", "whoosh", F + 3.25, 0.35)]:
    sfx.append((i, f, round(s, 3), v))
lens = {"whoosh": 0.28, "pop": 0.12, "pop2": 0.08, "ding": 0.69, "click": 0.1}
tracks = [[] for _ in range(5)]
aud = []
for (i, f, s, v) in sfx:
    for ti, tr in enumerate(tracks):
        if all(s >= e + 0.01 or s + lens[f] <= st - 0.01 for st, e in tr):
            tr.append((s, s + lens[f])); break
    aud.append(f'      <audio id="sfx-{i}" class="clip" src="assets/sfx/{f}.ogg" data-start="{s}" data-duration="{lens[f]}" data-track-index="{10+ti}" data-volume="{v}"></audio>')

rvid = "\n".join(
    f'''      <video id="rp{k}" class="clip rp" src="assets/footage.mp4" data-start="{round(ts,3)}" data-duration="{round(b - a + (REND - ts - (b - a) if k == len(rclips) - 1 else 0),3)}" data-media-start="{a}" data-track-index="{2 + k%2}" data-has-audio="true" data-volume="1" playsinline></video>'''
    for k, (ts, a, b) in enumerate(rclips))
punches = ",\n        ".join(f"[{g['words'][0][1]}, 1.045]" for g in groups if g["kind"] == "sent")
sec_host = ""
streak_js = ""
vig_html = (f'      <div id="vignette" class="clip" data-start="0" data-duration="{round(REND,3)}" data-track-index="14" data-layout-ignore></div>' if spec.get("caption_style") == "karaoke" and not spec.get("no_vignette") else "")
wm = spec.get("watermark")
wm_html = (f'      <div id="watermark" class="clip" data-layout-ignore data-start="0" data-duration="{round(REND,3)}" data-track-index="3">{wm}</div>' if wm else "")
if sections:
    last = max(s["end"] for s in sections)
    sec_host = (f'      <div id="sections" data-composition-id="sections" data-composition-src="compositions/sections.html" data-start="0" data-duration="{round(last + 0.1,3)}" data-track-index="7" data-track-kind="graphics" data-width="2160" data-height="3840" style="z-index: 6"></div>\n'
                + "\n".join(f'      <div id="streak{i}" class="clip streak" data-start="{round(s["start"]-0.15,3)}" data-duration="0.6" data-track-index="8" data-layout-ignore></div>' for i, s in enumerate(sections)))
    streak_js = "\n".join(f'      tl.fromTo("#streak{i}", {{ x: 0, rotation: 18, opacity: 0 }}, {{ x: 4200, rotation: 18, opacity: 1, duration: 0.55, ease: "power2.inOut" }}, {round(s["start"]-0.15,3)});' for i, s in enumerate(sections))
idx = f'''<!doctype html>
<html lang="en" data-resolution="portrait-4k">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=2160, height=3840" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 2160px; height: 3840px; overflow: hidden; background: #07090f; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
      #cam, #punch {{ position: absolute; inset: 0; transform-origin: 50% 30%; }}
      #cam {{ z-index: 1; }}
      #footage, .rp {{ position: absolute; left: 0; top: 0; width: 2160px; height: 3840px; object-fit: cover; }}
      .streak {{
        position: absolute; left: -1600px; top: -600px; width: 1100px; height: 5040px; z-index: 9; opacity: 0; mix-blend-mode: screen;
        background: linear-gradient(90deg, rgba(255,210,63,0) 0%, rgba(255,159,67,0.55) 35%, rgba(255,255,255,0.85) 50%, rgba(255,61,127,0.55) 65%, rgba(255,61,127,0) 100%);
      }}
      #watermark {{
        position: absolute; left: 0; right: 0; top: 900px; z-index: 6; text-align: center;
        font-family: "Montserrat", sans-serif; font-weight: 700; font-size: 66px; letter-spacing: 3px; line-height: 1.2;
        color: rgba(255, 255, 255, 0.42); text-shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
      }}
      #vignette {{ position: absolute; inset: 0; z-index: 3; background: radial-gradient(ellipse 70% 58% at 50% 42%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%); }}
      #replay-shade {{ position: absolute; inset: 0; z-index: 2; box-shadow: inset 0 0 0 26px #ff3d7f; }}
      #shade {{
        position: absolute; inset: 0; z-index: 2;
        background: linear-gradient(to bottom, rgba(0,0,0,0) 45%, rgba(0,0,0,0.45) 70%, rgba(0,0,0,0.6) 100%),
          radial-gradient(ellipse 75% 60% at 50% 38%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.35) 100%);
      }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="2160" data-height="3840">
      <div id="cam">
        <div id="punch">
          <video id="footage" class="clip" src="assets/footage.mp4" data-start="0" data-duration="{FOOT}" data-track-index="0" data-has-audio="true" data-volume="1" playsinline></video>
{rvid}
        </div>
      </div>
      <div id="shade" class="clip" data-start="0" data-duration="{round(REND,3)}" data-track-index="1"></div>
      <div id="replay-shade" class="clip" data-start="{R0}" data-duration="{round(REND-R0,3)}" data-track-index="4"></div>
{vig_html}
{sec_host}
{wm_html}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{round(REND,3)}" data-track-index="5" data-track-kind="captions" data-width="2160" data-height="3840" style="z-index: 7"></div>
      <div id="follow" data-composition-id="follow" data-composition-src="compositions/follow.html" data-start="{round(FOLLOW,3)}" data-duration="3.8" data-track-index="6" data-track-kind="graphics" data-width="2160" data-height="3840" style="z-index: 11"></div>
      <!-- Music bed at 20% (Mixkit #1168 "Coffee or Tea", Mixkit Stock Music Free License) -->
      <audio id="music" class="clip" src="assets/music.mp3" data-start="0" data-duration="{TOTAL}" data-track-index="9" data-volume="0.2"></audio>
      <!-- Sound effects (CC0) -->
{chr(10).join(aud)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#cam", {{ scale: 1.02 }}, {{ scale: 1.08, duration: {FOOT}, ease: "none" }}, 0);
      tl.to("#cam", {{ scale: 1.04, duration: 0.3, ease: "power2.out" }}, {FOOT});
      tl.set("#punch", {{ scale: 1 }}, 0);
      [
        {punches}
      ].forEach(([t, s]) => {{
        tl.to("#punch", {{ scale: s, duration: 0.2, ease: "back.out(2)" }}, t);
        tl.to("#punch", {{ scale: 1, duration: 0.7, ease: "power2.inOut" }}, t + 1.2);
      }});
{streak_js}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
'''
open(f"{P}/index.html", "w").write(idx)
print(json.dumps({"total": TOTAL, "replay_start": R0, "follow": round(FOLLOW, 3), "groups": len(groups), "replay_groups": len(rgroups)}))

# Colour theme: swap the default palette (fonts untouched) in every generated file.
THEMES = {
    "mint": {"#ffd23f": "#3ef0b4", "255,210,63": "62,240,180", "255, 210, 63": "62, 240, 180",
             "#ff3d7f": "#8b5cff", "255,61,127": "139,92,255", "255, 61, 127": "139, 92, 255",
             "#ff9f43": "#ffb020", "255,159,67": "255,176,32", "255, 159, 67": "255, 176, 32",
             "#d81b60": "#6d3cff", "#e8590c": "#14b88a", "#fff1c9": "#dcfff2",
             "#141018": "#0d1533", "20, 16, 24": "13, 21, 51", "20,16,24": "13,21,51"},
}
def palette_map(pl):
    """Build a colour swap from {accent, second, third, dark, cream, replay1, replay2} hex values."""
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    m = {}
    for src, key in [("#ffd23f", "accent"), ("#ff3d7f", "second"), ("#ff9f43", "third"), ("#141018", "dark")]:
        r, g, b = rgb(pl[key]); sr, sg, sb = rgb(src)
        m[src] = pl[key]; m[f"{sr},{sg},{sb}"] = f"{r},{g},{b}"; m[f"{sr}, {sg}, {sb}"] = f"{r}, {g}, {b}"
    m.update({"#fff1c9": pl["cream"], "#d81b60": pl["replay1"], "#e8590c": pl["replay2"],
              "#ffe066": pl.get("light", pl["accent"]), "#ff9f1c": pl["third"], "#fff1a8": pl["cream"], "#ff8a00": pl["third"]})
    return m
th = palette_map(spec["theme"]) if isinstance(spec.get("theme"), dict) else THEMES.get(spec.get("theme", ""))
if th:
    import re
    pat = re.compile("|".join(re.escape(k) for k in sorted(th, key=len, reverse=True)), re.I)
    for fp in [f"{P}/index.html"] + [f"{P}/compositions/{f}" for f in os.listdir(f"{P}/compositions")]:
        txt = open(fp).read()
        open(fp, "w").write(pat.sub(lambda m: th[m.group(0).lower()], txt))

# Move the caption stack down when the face sits low in the frame.
if spec.get("cap_shift"):
    import re
    fp = f"{P}/compositions/captions.html"
    txt = open(fp).read()
    for sel in [".cap-in", ".bigw", ".kara-row", ".cemo-row", ".ar-box-row", "#hk2-tag", "#hk2-title"]:
        txt, n = re.subn(rf"(\n    {re.escape(sel)} {{[^}}]*?top: )(\d+)px", lambda m: f"{m[1]}{int(m[2]) + spec['cap_shift']}px", txt, count=1)
        assert n, sel
    txt, n = re.subn(r"(\n    \.br-card \{[^}]*?top: )2230px", r"\g<1>2430px", txt, count=1)
    assert n, ".br-card"
    txt = txt.replace("top: 2050px; font-size: 130px", "top: 2250px; font-size: 130px")
    open(fp, "w").write(txt)
