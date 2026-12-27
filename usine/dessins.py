"""Personnages dessinés par le code pour les posts : des joueurs inventés, jamais le portrait d'une vraie personne, aucun blason.

joueur("crie", 540, 1000, 1.2, maillot="#ff2b40", num=9) → un morceau de SVG. (x, y) = le sol entre les pieds ; k = échelle (1 = 600 px de haut)."""
from __future__ import annotations

TRAIT = "#0a0c12"
# tête, hanches, coude/main gauche, coude/main droite, genou/pied gauche, genou/pied droit (y négatif = vers le haut) ; bras devant le corps ?
POSES = {
    "debout": dict(t=(0, -508), h=(0, -262), g=((-104, -318), (-112, -222)), d=((104, -318), (112, -222)), jg=((-40, -132), (-52, -8)), jd=((40, -132), (52, -8))),
    "croises": dict(t=(0, -508), h=(0, -262), g=((-112, -322), (44, -334)), d=((112, -318), (-44, -312)), jg=((-46, -132), (-62, -8)), jd=((46, -132), (62, -8)), devant=1),
    "crie": dict(t=(10, -504), h=(0, -262), g=((-128, -372), (-78, -470)), d=((128, -400), (236, -436)), jg=((-54, -132), (-84, -8)), jd=((50, -136), (76, -8))),
    "epaules": dict(t=(0, -500), h=(0, -262), g=((-110, -328), (-190, -372)), d=((110, -328), (190, -372)), jg=((-42, -132), (-56, -8)), jd=((42, -132), (56, -8))),
    "court": dict(t=(58, -500), h=(-14, -268), g=((-96, -352), (-134, -262)), d=((126, -332), (176, -416)), jg=((-62, -152), (-186, -148)), jd=((92, -196), (108, -62)), incl=1),
    "frappe": dict(t=(-44, -500), h=(0, -268), g=((-142, -388), (-226, -340)), d=((94, -400), (170, -452)), jg=((-26, -134), (-46, -8)), jd=((104, -200), (214, -152)), incl=1),
    "telephone": dict(t=(-6, -502), h=(0, -262), g=((-104, -318), (-106, -224)), d=((150, -330), (176, -430)), jg=((-40, -132), (-52, -8)), jd=((40, -132), (52, -8)), devant=2),
    "victoire": dict(t=(0, -508), h=(0, -262), g=((-122, -470), (-150, -586)), d=((122, -470), (150, -586)), jg=((-56, -134), (-86, -8)), jd=((56, -134), (86, -8))),
    "tete": dict(t=(0, -496), h=(0, -262), g=((-142, -432), (-62, -540)), d=((142, -432), (62, -540)), jg=((-40, -132), (-54, -8)), jd=((40, -132), (54, -8)), devant=1),
    "plonge": dict(t=(196, -350), h=(-30, -230), g=((236, -262), (330, -330)), d=((262, -410), (352, -414)), jg=((-140, -170), (-250, -206)), jd=((-128, -258), (-236, -318)), couche=1),
}


def _bouche(e: str) -> str:
    o = f'fill="none" stroke="{TRAIT}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"'
    yeux = f'<circle cx="-20" cy="-4" r="7" fill="{TRAIT}"/><circle cx="20" cy="-4" r="7" fill="{TRAIT}"/>'
    return {
        "neutre": yeux + f'<path d="M-15 28H15" {o}/>',
        "content": yeux + f'<path d="M-20 22Q0 44 20 22" {o}/>',
        "fier": f'<path d="M-30-6Q-20-14-10-6M10-6Q20-14 30-6" {o}/><path d="M-14 28Q6 36 20 20" {o}/>',
        "crie": f'<path d="M-32-20L-10-10M32-20L10-10" {o}/><circle cx="-19" cy="0" r="6" fill="{TRAIT}"/><circle cx="19" cy="0" r="6" fill="{TRAIT}"/><ellipse cx="0" cy="30" rx="17" ry="19" fill="{TRAIT}"/><path d="M-9 38Q0 30 9 38Q0 48-9 38Z" fill="#ff5a68"/>',
        "panique": f'<circle cx="-20" cy="-4" r="13" fill="#fff" stroke="{TRAIT}" stroke-width="5"/><circle cx="20" cy="-4" r="13" fill="#fff" stroke="{TRAIT}" stroke-width="5"/><circle cx="-20" cy="-3" r="5" fill="{TRAIT}"/><circle cx="20" cy="-3" r="5" fill="{TRAIT}"/><path d="M-18 32Q-9 22 0 32T18 32" {o}/>',
        "triste": yeux + f'<path d="M-32-24L-12-30M32-24L12-30M-16 34Q0 20 16 34" {o}/>',
    }[e]


