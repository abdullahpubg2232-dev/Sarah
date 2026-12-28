"""Small hand-drawn SVG scenes for B-roll cards. art(kind, bid, a0, a1) -> (svg, [gsap lines], [(sfx, t)])."""
import math

SK, HAIR = "#c98f6b", "#1c1412"


def _coil(cx, top, h, amp, turns):
    n = turns * 14
    pts = []
    for i in range(n + 1):
        a = i / 14 * 2 * math.pi
        pts.append(f"{cx + amp * math.cos(a):.1f},{top + h * i / n + amp * 0.55 * math.sin(a):.1f}")
    return "M" + " L".join(pts)


def _skull(i, cx, cy, s):
    return (f'<g transform="translate({cx} {cy}) scale({s})"><g id="{i}"><path d="M-80,-20 C-80,-120 80,-120 80,-20 C80,20 60,36 52,50 L52,74 L-52,74 L-52,50 C-60,36 -80,20 -80,-20 Z" fill="#f4ead9"/>'
            f'<ellipse cx="-34" cy="-8" rx="23" ry="27" fill="#0e1626"/><ellipse cx="34" cy="-8" rx="23" ry="27" fill="#0e1626"/><path d="M0,18 L-12,40 L12,40 Z" fill="#0e1626"/>'
            f'<g id="{i}-jaw"><rect x="-46" y="78" width="92" height="30" rx="12" fill="#f4ead9"/><path d="M-22,78 V104 M0,78 V104 M22,78 V104" stroke="#0e1626" stroke-width="6"/></g></g></g>')


def _face(i, brows=True, extra=""):
    b = (f'<path d="M400,205 q45,-34 90,-4 M560,201 q45,-30 90,4" stroke="{HAIR}" stroke-width="13" stroke-linecap="round" fill="none"/>' if brows else "")
    return (f'<ellipse cx="525" cy="235" rx="290" ry="232" fill="{HAIR}"/><ellipse cx="525" cy="290" rx="196" ry="240" fill="{SK}"/>{b}'
            f'<g id="{i}-eyes"><ellipse cx="447" cy="262" rx="26" ry="17" fill="#fff"/><circle cx="447" cy="262" r="14" fill="#5a3218"/><ellipse cx="603" cy="262" rx="26" ry="17" fill="#fff"/><circle cx="603" cy="262" r="14" fill="#5a3218"/></g>'
            f'<path d="M520,300 q-16,46 12,48" stroke="#a56f4e" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M462,412 q63,52 126,0" stroke="#8f3f3a" stroke-width="13" fill="none" stroke-linecap="round"/>{extra}')


def _q(i, x, y):
    return f'<g transform="translate({x} {y})"><text id="{i}-q" text-anchor="middle" font-family="Poppins, sans-serif" font-weight="900" font-size="230" fill="#ffd23f">?</text></g>'


MOLES = [(420, 345), (640, 330), (585, 470), (470, 480), (670, 395)]


