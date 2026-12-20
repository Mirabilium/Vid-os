"""Direction artistique PAR CATÉGORIE : une vidéo d'horreur ne se raconte, ne se filme et ne sonne pas comme
une enquête ou une vidéo de fun facts. Un seul endroit décide de tout : écriture, décor 3D, lumière, rythme du
montage, étalonnage, musique, bruitages et jeu de la voix.

themes.yaml : chaque thème a une clé `direction:` (horreur | enquete | funfacts | documentaire | conversation).
"""
from __future__ import annotations

from .core import THEMES

# Ton commun à toutes les vidéos : HUMAIN (on raconte à quelqu'un) mais CLINIQUE (précis, sobre, vérifiable).
TON = """TON : humain mais clinique.
- Clinique : précis (dates, lieux, chiffres exacts des faits), sobre, aucune exagération, aucun adjectif qui juge
  à la place du spectateur. On laisse les faits faire leur effet. Quand c'est incertain, on le dit simplement.
- Humain : on raconte à quelqu'un, pas à une foule. Phrases parlées, un « tu » naturel, de petites respirations
  (« et c'est là que ça se complique »), un détail humain (un geste, une habitude, une phrase réelle) qui rend les
  gens réels. Jamais de voix de présentateur, jamais de ton de pub."""

D = {
    "documentaire": {
        "decor": "bureau", "trans": 0.6, "sous_titres": "cinema", "max_plan": 5.5, "grain": 5, "vignette": "PI/4.6", "grade": "",
        "musique": "sombre", "sfx": "papier",
        "transitions": ["fondu", "zoom", "lumiere", "fondu", "glisse"], "trans_s": 0.6,
        "voix": ("Narrateur de mini-documentaire, en français. Voix grave, posée, intime, comme quelqu'un qui "
                 "raconte une histoire vraie étonnante à un ami. Rythme naturel, vraies respirations, silences "
                 "avant les révélations, jamais théâtral, jamais publicitaire."),
        "ecriture": "",
    },
    "horreur": {
        # décor sombre, lampe torche qui balaie, scintillement, caméra qui s'approche lentement, étalonnage froid
        "decor": "horreur", "trans": 0.95, "max_plan": 4.6, "grain": 11, "vignette": "PI/3.4",
        "grade": "eq=saturation=0.55:contrast=1.12:brightness=-0.03,colorbalance=bs=0.07:bm=0.03:rh=-0.03",
        "musique": "horreur", "sfx": "horreur", "sous_titres": "cinema",
        "transitions": ["noir", "fondu", "flou", "noir"], "trans_s": 0.85,   # sobre, inquiétant : pas de mot surligné en couleur
        "voix": ("Narrateur d'histoires vraies qui font peur, en français. Voix basse, lente, presque murmurée par "
                 "moments, très calme, comme quelqu'un qui raconte tard le soir quelque chose qu'il n'arrive pas à "
                 "expliquer. Longs silences avant les détails glaçants. Jamais de cri, jamais de ton exagéré : "
                 "c'est le calme qui fait peur."),
        "ecriture": """DIRECTION HORREUR (le but : que le spectateur ait vraiment peur, sans gore ni invention) :
- La peur naît de ce qu'on ne voit pas : suggère, retarde, laisse un détail anormal s'installer avant de l'expliquer.
- Ancre tout dans le réel et le banal (une maison, une routine, une date précise) : le banal qui déraille fait peur.
- Phrases courtes, de plus en plus courtes vers la révélation. Des sensations (un bruit, une odeur, le froid, le
  silence) seulement si elles sont dans les faits.
- Un détail glaçant tiré des faits, gardé pour la fin ou pour le retournement.
- "effet": "silence" sur la phrase JUSTE AVANT la révélation (la musique se coupe), "effet": "choc" sur LA
  phrase de révélation (coup de son, la caméra se jette sur l'objet). 1 choc par short, 1 par segment en long.
- Respect absolu des victimes réelles. Ce qui est rumeur ou légende est dit comme tel.""",
    },
    "enquete": {
        # tableau d'enquêteur en liège : photos et fiches punaisées, fils rouges qui relient les indices
        "decor": "enquete", "trans": 0.7, "sous_titres": "cinema", "max_plan": 4.8, "grain": 6, "vignette": "PI/4.2",
        "grade": "eq=saturation=0.85:contrast=1.06,colorbalance=bs=0.03:hs=0.02",
        "musique": "enquete", "sfx": "enquete",
        "transitions": ["fondu", "glisse", "zoom", "flou"], "trans_s": 0.55,
        "voix": ("Narrateur de true crime, en français. Voix posée, grave, méthodique, comme un enquêteur qui "
                 "reprend le dossier pièce par pièce. Calme et précis, un peu de tension contenue sur les "
                 "découvertes, respectueux envers les victimes, jamais sensationnaliste."),
        "ecriture": """DIRECTION ENQUÊTE (true crime : une VRAIE enquête, pas un résumé Wikipédia) :
- Construis comme un dossier qu'on rouvre : 1) la scène / le fait qui pose la question (qui ? comment ?)
  2) les indices un par un, dans l'ordre où les enquêteurs les ont trouvés 3) la piste fausse ou l'impasse
  4) le détail qui fait tout basculer 5) la résolution, et ce qu'elle dit des gens.
- Le spectateur enquête avec toi : « premier indice… », « ce que les enquêteurs ne savent pas encore… ».
- Visuels : chaque indice est montré en plein écran (archive ou illustration) au moment où on en parle ;
  documents type « PIÈCE N°3 », « PROCÈS-VERBAL », « TÉMOIN » sur le bureau pour les écrits clés ; lieux en carte.
  Quand les indices se rejoignent, une scène "tableau" pose les pièces concernées sur le bureau, reliées par un
  fil rouge (2 au maximum par short). Relie ce qui est vraiment lié, pas tout avec tout.
- Uniquement des affaires RÉSOLUES. Jamais de nom d'une personne non condamnée présentée comme coupable.
- "effet": "choc" sur la phrase où l'affaire bascule (1 par short).""",
    },
    "funfacts": {
        # lumineux, rapide, objets qui « popent », coupes serrées
        "decor": "clair", "trans": 0.42, "max_plan": 3.2, "grain": 3, "vignette": "PI/5.5",
        "grade": "eq=saturation=1.12:contrast=1.04:brightness=0.02",
        "musique": "lumineux", "sfx": "pop",
        "transitions": ["glisse", "zoom", "fondu", "lumiere"], "trans_s": 0.38,
        "voix": ("Narrateur de vidéos de culture générale, en français. Voix chaleureuse, vive et souriante, "
                 "rythme soutenu mais clair, comme un ami passionné qui a hâte de te raconter le truc suivant. "
                 "Un sourire dans la voix sur les détails drôles, jamais criard, jamais publicitaire."),
        "ecriture": """DIRECTION FUN FACTS (on veut le « attends, quoi ? » toutes les 5 secondes) :
- Une chaîne de faits liés, chacun plus surprenant que le précédent ; le meilleur à la fin.
- Chaque fait : la phrase qui étonne, puis le « pourquoi » en une phrase simple, puis une image concrète.
- Rends les chiffres sensibles par une comparaison exacte du quotidien.
- Humour léger permis (un clin d'œil, une remarque), jamais au détriment de l'exactitude.
- "effet": "choc" sur le fait le plus fou (pop sonore + zoom).""",
    },
    "conversation": {
        "decor": "chat", "trans": 0.3, "max_plan": 99, "grain": 2, "vignette": "PI/6", "grade": "",
        "musique": "lumineux", "sfx": "messages",
        "voix": ("Deux personnages qui s'écrivent et lisent leurs messages à voix haute, en français, naturels "
                 "et vivants, comme deux potes qui se chambrent. Chacun garde sa voix et son caractère."),
        "ecriture": "",
    },
}