def _cheveux(c: str, coul: str) -> str:
    return {
        "court": f'<path d="M-56-8C-62-70-24-78 4-76C46-74 62-44 56-8C48-30 40-40 22-40C-4-40-30-44-42-36C-50-28-52-18-56-8Z" fill="{coul}" stroke="{TRAIT}" stroke-width="7" stroke-linejoin="round"/>',
        "crete": f'<path d="M-40-40C-34-104 0-112 14-110C40-104 46-70 40-40C20-54-20-54-40-40Z" fill="{coul}" stroke="{TRAIT}" stroke-width="7" stroke-linejoin="round"/>',
        "boucles": "".join(f'<circle cx="{a}" cy="{b}" r="24" fill="{coul}" stroke="{TRAIT}" stroke-width="7"/>' for a, b in ((-48, -26), (48, -26), (-32, -54), (32, -54), (0, -64))) + f'<path d="M-48-26Q-40-52 0-60T48-26Q20-42 0-42T-48-26Z" fill="{coul}"/>',
        "chauve": "",
        "bandeau": f'<path d="M-56-8C-62-70-24-78 4-76C46-74 62-44 56-8L50-24H-50Z" fill="{coul}" stroke="{TRAIT}" stroke-width="7" stroke-linejoin="round"/><path d="M-55-34H55V-16H-55Z" fill="#fff" stroke="{TRAIT}" stroke-width="6"/>',
        "long": f'<path d="M-58 44C-74-20-64-80 0-78C64-80 74-20 58 44L44 40C50-4 44-34 22-38C-4-42-34-40-42-30C-50-10-48 16-44 40Z" fill="{coul}" stroke="{TRAIT}" stroke-width="7" stroke-linejoin="round"/>',
    }[c]