def art(kind, i, a0, a1):
    T = lambda d: round(a0 + d, 3)
    js, fx = [], []
    pop = lambda sel, d, e="back.out(3)": js.append(f'    tl.fromTo("{sel}", {{ opacity: 0, scale: 0, transformOrigin: "50% 50%" }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "{e}" }}, {T(d)});')
    reps = lambda dur, d=0.4: max(1, int((a1 - a0 - d) / dur) - 1)
    if kind == "skull":
        b = _skull(f"{i}-sk", 500, 270, 2.3)
        pop(f"#{i}-sk", 0.12); fx.append(("pop", T(0.12)))
        js.append(f'    tl.fromTo("#{i}-sk-jaw", {{ y: 0 }}, {{ y: 16, duration: 0.11, ease: "sine.inOut", yoyo: true, repeat: {reps(0.11, 0.6)} }}, {T(0.5)});')
    elif kind == "beanie":
        ribs = " ".join(f"M{x},388 V488" for x in range(300, 720, 40))
        b = (f'<g id="{i}-hat"><path d="M260,400 C250,170 350,60 500,60 C650,60 750,170 740,400 Z" fill="#33415f"/><path d="M400,75 C350,170 340,280 345,390 M600,75 C650,170 660,280 655,390" stroke="#26324b" stroke-width="10" fill="none"/>'
             f'<rect x="236" y="376" width="528" height="124" rx="40" fill="#455577"/><path d="{ribs}" stroke="#33415f" stroke-width="10"/></g>' + _skull(f"{i}-sk", 500, 262, 1.05))
        js.append(f'    tl.fromTo("#{i}-hat", {{ opacity: 0, y: -420 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "bounce.out" }}, {T(0.1)});')
        pop(f"#{i}-sk", 0.42); fx += [("pop", T(0.42))]
    elif kind == "cap":
        b = (f'<g id="{i}-hat"><path d="M200,390 C200,190 320,110 440,110 C580,110 660,220 660,390 Z" fill="#ff9f43"/><circle cx="440" cy="106" r="18" fill="#ffd23f"/><path d="M440,112 C400,200 395,300 400,390" stroke="#ffd23f" stroke-width="8" fill="none"/>'
             f'<path d="M430,360 C620,340 800,360 880,440 C760,440 600,425 430,415 Z" fill="#ffd23f"/></g>' + _q(i, 850, 280))
        js.append(f'    tl.fromTo("#{i}-hat", {{ opacity: 0, y: -400, rotation: -20, transformOrigin: "50% 50%" }}, {{ opacity: 1, y: 0, rotation: 0, duration: 0.5, ease: "bounce.out" }}, {T(0.12)});')
        js.append(f'    tl.to("#{i}-hat", {{ rotation: 6, duration: 0.5, ease: "sine.inOut", yoyo: true, repeat: {reps(0.5, 1)} }}, {T(0.8)});')
        pop(f"#{i}-q", 0.6); fx += [("pop", T(0.6))]
    elif kind in ("curls", "straight"):
        out = []
        for k in range(9):
            x = 150 + k * 88
            d = _coil(x, 70, 400, 36, 7) if kind == "curls" else f"M{x},50 V500"
            col = ["#ffd23f", "#ff9f43", "#fff1c9"][k % 3]
            out.append(f'<path id="{i}-h{k}" d="{d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" stroke="{col}" stroke-width="{16 if kind == "curls" else 26}" stroke-linecap="round" fill="none" opacity="0"/>')
            js.append(f'    tl.set("#{i}-h{k}", {{ opacity: 1 }}, {T(0.12 + k * 0.05)});')
            js.append(f'    tl.fromTo("#{i}-h{k}", {{ strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.6, ease: "power2.out" }}, {T(0.12 + k * 0.05)});')
        b = "".join(out)
        if kind == "curls":
            js.append(f'    tl.to("#{i}-art", {{ scaleY: 1.06, transformOrigin: "50% 0%", duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: {reps(0.3, 1)} }}, {T(0.8)});')
        else:
            b += f'<g transform="translate(500 330)"><circle id="{i}-qb" r="150" fill="#141018"/></g>' + _q(i, 500, 412)
            pop(f"#{i}-qb", 0.9); pop(f"#{i}-q", 1.0); fx.append(("pop", T(1.0)))
    elif kind in ("moles", "nomoles"):
        dots = "".join(f'<g transform="translate({x} {y})"><circle id="{i}-r{k}" r="34" fill="none" stroke="#ffd23f" stroke-width="8" opacity="0"/><circle id="{i}-m{k}" r="12" fill="#3a1f14"/></g>' for k, (x, y) in enumerate(MOLES))
        b = _face(i, extra=dots)
        for k in range(len(MOLES)):
            t = 0.35 + k * 0.17
            pop(f"#{i}-m{k}", t)
            js.append(f'    tl.fromTo("#{i}-r{k}", {{ opacity: 1, scale: 0.3, transformOrigin: "50% 50%" }}, {{ opacity: 0, scale: 1.7, duration: 0.5, ease: "power2.out" }}, {T(t)});')
            if k % 2 == 0:
                fx.append(("pop2", T(t)))
            if kind == "nomoles":
                js.append(f'    tl.to("#{i}-m{k}", {{ opacity: 0, scale: 0, duration: 0.18, ease: "power2.in" }}, {T(1.45 + k * 0.1)});')
        if kind == "nomoles":
            b += _q(i, 885, 330); pop(f"#{i}-q", 2.05); fx.append(("pop", T(2.05)))
    elif kind == "eye":
        b = (f'<clipPath id="{i}-cp"><path d="M130,280 C280,70 720,70 870,280 C720,490 280,490 130,280 Z"/></clipPath><g id="{i}-lid"><g clip-path="url(#{i}-cp)"><rect width="1000" height="560" fill="#fffaf2"/>'
             f'<g id="{i}-iris"><circle cx="500" cy="280" r="150" fill="#4a2510"/><circle cx="500" cy="280" r="132" fill="#8a4b22"/><circle cx="500" cy="280" r="96" fill="#6b3617"/><circle cx="500" cy="280" r="58" fill="#120a06"/><circle cx="548" cy="228" r="26" fill="#fff"/></g></g>'
             f'<path d="M130,280 C280,70 720,70 870,280" stroke="{HAIR}" stroke-width="26" fill="none" stroke-linecap="round"/><path d="M130,280 C280,490 720,490 870,280" stroke="{SK}" stroke-width="14" fill="none"/></g>')
        js += [f'    tl.fromTo("#{i}-lid", {{ scaleY: 0.03, transformOrigin: "50% 50%" }}, {{ scaleY: 1, duration: 0.3, ease: "power2.out" }}, {T(0.25)});',
               f'    tl.to("#{i}-iris", {{ x: 90, duration: 0.25, ease: "power2.inOut" }}, {T(0.65)});',
               f'    tl.to("#{i}-iris", {{ x: -90, duration: 0.3, ease: "power2.inOut" }}, {T(0.98)});',
               f'    tl.to("#{i}-iris", {{ x: 0, duration: 0.2, ease: "power2.inOut" }}, {T(1.32)});']
        fx.append(("pop", T(0.25)))
    elif kind == "brows":
        b = _face(i, brows=False, extra=(f'<g id="{i}-b1"><path d="M385,210 q55,-52 112,-8" stroke="#0a0706" stroke-width="27" stroke-linecap="round" fill="none"/></g>'
                                         f'<g id="{i}-b2"><path d="M553,202 q57,-44 112,8" stroke="#0a0706" stroke-width="27" stroke-linecap="round" fill="none"/></g>')) + _q(i, 885, 330)
        for k in (1, 2):
            js.append(f'    tl.fromTo("#{i}-b{k}", {{ y: 0 }}, {{ y: -30, duration: 0.16, ease: "sine.inOut", yoyo: true, repeat: {reps(0.16, 0.5) | 1} }}, {T(0.45)});')
        pop(f"#{i}-q", 0.7); fx.append(("pop", T(0.7)))
    else:
        raise SystemExit(f"unknown art {kind}")
    return f'<svg class="br-art" viewBox="0 0 1000 560"><g id="{i}-art">{b}</g></svg>', js, fx