# « Look cinéma » commun (série documentaire) : halo sur les hautes lumières (halation), ombres froides /
# lumières chaudes, contraste en S doux, très léger décalage chromatique d'objectif. Réglé par direction.
CINE = {
    "documentaire": {"halo": 0.22, "teinte_halo": (1.0, 0.78, 0.55), "split": 0.05, "s": 0.04},
    "horreur": {"halo": 0.2, "teinte_halo": (0.6, 0.78, 1.0), "split": 0.07, "s": 0.06},
    "enquete": {"halo": 0.2, "teinte_halo": (1.0, 0.8, 0.6), "split": 0.05, "s": 0.05},
    "funfacts": {"halo": 0.14, "teinte_halo": (1.0, 0.9, 0.75), "split": 0.02, "s": 0.02},
    "conversation": {"halo": 0.0, "teinte_halo": (1, 1, 1), "split": 0.0, "s": 0.0},
}


def cine_filter(nom: str, W: int, H: int, tag: str = "c") -> str:
    """Fragment de filtergraph FFmpeg (1 entrée, 1 sortie, sans étiquettes aux extrémités)."""
    c = CINE.get(nom, CINE["documentaire"])
    if not c["halo"] and not c["split"]:
        return "null"
    r, g, b = c["teinte_halo"]
    sp, sc = c["split"], c["s"]
    # le mélange se fait en RVB (en YUV, « screen » décalerait les couleurs vers le magenta)
    return (f"format=gbrp,split[{tag}0][{tag}1];"
            f"[{tag}1]scale=iw/4:ih/4,curves=all='0/0 0.72/0 1/0.85',gblur=sigma=7,"
            f"colorchannelmixer=rr={r}:gg={g}:bb={b},scale={W}:{H}:flags=bilinear,format=gbrp[{tag}2];"
            f"[{tag}0][{tag}2]blend=all_mode=screen:all_opacity={c['halo']},"
            f"curves=all='0/0 0.25/{0.25 - sc:.3f} 0.75/{0.75 + sc:.3f} 1/1',"
            f"colorbalance=rs={-sp:.3f}:bs={sp:.3f}:rh={sp * 0.8:.3f}:bh={-sp * 0.8:.3f},"
            f"rgbashift=rh=-1:bh=1")


def for_theme(keyword: str | None) -> dict:
    """Direction d'un thème (themes.yaml `direction:`), « documentaire » par défaut."""
    t = THEMES.get((keyword or "").upper(), {})
    name = t.get("direction") or "documentaire"
    d = dict(D.get(name, D["documentaire"]))
    d["nom"] = name
    return d


def writing_guide(keyword: str | None) -> str:
    d = for_theme(keyword)
    return "\n".join(x for x in (TON, d.get("ecriture", "")) if x)