def joueur(pose: str, x: float, y: float, k: float = 1.0, maillot="#ff2b40", bande="", short="#ffffff", bas="", peau="#c98b62", cheveux="court", teinte="#1b1412", num="", visage="neutre",
           pieds="#111318", gants=False, miroir=False, ventre=0, extra="") -> str:
    p, bas = POSES[pose], bas or maillot
    tx, ty = p["t"]
    hx, hy = p["h"]
    if p.get("couche"):                                     # plongeon : le buste suit la ligne tête-hanches
        eg, ed, hg, hd = (150, -300), (118, -392), (hx, hy + 44), (hx, hy - 44)
    else:
        dx = (tx - hx) * .72 if p.get("incl") else 0
        eg, ed, hg, hd = (hx + dx - 78, -428), (hx + dx + 78, -428), (hx - 58, hy), (hx + 58, hy)

    def trait(pts, l, c):
        d = "M" + "L".join(f"{a:.0f} {b:.0f}" for a, b in pts)
        return (f'<path d="{d}" fill="none" stroke="{TRAIT}" stroke-width="{l + 16}" stroke-linecap="round" stroke-linejoin="round"/>', f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{l}" stroke-linecap="round" stroke-linejoin="round"/>')

    def entre(a, b, t):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def bras(ep, c, m):
        manche = entre(ep, c, .72)
        a, b = trait([ep, c, m], 40, peau), trait([ep, manche], 58, maillot)
        g = f'<circle cx="{m[0]}" cy="{m[1]}" r="{38 if gants else 27}" fill="{"#ffd21f" if gants else peau}" stroke="{TRAIT}" stroke-width="8"/>'
        return a[0] + a[1] + g + b[0] + b[1]

    def jambe(h, g, f):
        ch, cu = trait([h, g, entre(g, f, .8)], 50, peau), trait([entre(g, f, .22), entre(g, f, .8)], 54, bas)
        s = 1 if f[0] >= h[0] else -1
        pied = f'<path d="M{f[0] - 30 * s:.0f} {f[1] - 26:.0f}H{f[0] + 24 * s:.0f}Q{f[0] + 72 * s:.0f} {f[1] - 16:.0f} {f[0] + 66 * s:.0f} {f[1] + 12:.0f}H{f[0] - 30 * s:.0f}Z" fill="{pieds}" stroke="{TRAIT}" stroke-width="8" stroke-linejoin="round"/>'
        cuisse = trait([h, entre(h, g, .62)], 74, short)
        return ch[0] + ch[1] + cu[0] + cu[1] + pied + cuisse[0] + cuisse[1]

    v = ventre
    tronc = (f'M{eg[0]} {eg[1]}Q{(eg[0] + ed[0]) / 2} {eg[1] - 26} {ed[0]} {ed[1]}Q{hd[0] + 14 + v} {(ed[1] + hd[1]) / 2 + 30} {hd[0]} {hd[1] + 14}H{hg[0]}Q{hg[0] - 14 - v} {(eg[1] + hg[1]) / 2 + 30} {eg[0]} {eg[1]}Z' if not p.get("couche")
             else f'M{eg[0]} {eg[1]}L{ed[0]} {ed[1]}L{hd[0]} {hd[1]}L{hg[0]} {hg[1]}Z')
    ident = f"t{abs(hash((pose, x, y, k)))}"
    mx, my = (eg[0] + ed[0] + hg[0] + hd[0]) / 4, (eg[1] + ed[1] + hg[1] + hd[1]) / 4
    corps = (f'<path d="{tronc}" fill="{maillot}" stroke="{TRAIT}" stroke-width="16" stroke-linejoin="round"/><clipPath id="{ident}"><path d="{tronc}"/></clipPath>'
             + (f'<g clip-path="url(#{ident})"><path d="M{mx - 24} -520H{mx + 24}V-200H{mx - 24}Z" fill="{bande}"/></g>' if bande else "") + f'<path d="{tronc}" fill="{maillot if not bande else "none"}"/>'
             + (f'<text transform="translate({mx:.0f} {my + 34:.0f}){" scale(-1 1)" if miroir else ""}" text-anchor="middle" font-family="A" font-size="104" fill="#fff" stroke="{TRAIT}" stroke-width="12" paint-order="stroke">{num}</text>' if num != "" and not (p.get("devant") == 1 and pose == "croises") else ""))
    cou = trait([entre((mx, eg[1]), (tx, ty), .1), (tx, ty)], 40, peau)
    tete = (f'<g transform="translate({tx} {ty})"><circle cx="-56" cy="4" r="13" fill="{peau}" stroke="{TRAIT}" stroke-width="7"/><circle cx="56" cy="4" r="13" fill="{peau}" stroke="{TRAIT}" stroke-width="7"/>'
            f'<rect x="-55" y="-66" width="110" height="130" rx="52" fill="{peau}" stroke="{TRAIT}" stroke-width="9"/>{_bouche(visage)}{_cheveux(cheveux, teinte)}</g>')
    bg, bd = bras((eg[0] + 14, eg[1] + 22), *p["g"]), bras((ed[0] - 14, ed[1] + 22), *p["d"])
    dv = p.get("devant", 0)
    ordre = [bg if dv != 1 else "", bd if dv == 0 else "", jambe((hx - 28, hy + 10), *p["jg"]), jambe((hx + 28, hy + 10), *p["jd"]), cou[0] + cou[1], corps, tete, (bg + bd) if dv == 1 else bd if dv == 2 else "", extra]
    ombre = f'<ellipse cx="0" cy="14" rx="{190 if p.get("couche") else 130}" ry="22" fill="#000" opacity=".42"/>'
    return f'<g transform="translate({x} {y}) scale({-k if miroir else k} {k})">{ombre}{"".join(ordre)}</g>'


def ballon(x: float, y: float, r: float = 46) -> str:
    import math
    pts = lambda a0, R, n=5: " ".join(f"{R * math.cos(a0 + 2 * math.pi * i / n):.1f},{R * math.sin(a0 + 2 * math.pi * i / n):.1f}" for i in range(n))   # noqa: E731
    lignes = "".join(f'<path d="M{18 * math.cos(a):.1f} {18 * math.sin(a):.1f}L{44 * math.cos(a):.1f} {44 * math.sin(a):.1f}" stroke="{TRAIT}" stroke-width="5"/><circle cx="{47 * math.cos(a):.1f}" cy="{47 * math.sin(a):.1f}" r="11" fill="{TRAIT}"/>' for a in [-math.pi / 2 + 2 * math.pi * i / 5 for i in range(5)])
    ident = f"b{int(x)}{int(y)}"
    return (f'<g transform="translate({x} {y}) scale({r / 50})"><clipPath id="{ident}"><circle r="49"/></clipPath><circle r="50" fill="#fff"/><g clip-path="url(#{ident})">{lignes}</g><polygon points="{pts(-math.pi / 2, 20)}" fill="{TRAIT}"/>'
            f'<circle r="50" fill="none" stroke="{TRAIT}" stroke-width="8"/></g>')


def maillot(x: float, y: float, k: float, coul: str, num="", bande="", texte="#fff") -> str:
    """Un maillot à plat, sans blason ni sponsor."""
    c = "M-62-118C-30-88 30-88 62-118L150-74 116 14 78-4V118H-78V-4L-116 14-150-74Z"
    return (f'<g transform="translate({x} {y}) scale({k})"><path d="{c}" fill="{coul}" stroke="{TRAIT}" stroke-width="10" stroke-linejoin="round"/>' + (f'<path d="M-26-100Q0-92 26-100V113H-26Z" fill="{bande}"/>' if bande else "")
            + f'<text x="0" y="66" text-anchor="middle" font-family="A" font-size="112" fill="{texte}" stroke="{TRAIT}" stroke-width="10" paint-order="stroke">{num}</text></g>')


def but(x: float, y: float, l: float, h: float) -> str:
    f = "".join(f"M{x - l / 2 + i * l / 14:.0f} {y - h}V{y}" for i in range(15)) + "".join(f"M{x - l / 2} {y - i * h / 6:.0f}H{x + l / 2}" for i in range(7))
    return f'<path d="{f}" stroke="#fff" stroke-width="3" opacity=".35"/><path d="M{x - l / 2} {y}V{y - h}H{x + l / 2}V{y}" fill="none" stroke="{TRAIT}" stroke-width="34" stroke-linejoin="round"/><path d="M{x - l / 2} {y}V{y - h}H{x + l / 2}V{y}" fill="none" stroke="#fff" stroke-width="20" stroke-linejoin="round"/>'


# LA TROUPE : les personnages de la chaîne, toujours les mêmes (nom, numéro, tête, maillot). C'est ce qui rend Mirabilium reconnaissable, quel que soit le format à la mode.
TROUPE = {
    "Eight": dict(maillot="#ff2b40", num=8, peau="#c98b62", cheveux="court", teinte="#1b1412", short="#20242e", bas="#f4f1e8"),
    "Big Dave": dict(maillot="#1f9d55", num=1, peau="#c98b62", cheveux="court", teinte="#5a3a22", short="#ffffff", bas="#1f9d55", gants=True, ventre=18),
    "Captain Switch": dict(maillot="#2f6fff", num=4, peau="#f1c7a2", cheveux="chauve", short="#ffffff", bas="#2f6fff"),
    "Late Larry": dict(maillot="#8f949e", num=11, peau="#8a5a3b", cheveux="boucles", short="#3a4050", bas="#8f949e"),
    "Trials Tony": dict(maillot="#7a3cff", num=10, peau="#f1c7a2", cheveux="long", teinte="#5a3a22", short="#ffffff", bas="#7a3cff"),
    "Nico New Boots": dict(maillot="#ffd21f", num=7, peau="#c98b62", cheveux="crete", teinte="#e8c14a", short="#20242e", bas="#ffd21f", pieds="#ff4fa3"),
}
FICHES = """OUR CAST (always the same people, the audience must recognise them):
- Eight: number 8, red shirt. Never speaks. Trains alone, sits on the bench, comes back. The hero of every MOTIVATION story.
- Big Dave: the goalkeeper who is not a goalkeeper. Lost a coin toss, still in goal. Terrified, and sometimes does the impossible.
- Captain Switch: number 4, bald. Shouts "switch it!" and never switches it.
- Late Larry: number 11. "On my way."
- Trials Tony: number 10. Had trials once, at a pro club, in 2009. His knee, you see.
- Nico New Boots: pink boots, two touches a game."""
