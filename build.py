#!/usr/bin/env python3
"""Build ronyefrat.work into static HTML for GitHub Pages.

    python3 build.py

Content lives in content/posts.json and content/pages.json; everything the
browser needs ends up in the repo root and assets/. There is no other
toolchain — the output is plain HTML you can also edit by hand.
"""

import hashlib
import html as htmllib
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://www.ronyefrat.work"
TITLE = "Rony Efrat"
TAGLINE = "technology is the campfire around which we tell our stories."
QUOTE_BY = "Laurie Anderson"

# The line has always been Laurie Anderson's; the sidebar now says so. No
# quotation marks, no dash — the attribution is set apart by weight and space.
def quote(lang="en"):
    return ('<figure class="header-description">'
            '<blockquote><p>%s</p></blockquote>'
            '<figcaption>%s</figcaption>'
            '</figure>' % (UI[lang]["tagline"], QUOTE_BY))

# Every text page, in the order they were written.
PAGES = [
    ("/upcoming/", "upcoming"),
    ("/about/", "about"),
    ("/filmography/", "filmography"),
    ("/academia/", "academia"),
    ("/ai/", "ai"),
    ("/press/", "press"),
]

# The menu is those pages minus upcoming: the front page already opens on what
# is coming and carries "more upcoming" through to the rest, so a second way in
# from the sidebar only says the same thing twice. The page stays where it is,
# in the sitemap and in the feed.
NAV = [(h, l) for h, l in PAGES if h != "/upcoming/"]

# What a shared link opens with. (path, width, height) — the dimensions let a
# platform lay the card out before the image arrives.
#
# Tra il dire e il fare stands for the work, so it carries every page but one.
SOCIAL_IMAGE = ("/assets/img/traildire-960.jpg", 960, 956)
# The front page is the site rather than any one piece, so it carries the mark
# instead: the same stone as the tab icon, on the accent.
HOME_SOCIAL_IMAGE = ("/assets/img/mark-card.png", 1200, 630)

ROLE = "french filmmaker and artist"

# The site in two languages. English sits at the root, French under /fr/, page
# for page; a switch beside the name moves between them, and a first visit
# lands in the reader's own language (see LANG_JS).
LANGS = ("en", "fr")


def lp(lang, path):
    """A root-absolute path in the given language."""
    return path if lang == "en" else "/fr" + path


UI = {
    "en": {
        "nav": {"/about/": "about", "/filmography/": "filmography",
                "/academia/": "academia", "/ai/": "ai", "/press/": "press"},
        "upcoming": "upcoming",
        "more_upcoming": "past events",
        "all": "all",
        "filters": {"film": "film", "exhibition": "immersive", "talk": "educational",
                    "site-specific": "site-specific", "performance": "performative",
                    "music": "musical"},
        "words": "words",
        "filter_aria": "filter the work",
        "play": "Play",
        "home": "home",
        "menu": "Menu",
        "main": "Main",
        "elsewhere": "Elsewhere",
        "language": "Language",
        "tagline": TAGLINE,
        "og_locale": "en_GB",
        "role": "filmmaker and artist",
        "job": "Filmmaker, Artist, Researcher and Educator",
        "knows": ["Film", "Generative AI", "Language", "Multilingualism",
                  "Archives", "Systems theory", "Sociolinguistics", "Migration"],
        "home_alt": "The stone mark of Rony Efrat on green",
        "page_alt": "Tra il dire e il fare, a sound performance by Rony Efrat",
    },
    "fr": {
        "nav": {"/about/": "à propos", "/filmography/": "filmographie",
                "/academia/": "recherche", "/ai/": "ia", "/press/": "presse"},
        "upcoming": "à venir",
        "more_upcoming": "événements passés",
        "all": "tout",
        "filters": {"film": "film", "exhibition": "immersif", "talk": "éducatif",
                    "site-specific": "in-situ", "performance": "performatif",
                    "music": "musical"},
        "words": "mots",
        "filter_aria": "filtrer les projets",
        "play": "Lire",
        "home": "accueil",
        "menu": "Menu",
        "main": "Principal",
        "elsewhere": "Ailleurs",
        "language": "Langue",
        "tagline": "la technologie est le feu de camp autour duquel nous "
                   "racontons nos histoires.",
        "og_locale": "fr_FR",
        "role": "réalisatrice et artiste",
        "job": "Réalisatrice, artiste, chercheuse et enseignante",
        "knows": ["Cinéma", "IA générative", "Langage", "Multilinguisme",
                  "Archives", "Théorie des systèmes", "Sociolinguistique",
                  "Migration"],
        "home_alt": "La pierre de Rony Efrat sur fond vert",
        "page_alt": "Tra il dire e il fare, performance sonore de Rony Efrat",
    },
}

MONTHS_FR = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
             "août", "septembre", "octobre", "novembre", "décembre")

# Written by her, used as-is. Keyed by the page's path.
SEO = {
    "/": ("Rony Efrat is a French multimedia artist, researcher and educator, "
          "working across film, language, technology and systems."),
    "/about/": ("Rony Efrat is a French artist, writer, filmmaker and researcher whose "
                "practice moves between cinema, language, archives, technology and "
                "public systems. Her work has been presented by ARTE, France "
                "T\u00e9l\u00e9visions, Le Fresnoy, ADAGP and the Venice "
                "Architecture Biennale."),
    "/upcoming/": ("Upcoming screenings, talks, conferences, exhibitions and public "
                   "events with Rony Efrat. Current appearances include Sciences Po, "
                   "ADAGP, festivals and institutions in France and internationally."),
    "/filmography/": ("Films by filmmaker and writer-director Rony Efrat, including "
                      "Failing Forward, Une vie en France and Exceptional Talent. Her "
                      "filmography spans fiction, documentary, hybrid cinema, "
                      "interactive work and writing for ARTE, France "
                      "T\u00e9l\u00e9visions and independent productions."),
    "/academia/": ("Research and teaching by Rony Efrat across systems theory, "
                   "sociolinguistics, technology, migration and belonging. She "
                   "teaches at Sciences Po and has worked across academic research, "
                   "public policy and higher education in France and "
                   "internationally."),
    "/ai/": ("Rony Efrat\u2019s work with generative systems examines synthetic "
             "images and the ways technology reorganizes perception, representation "
             "and authority. She develops experimental production pipelines while "
             "using technical practice as a way to understand and critique the "
             "systems themselves."),
    "/press/": ("Interviews and critical writing on Rony Efrat\u2019s films, "
                "exhibitions, research and work with technology. Selected coverage "
                "includes Arte, Forbes, Esprit, Fisheye and Hyperallergic."),
}

# And hers for each project, keyed by slug. Every project has one; the
# assembled fallback below is only there so a new project is never left
# without a description.
WORK_SEO = {
    "une-vie-en-france":
        "A one-minute biographical series for France Télévisions about "
        "figures whose lives reshaped France through migration.",
    "failing-forward":
        "A short fiction film exploring the shifting border between "
        "language, family archives and artificial intelligence.",
    "exemplaires":
        "A short fiction film set in Paris in 2017, where three migrant "
        "women face the arbitrary cancellation of their residence permits.",
    "tech-care":
        "A talk on technology, memory and storytelling for researchers, "
        "policymakers, artists and communities.",
    "strike-against-the-archive":
        "A multi-screen installation on family memory, national narratives "
        "and technology, built from interviews with Rony Efrat’s parents.",
    "mesyeux":
        "A music video for Garden City Movement that brings ten years of "
        "medium-format portraits to life with early generative video.",
    "women-in-ai":
        "An AI musical made in 36 hours for a generative-video contest, and "
        "the starting point for a documentary on AI, representation and "
        "consent.",
    "from-accents-to-ai":
        "A talk at Concordia University on language standardization through "
        "technology.",
    "coupdecoeur":
        "A site-specific video tour for the Historical Library of Paris, "
        "created for the European Heritage Days.",
    "multilingual":
        "A workshop on creative translation in theatre and performance "
        "through multilingual, collaborative practice.",
    "escalesliees":
        "IGLOÙ’s 2018 edition brought together artists from different "
        "backgrounds between Venice Architecture Biennale and Parc de La "
        "Villette.",
    "toutdonnees":
        "IGLOÙ’s second annual event transformed DOC in Paris into a "
        "weekend of digital art and multisensory experiences.",
    "premiersejour":
        "The first edition of IGLOÙ gathered artists and writers for a "
        "site-specific festival of performance and installation.",
    "sonicmuseum":
        "A series of immersive audio guides for the Louvre Museum combining "
        "sound, experimental audio and localization.",
    "clefsdame":
        "An interactive Exquisite Corpse performance where personal "
        "memories are transformed through homophonic translation.",
    "coincidence":
        "A long-distance storytelling project by Ariel Abrahams and Rony "
        "Efrat, created before the collaborators met in person.",
    "falsefriends":
        "A bilingual performance about faux amis, words that sound alike "
        "across languages but carry different meanings.",
    "failure":
        "A performance and text on failure, desire and repetition told "
        "through fragmented language and the recurring figure of the wolf.",
    "traildire":
        "A trilingual performance, three attempts to reach a memory "
        "suspended between video, sound and water.",
    "homecheck":
        "An interactive performance using digital tools to stage a virtual "
        "home visit and explore distance, presence and mediation.",
    "mayer":
        "An interactive documentary built from 1980 audio recordings, in "
        "which visitors decide what to ask Mayer Relles about surviving the "
        "Second World War.",
}

# The same, in French.
SEO_FR = {
    "/": ("Rony Efrat est une artiste multimédia, chercheuse et enseignante "
          "française, qui travaille entre cinéma, langage, technologie et "
          "systèmes."),
    "/about/": ("Rony Efrat est une artiste, écrivaine, cinéaste et chercheuse française "
                "dont la pratique circule entre cinéma, langage, archives, technologie et "
                "systèmes publics. Son travail a été présenté par ARTE, France "
                "Télévisions, Le Fresnoy, l’ADAGP et la Biennale d’architecture "
                "de Venise."),
    "/upcoming/": ("Projections, conférences, rencontres, expositions et "
                   "événements publics à venir avec Rony Efrat, notamment à "
                   "Sciences Po, à l’ADAGP, dans des festivals et des "
                   "institutions en France et à l’international."),
    "/filmography/": ("Les films de l’autrice-réalisatrice Rony Efrat, dont "
                      "Failing Forward, Une vie en France et Exemplaires : "
                      "fiction, documentaire, cinéma hybride, œuvres "
                      "interactives et écriture pour ARTE, France Télévisions "
                      "et des productions indépendantes."),
    "/academia/": ("Recherche et enseignement de Rony Efrat entre théorie des "
                   "systèmes, sociolinguistique, technologie, migration et "
                   "appartenance. Elle enseigne à Sciences Po et a travaillé "
                   "dans la recherche, les politiques publiques et "
                   "l’enseignement supérieur en France et à l’international."),
    "/ai/": ("Le travail de Rony Efrat avec les systèmes génératifs interroge les "
             "images de synthèse et la façon dont la technologie réorganise la "
             "perception, la représentation et l’autorité. Elle développe des "
             "chaînes de production expérimentales pour comprendre et critiquer "
             "ces systèmes de l’intérieur."),
    "/press/": ("Entretiens et textes critiques sur les films, expositions, "
                "recherches et travaux technologiques de Rony Efrat, dans ARTE, "
                "Forbes, Esprit, Fisheye et Hyperallergic."),
}

WORK_SEO_FR = {
    "une-vie-en-france":
        "Une série biographique d’une minute pour France Télévisions sur des "
        "figures dont la vie a transformé la France par la migration.",
    "failing-forward":
        "Un court métrage de fiction sur la frontière mouvante entre langage, "
        "archives familiales et intelligence artificielle.",
    "exemplaires":
        "Un court métrage de fiction à Paris en 2017 : trois femmes immigrées "
        "face à l’annulation arbitraire de leur titre de séjour.",
    "tech-care":
        "Une conférence sur la technologie, la mémoire et le récit, pour "
        "chercheurs, décideurs, artistes et communautés.",
    "strike-against-the-archive":
        "Une installation multi-écrans sur la mémoire familiale, les récits "
        "nationaux et la technologie, à partir d’entretiens avec les parents "
        "de Rony Efrat.",
    "mesyeux":
        "Un clip pour Garden City Movement qui anime dix ans de portraits en "
        "moyen format grâce aux débuts de la vidéo générative.",
    "women-in-ai":
        "Une comédie musicale IA réalisée en 36 heures pour un concours de "
        "vidéo générative, point de départ d’un documentaire sur l’IA, la "
        "représentation et le consentement.",
    "from-accents-to-ai":
        "Une conférence à l’Université Concordia sur la standardisation de la "
        "langue par la technologie.",
    "coupdecoeur":
        "Une visite vidéo in-situ pour la Bibliothèque historique de la Ville "
        "de Paris, créée pour les Journées européennes du patrimoine.",
    "multilingual":
        "Un atelier de traduction créative pour le théâtre et la performance, "
        "par une pratique collaborative et multilingue.",
    "escalesliees":
        "L’édition 2018 d’IGLOÙ a réuni des artistes d’horizons différents "
        "entre la Biennale d’architecture de Venise et le Parc de la Villette.",
    "toutdonnees":
        "Le deuxième événement annuel d’IGLOÙ a transformé le DOC, à Paris, en "
        "un week-end d’art numérique et d’expériences multisensorielles.",
    "premiersejour":
        "La première édition d’IGLOÙ a réuni artistes et auteurs pour un "
        "festival in-situ de performances et d’installations.",
    "sonicmuseum":
        "Une série d’audioguides immersifs pour le musée du Louvre mêlant son, "
        "création sonore expérimentale et localisation.",
    "clefsdame":
        "Un cadavre exquis interactif où des souvenirs personnels se "
        "transforment par la traduction homophonique.",
    "coincidence":
        "Un projet de récit à distance d’Ariel Abrahams et Rony Efrat, créé "
        "avant que les deux artistes ne se rencontrent.",
    "falsefriends":
        "Une performance bilingue sur les faux amis, ces mots qui se "
        "ressemblent d’une langue à l’autre sans vouloir dire la même chose.",
    "failure":
        "Une performance et un texte sur l’échec, le désir et la répétition, "
        "en langage fragmenté et avec la figure récurrente du loup.",
    "traildire":
        "Une performance trilingue : trois tentatives d’atteindre un souvenir "
        "suspendu entre vidéo, son et eau.",
    "homecheck":
        "Une performance interactive qui met en scène une visite à domicile "
        "virtuelle pour explorer la distance, la présence et la médiation.",
    "mayer":
        "Un documentaire interactif né d’enregistrements de 1980 : le visiteur "
        "choisit ce qu’il demande à Mayer Relles sur sa survie pendant la "
        "Seconde Guerre mondiale.",
}

SOCIAL = [
    ("mailto:rony@karmalab.tech", "Email",
     'M2 4h20a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zm10 8.13L3.5 6.2V18h17V6.2L12 12.13zM12 10.1 20.3 5H3.7L12 10.1z'),
    ("https://www.behance.net/hereisrony", "Behance",
     'M7.44 4.9c.72 0 1.37.06 1.96.19.59.12 1.1.32 1.51.6.42.28.74.66.97 1.13.23.47.34 1.06.34 1.75 0 .75-.17 1.38-.51 1.88-.34.5-.85.91-1.52 1.23.92.26 1.6.72 2.06 1.38.45.66.68 1.45.68 2.38 0 .75-.15 1.4-.44 1.95-.29.55-.68 1-1.17 1.34-.49.35-1.06.6-1.7.77-.63.16-1.29.24-1.96.24H0V4.9h7.44zm-.44 5.63c.6 0 1.09-.14 1.47-.42.38-.28.57-.74.57-1.38 0-.35-.06-.64-.19-.87a1.35 1.35 0 0 0-.51-.53 2.2 2.2 0 0 0-.74-.26 4.9 4.9 0 0 0-.87-.07H3.3v3.53h3.7zm.2 5.92c.33 0 .65-.03.95-.1.3-.06.57-.17.8-.32.23-.15.41-.36.55-.62.13-.26.2-.6.2-1.01 0-.8-.22-1.37-.67-1.71-.45-.34-1.05-.51-1.79-.51H3.3v4.27h3.9zM17.5 16.9c.45.43 1.09.65 1.93.65.6 0 1.12-.15 1.55-.45.43-.3.7-.62.8-.95h2.42c-.39 1.2-.98 2.06-1.78 2.58-.8.51-1.77.77-2.9.77-.79 0-1.5-.13-2.13-.38a4.4 4.4 0 0 1-1.6-1.08 4.8 4.8 0 0 1-1.02-1.67 6.2 6.2 0 0 1-.36-2.15c0-.77.12-1.48.37-2.13a5 5 0 0 1 1.05-1.69 4.9 4.9 0 0 1 3.7-1.5c.83 0 1.56.16 2.18.48.62.32 1.13.75 1.53 1.29.4.54.69 1.16.86 1.85.17.7.23 1.42.18 2.18h-7.09c.04.96.28 1.66.73 2.09zm3.37-5.66c-.36-.39-.9-.59-1.63-.59-.48 0-.87.08-1.19.24-.31.16-.56.36-.75.6-.19.24-.32.49-.4.75-.07.27-.11.5-.13.71h4.4c-.13-.69-.35-1.21-.7-1.6zM15.6 5.9h5.5v1.34h-5.5V5.9z'),
]

PERSON_ID = SITE + "/#person"
WEBSITE_ID = SITE + "/#website"

JSONLD = {
    "@context": "https://schema.org",
    "@type": "Person",
    "@id": PERSON_ID,
    "name": "Rony Efrat",
    "url": SITE,
    "alternateName": ["Rony Férat", "Rony Ferat"],
    "jobTitle": "Filmmaker, Artist, Researcher and Educator",
    "nationality": {"@type": "Country", "name": "France"},
    "image": SITE + "/assets/img/rony-efrat-portrait.jpg",
    "homeLocation": {"@type": "Place", "name": "Paris, France"},
    "worksFor": [
        {"@type": "Organization", "name": "KarmaLab",
         "url": "https://www.karmalab.tech"},
        {"@type": "CollegeOrUniversity", "name": "Sciences Po"},
    ],
    "description": SEO["/"],
    "alumniOf": {
        "@type": "CollegeOrUniversity",
        "name": "Le Fresnoy – Studio national des arts contemporains",
    },
    "award": [
        "Digital Art Revelation Award 2024 – ADAGP",
        "Médaille de la Ville de Paris (2018)",
    ],
    "knowsLanguage": ["fr", "en", "it"],
    "sameAs": [
        "https://www.imdb.com/name/nm15203874/",
        "https://www.lefresnoy.net/en/ecole/etudiant/551/",
        "https://www.behance.net/hereisrony",
        "https://rony.blog",
        "https://www.wikidata.org/wiki/Q141803686",
        "https://vimeo.com/hereisrony",
    ],
}


# Said in the metadata only, never in the visible first-person bio.
ABOUT_PERSON_DESC = {
    "en": "Rony Efrat is a French artist, writer, filmmaker and researcher.",
    "fr": "Rony Efrat est une artiste, \u00e9crivaine, cin\u00e9aste et chercheuse "
          "fran\u00e7aise.",
}


def person_ld(lang, description=None):
    """Who she is, in the page's language."""
    return dict(JSONLD, jobTitle=UI[lang]["job"], knowsAbout=UI[lang]["knows"],
                description=description or (SEO_FR if lang == "fr" else SEO)["/"],
                url=SITE + lp(lang, "/"))


def website_ld(lang):
    return {"@context": "https://schema.org", "@type": "WebSite", "@id": WEBSITE_ID,
            "url": SITE + "/", "name": TITLE, "inLanguage": ["en", "fr"],
            "publisher": {"@id": PERSON_ID}, "author": {"@id": PERSON_ID}}


def crumbs_ld(lang, trail):
    """Rony Efrat › page: [(name, path)] after the home page."""
    items = [(TITLE, "/")] + trail
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i, "name": n,
                 "item": SITE + lp(lang, u)}
                for i, (n, u) in enumerate(items, 1)]}


# What kind of thing a project is, for search engines, read off its
# category and subtitle; everything else stays a CreativeWork.
def work_type(p):
    sub = p.get("subtitle", "").lower()
    if p.get("category") == "film":
        if "pilot" in sub:                 # pilot, pilote: one episode
            return "TVEpisode"
        return "TVSeries" if "series" in sub or "série" in sub else "Movie"
    if "music video" in sub or sub.startswith("clip"):
        return "MusicVideoObject"
    return "CreativeWork"


def work_year(p):
    m = re.search(r"(19|20)\d\d", p.get("subtitle", ""))
    return m.group(0) if m else None


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


SEP = "\u22ee"          # the separator she asked for, not a dash


def tab_title(name=None, lang="en"):
    """Lower case, no dash, and never the subtitle: "name \u22ee rony efrat".
    The front page says what she does: "rony efrat \u22ee filmmaker and artist"."""
    if not name:
        return "%s %s %s" % (TITLE.lower(), SEP, UI[lang]["role"])
    return "%s %s %s" % (name.split(" \u2014 ")[0].strip().lower(), SEP, TITLE.lower())


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


# A body usually opens with nothing but a link — "find it here." — which tells
# a search engine nothing, so descriptions skip it and start at the writing.
_OPENING_LINK = re.compile(
    r"^(?:\s|<p>|</p>|<br\s*/?>|<a\b[^>]*>.*?</a>|[.\u2026,;:]\s*)+", re.S)


def prose(s):
    """The running text of a body, as a reader would say it aloud."""
    text = strip_tags(_OPENING_LINK.sub("", s))
    # Bodies carry HTML entities (&oelig;, &Ugrave;); a description wants the
    # letters themselves, and esc() re-escapes what needs it on the way out.
    return re.sub(r"\s+", " ", htmllib.unescape(text)).strip()


def work_seo(p, lang="en"):
    """What a project says about itself to a search engine.

    Hers, where she wrote one — which is everywhere today. A project added
    later falls back to its own opening line, named and placed, so it is never
    left with nothing.
    """
    written = (WORK_SEO_FR if lang == "fr" else WORK_SEO).get(p["slug"])
    if written:
        return written
    return "%s by %s, %s. %s" % (
        p["title"].split(" \u2014 ")[0].strip().lower(),
        TITLE, ROLE, prose(p["body"])[:130])


def page_body(href, body, lang="en"):
    """A text page's body, ready to write."""
    html = tidy_headings(lazy_iframes(strip_inline_styles(body)))
    if href == "/upcoming/":
        html = one_list(html)
    return page_players(local_dates(mark_dates(html), lang), lang)


def local_dates(html, lang):
    """The dates are written 2026_September 11_ in both languages, which is
    what the parser reads; a French page shows them with French months."""
    if lang != "fr":
        return html

    def fr(m):
        k = next((i for i, n in enumerate(MONTH_NAMES)
                  if n.startswith(m.group(2).lower()[:3])), None)
        return m.group(0) if k is None else "%s_%s %s_" % (
            m.group(1), MONTHS_FR[k], m.group(3))
    return re.sub(r'(?<=<span class="ev-date">)' + EVENT_DATE.pattern, fr, html)


def page_players(html, lang="en"):
    """A player on a text page, from a marker <!--reel:slug|Name|link-->.

    The still is poster-<slug>-640/1280 in assets/img, the same as a
    project's; the link is what plays when it is clicked."""
    def swap(m):
        slug, name, link = m.group(1).split("|")
        src = embed_url(link)
        if not src:
            # a post that cannot be embedded: its still links out to it
            if LINK_OUT.match(link):
                return player_frame(None, {"slug": slug, "title": name,
                                           "video": link, "_lang": lang}, link)
            return ""
        return player_frame(src, {"slug": slug, "title": name, "video": link,
                                  "_lang": lang}, link)
    return re.sub(r"<!--reel:(.*?)-->", swap, html)


def tidy_headings(html):
    """Headings the old build left behind.

    One on the press page holds nothing but a non-breaking space inside a link
    to an emoji page — it rendered as air, and now that a heading carries a
    green band it renders as a green swatch. Another opens with a line break
    before its word, which puts an empty line inside the band. Neither is
    content, so both go.
    """
    def fix(m):
        inner = m.group(2)
        if not strip_tags(htmllib.unescape(inner)).strip():
            return ""                       # a heading with nothing in it
        inner = re.sub(r"^(?:\s|<br\s*/?>)+", "", inner)
        inner = re.sub(r"(?:\s|<br\s*/?>)+$", "", inner)
        return "<%s>%s</%s>" % (m.group(1), inner, m.group(1))

    return re.sub(r"<(h[1-6])(?:\s[^>]*)?>(.*?)</\1>", fix, html, flags=re.S)


def one_list(body):
    """The upcoming page as a single run of dates, newest first.

    It was written in two halves — what is coming, in the order it arrives,
    and then P A S T counting back. One list reads the same whether an event
    has happened or not, so the divider goes and everything sorts by date, the
    newest at the top. Each entry comes out in its own paragraph, which also
    tidies the line breaks the old build left between them.
    """
    hits = date_markers(body)
    if not hits:
        return body
    divider = body.find("P A S T")

    entries = []
    for i, mark in enumerate(hits):
        month = next((k for k, name in enumerate(MONTH_NAMES, 1)
                      if name.startswith(mark.group(2).lower()[:3])), 0)
        end = hits[i + 1].start() if i + 1 < len(hits) else len(body)
        if mark.end() < divider < end:
            end = divider              # the divider is not part of the entry
        entries.append(((int(mark.group(1)), month, int(mark.group(3))),
                        mark.group(0), tidy_entry(body[mark.end():end])))

    entries.sort(key=lambda e: e[0], reverse=True)
    return "".join("<p>%s%s</p>" % (marker, text)
                   for _, marker, text in entries if text)


def tidy_entry(html):
    """One entry with the paragraph scaffolding taken off.

    Entries were separated by line breaks, sometimes inside the anchor that
    ended them, and Tumblr left empty tags behind. None of that survives being
    put in a paragraph of its own.
    """
    html = re.sub(r"</?p>", " ", html)
    for _ in range(4):                 # each pass can uncover the next
        html = re.sub(r"(?:\s|&nbsp;|<br\s*/?>)+$", "", html.strip())
        html = re.sub(r"(?:\s|&nbsp;|<br\s*/?>)+(?=(?:</[a-z]+>)+$)", "", html)
        html = re.sub(r"<a\b[^>]*>\s*</a>$", "", html)
        html = re.sub(r"<(strong|i|em|b)>\s*</\1>$", "", html)
        # an opening tag with nothing after it — the last entry before the old
        # divider ended on the <strong> that used to open it
        html = re.sub(r"<(?:a|strong|em|i|b|span|u|small)\b[^>]*>\s*$", "", html)
    return re.sub(r"\s+", " ", html).strip()


def lazy_iframes(html):
    """Defer third-party embeds until they are scrolled to."""
    return re.sub(r"<iframe(?![^>]*loading=)", '<iframe loading="lazy"', html)


# Each player is asked for as little chrome as the host allows: no title, no
# byline, no avatar, no related videos.
VIDEO_HOSTS = (
    (re.compile(r"^https?://(?:www\.)?vimeo\.com/(\d+)(?:/([0-9a-f]+))?"),
     "https://player.vimeo.com/video/%s"
     "?title=0&byline=0&portrait=0&dnt=1&autoplay=1"),
    (re.compile(r"^https?://(?:www\.)?youtube\.com/watch\?v=([\w-]+)"),
     "https://www.youtube-nocookie.com/embed/%s"
     "?autoplay=1&modestbranding=1&rel=0&playsinline=1"),
    (re.compile(r"^https?://youtu\.be/([\w-]+)"),
     "https://www.youtube-nocookie.com/embed/%s"
     "?autoplay=1&modestbranding=1&rel=0&playsinline=1"),
    (re.compile(r"^https?://(?:www\.)?arte\.tv/(\w\w)/videos/([\w-]+)/"),
     "https://www.arte.tv/embeds/%s/%s?autoplay=1"),
    (re.compile(r"^https?://(?:www\.)?instagram\.com/(?:reels?|p)/([\w-]+)"),
     "https://www.instagram.com/reel/%s/embed/"),
)

# Sites that will not be shown inside another page (they send
# X-Frame-Options), so the still is a link out to them instead of a player.
LINK_OUT = re.compile(r"^https?://(?:(?:www\.)?(?:fawesome\.tv|france\.tv)/|lnkd\.in/)")

PLAY_ICON = ('<svg viewBox="0 0 80 80" aria-hidden="true" focusable="false">'
             '<circle cx="40" cy="40" r="40"/>'
             '<path d="M32 24 L58 40 L32 56 Z" class="play-tri"/></svg>')


def player_frame(src, post=None, watch=None):
    """A still with a play button. The host's player, with all of its lettering,
    only arrives once someone asks for it — and nothing is requested from a
    third party until then."""
    if post is None:
        return ('<div class="embed"><iframe src="%s" title="Video" loading="lazy" '
                'allow="autoplay; fullscreen; picture-in-picture" '
                'allowfullscreen></iframe></div>' % esc(src))
    slug = post["slug"]
    # an Instagram player is not 16:9: it grows tall once it replaces the still
    if src is None:                      # a link out: nothing to load in place
        cls, data = "embed embed-link", ""
    else:
        cls = "embed embed-ig" if "instagram.com" in src else "embed"
        data = ' data-player="%s"' % esc(src)
    return ("""<div class="%(cls)s"%(data)s>
      <a class="embed-poster" href="%(watch)s" target="_blank" rel="noopener"
         aria-label="%(play)s %(name)s">
        <picture>
          <source type="image/webp" srcset="%(w640)s 640w, %(w1280)s 1280w"
                  sizes="(max-width: 740px) 100vw, 800px">
          <img src="%(jpg)s" alt="" width="1280" height="720" loading="lazy" decoding="async">
        </picture>
        <span class="embed-play">%(icon)s</span>
      </a>
    </div>""" % {
        "watch": esc(watch or post.get("video", "")),
        "name": esc(post["title"].split(" \u2014 ")[0].lower()),
        "w640": asset("/assets/img/poster-%s-640.webp" % slug),
        "w1280": asset("/assets/img/poster-%s-1280.webp" % slug),
        "jpg": asset("/assets/img/poster-%s-1280.jpg" % slug),
        "icon": PLAY_ICON,
        "cls": cls,
        "data": data,
        "play": UI[post.get("_lang", "en")]["play"],
    })


def embed_url(href):
    """The player URL for a link to a video, or None if it is not one."""
    for pattern, template in VIDEO_HOSTS:
        m = pattern.match(href)
        if m:
            ids = [g for g in m.groups() if g]
            url = template % tuple(ids[:template.count("%s")])
            # an unlisted Vimeo link carries a privacy hash after its id
            if "player.vimeo.com" in url and len(ids) > 1:
                url += "&h=" + ids[1]
            return url
    return None


def _is_watch_link(para):
    """A paragraph that is only "find it here." and the like."""
    text = re.sub(r"<[^>]+>|[\s.,;:]", "", para).lower()
    return text in ("findithere", "watchithere", "watchither", "seeithere",
                    "àvoirici") or text.startswith((
                        "findithere", "watchithere", "watchither", "àvoirici"))


def _rest(para, href):
    """What follows the watch link inside its own paragraph.

    Some bodies run on in the same paragraph — "watch it here.<br><br>The
    text…" — and the link is all the player replaces: the writing after it
    stays, as a paragraph of its own."""
    after = para.split("</a>", 1)[1] if "</a>" in para else ""
    for a in re.finditer(r'<a href="([^"]+)"[^>]*>.*?</a>', para, re.S):
        if a.group(1) == href:
            after = para[a.end():]
            break
    after = re.sub(r"^(?:\s|&nbsp;|<br\s*/?>|[.\u2026,;:])+", "", after)
    # links alone are not writing: a stray one after "watch it here" stays dropped
    loose = re.sub(r"<a\b[^>]*>.*?</a>", "", after, flags=re.S)
    return "<p>%s</p>" % after if re.search(r"\w", strip_tags(loose)) else ""


def embed_videos(html, post=None):
    """Swap a project's opening 'find it here' link for the video itself.

    Only the first paragraph is considered, and only when it holds nothing but
    that link and its punctuation — which is the shape every one of these has.
    Links to pages that merely mention a film (france.tv, fawesome, a festival
    write-up) have no player to embed and are left alone.
    """
    m = re.match(r"\s*<p>(.*?)</p>", html, re.S)
    if not m:
        return html
    para = m.group(1)
    player = watch = None
    for href in re.findall(r'<a href="([^"]+)"', para):
        if not player:
            player, watch = embed_url(href), href
    if not player:
        # a site that cannot be embedded: its still links out, if it has one
        link = next((h for h in re.findall(r'<a href="([^"]+)"', para)
                     if LINK_OUT.match(h)), None)
        if (link and post and os.path.exists(os.path.join(
                ROOT, "assets/img/poster-%s-1280.jpg" % post["slug"]))
                and _is_watch_link(para)):
            return player_frame(None, post, link) + _rest(para, link) + html[m.end():]
        return html
    # an Instagram link only becomes a player where a still was made for it
    if post and "instagram.com" in player and not os.path.exists(os.path.join(
            ROOT, "assets/img/poster-%s-1280.jpg" % post["slug"])):
        return html
    # the paragraph must be just the link(s) and punctuation
    if not _is_watch_link(para):
        return html
    return player_frame(player, post, watch) + _rest(para, watch) + html[m.end():]


def project_body(post):
    """The body with its video in place: either the opening link turned into a
    player, or one named by a "video" key for a project whose text never
    linked to it."""
    html = embed_videos(post["body"], post)
    if 'class="embed' not in html and post.get("video"):
        src = embed_url(post["video"])
        if src:
            html = player_frame(src, post, post["video"]) + html
    return html


# --- what is coming, on the front page --------------------------------------
# A short list above the work, taken from the upcoming page so an event is
# written once. Only the two months below, and only what has not happened yet —
# the page's own P A S T divider says where that stops.
UPCOMING_FROM = (2026, 12)    # the first month shown
UPCOMING_MONTHS = 3           # december, then january and february

MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july",
               "august", "september", "october", "november", "december")

# 2026_September 11_ — the shape every entry on the upcoming page is written in.
EVENT_DATE = re.compile(r"(\d{4})_([A-Z][a-z]{2,8})\.?\s(\d{1,2})_")


def text_ranges(html):
    """Where the words are, so a pattern never matches inside a tag."""
    out, i = [], 0
    for m in re.finditer(r"<[^>]*>", html):
        if m.start() > i:
            out.append((i, m.start()))
        i = m.end()
    if i < len(html):
        out.append((i, len(html)))
    return out


def date_markers(html):
    """Every date on the upcoming page, in the order it is written."""
    spans = text_ranges(html)
    return [m for m in EVENT_DATE.finditer(html)
            if any(a <= m.start() < b for a, b in spans)]


def upcoming_months(body, home=None):
    """[(month, [(day, html)])] for the months the front page shows.

    home maps "YYYY-MM-DD" to wording written for the front page, used in
    place of the line the upcoming page carries for that day.
    """
    window, y, m = [], *UPCOMING_FROM
    for _ in range(UPCOMING_MONTHS):
        window.append((y, m))
        m = 1 if m == 12 else m + 1
        y = y + 1 if m == 1 else y

    # A line runs to the next date — except the last one before the page's own
    # divider, which would otherwise swallow it.
    divider = body.find("P A S T")
    found, hits = {}, date_markers(body)
    for i, mark in enumerate(hits):
        mo = next((k for k, name in enumerate(MONTH_NAMES, 1)
                   if name.startswith(mark.group(2).lower()[:3])), None)
        key = (int(mark.group(1)), mo)
        if mo is None or key not in window:
            continue
        d = int(mark.group(3))
        if (key, d) in found:         # the first line for a day wins
            continue
        end = hits[i + 1].start() if i + 1 < len(hits) else len(body)
        if mark.end() < divider < end:
            end = divider
        line = (home or {}).get("%04d-%02d-%02d" % (key[0], key[1], d)) \
            or tidy_entry(body[mark.end():end])
        if line:
            found[(key, d)] = line

    out = []
    for key in window:
        days = sorted(d for (k, d) in found if k == key)
        if days:
            out.append((key[1], [(d, found[(key, d)]) for d in days]))
    return out


def upcoming_block(pages, lang="en"):
    """The upcoming rubric that opens the front page.

    The listing she sent, at this site's scale and in its colours: the day in
    a block of accent and her own sentence beside it, links and all — the words
    that are clickable on the upcoming page are clickable here too. The row is
    not itself a link; it lights up as the cursor crosses it. The first month
    stands alone, the rest share the second column, with the way through to the
    page under the last of them.
    """
    months = upcoming_months(pages["upcoming"]["body"], pages["upcoming"].get("home"))
    if not months:
        return ""

    def month_html(month, rows):
        return ('        <h3 class="up-name">%s</h3>\n%s' % (
            (MONTHS_FR if lang == "fr" else MONTH_NAMES)[month - 1],
            "\n".join(
                '        <div class="up-row">'
                '<span class="up-num">%02d</span>'
                '<span class="up-text">%s</span></div>'
                % (d, line)
                for d, line in rows)))

    columns = [c for c in ([months[0]], months[1:]) if c]
    more = ('        <p class="up-more">'
            '<a href="%s">%s</a></p>' % (lp(lang, "/upcoming/"),
                                         esc(UI[lang]["more_upcoming"])))

    cols = []
    for i, col in enumerate(columns):
        parts = [month_html(mo, rows) for mo, rows in col]
        # the way through sits under the last month it lists, on the right
        if i == len(columns) - 1:
            parts.append(more)
        cols.append('      <div class="up-col">\n%s\n      </div>'
                    % "\n".join(parts))

    return ('  <section class="up" aria-labelledby="up-title">\n'
            '    <h2 class="sec-title" id="up-title">'
            '<span class="mark">%s</span></h2>\n'
            '    <div class="up-cols">\n%s\n    </div>\n'
            '  </section>' % (esc(UI[lang]["upcoming"]), "\n".join(cols)))


def mark_dates(html):
    """Set every date on the page in the accent, and leave the rest black."""
    spans = text_ranges(html)
    out, last = [], 0
    for m in EVENT_DATE.finditer(html):
        if not any(a <= m.start() < b for a, b in spans):
            continue
        out.append(html[last:m.start()])
        out.append('<span class="ev-date">%s</span>' % m.group(0))
        last = m.end()
    out.append(html[last:])
    return "".join(out)


def strip_inline_styles(html):
    """Tumblr left style attributes behind — one of them sets Helvetica on a
    heading, others set colours. They override the stylesheet, so they go."""
    return re.sub(r'\s*style="[^"]*"', "", html)


def blank_external(html):
    """Every link off the site opens in a new tab."""
    def fix(m):
        attrs = m.group(1)
        if "target=" not in attrs:
            attrs += ' target="_blank"'
        if "rel=" not in attrs:
            attrs += ' rel="noopener"'
        return "<a %s>" % attrs.strip()
    return re.sub(r'<a ([^>]*href="https?://[^"]*"[^>]*)>', fix, html)


def icons(extra_class="", lang="en"):
    lis = []
    for href, label, path in SOCIAL:
        rel = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
        lis.append(
            '<li><a href="%s"%s aria-label="%s">'
            '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
            '<path d="%s"/></svg></a></li>' % (href, rel, label, path)
        )
    return ('<nav class="social%s" aria-label="%s"><ul>%s</ul></nav>'
            % (extra_class, UI[lang]["elsewhere"], "".join(lis)))


# The blog lives on its own domain, so it opens in a new tab and sits apart:
# white on a black band, at the end of the filters on the front page.
BLOG = "https://rony.blog"


def nav_list(active, lang="en"):
    lis = []
    for href, _ in NAV:
        cur = ' aria-current="page"' if href == active else ""
        lis.append('<li><a class="nav-link" href="%s"%s>%s</a></li>'
                   % (lp(lang, href), cur, esc(UI[lang]["nav"][href])))
    return ('<nav class="navigation" aria-label="%s"><ul>%s</ul></nav>'
            % (UI[lang]["main"], "".join(lis)))


def lang_switch(path, lang):
    """en / fr beside the name: the same page in the other language."""
    def one(l):
        cur = ' aria-current="true"' if l == lang else ""
        return ('<a class="lang-link" href="%s" hreflang="%s" lang="%s"%s>%s</a>'
                % (lp(l, path), l, l, cur, l))
    return ('<nav class="lang" aria-label="%s">%s<span class="lang-sep">/</span>%s</nav>'
            % (UI[lang]["language"], one("en"), one("fr")))


def header(active, lang="en", path="/"):
    return """<header id="header">
  <div class="wrap">
    <div class="brand">
      <div class="logo"><a href="%(home)s" aria-label="%(title)s &mdash; %(home_word)s"><span class="logo-text">%(title)s</span></a></div>
      %(switch)s
    </div>
    <script src="%(name_js)s"></script>
    %(nav)s
    %(social)s
    %(quote)s
    <button class="nav-toggle" type="button" aria-label="%(menu)s" aria-expanded="false" aria-controls="drawer">
      <span></span><span></span><span></span>
    </button>
  </div>
</header>
<aside id="drawer" aria-hidden="true">
  %(nav)s
  %(social)s
  %(quote)s
</aside>""" % {
        "title": TITLE,
        "quote": quote(lang),
        "nav": nav_list(active, lang), "social": icons(lang=lang),
        "home": lp(lang, "/"), "home_word": UI[lang]["home"],
        "menu": UI[lang]["menu"],
        "switch": lang_switch(path, lang),
        "name_js": asset("/assets/js/name.js"),
    }


# A first visit lands in the reader's language: French for a browser that asks
# for French first, English otherwise. Choosing with the switch is remembered
# and wins from then on. Crawlers are left where they are, so each language is
# indexed at its own address.
LANG_JS = ("<script>(function(){var d=document.documentElement,a=d.getAttribute('data-alt'),s;"
           "if(!a||/bot|crawl|spider|slurp|preview|lighthouse/i.test(navigator.userAgent))return;"
           "try{s=localStorage.getItem('lang')}catch(e){}"
           "var n=((navigator.languages&&navigator.languages[0])||navigator.language||'').toLowerCase();"
           "var w=s==='fr'||s==='en'?s:(n.indexOf('fr')===0?'fr':'en');"
           "if(w!==d.lang)location.replace(a+location.hash)}())</script>")


def document(*, title, description, canonical, body, active, og_image=None,
             jsonld=False, body_class="", extra_ld=None, lang="en", og_alt=None,
             person_desc=None):
    """canonical is the page's path in English; the French one follows."""
    path, canonical = canonical, lp(lang, canonical)
    other = "fr" if lang == "en" else "en"
    head = [
        '<meta charset="utf-8">',
        LANG_JS,
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>%s</title>" % esc(title),
        '<meta name="author" content="%s">' % esc(TITLE),
        '<meta name="robots" content="index, follow, max-image-preview:large, '
        'max-snippet:-1">',
        '<meta property="og:locale" content="%s">' % UI[lang]["og_locale"],
        '<meta property="og:locale:alternate" content="%s">' % UI[other]["og_locale"],
        '<meta name="description" content="%s">' % esc(description),
        '<link rel="canonical" href="%s%s">' % (SITE, canonical),
        '<link rel="alternate" hreflang="en" href="%s%s">' % (SITE, path),
        '<link rel="alternate" hreflang="fr" href="%s%s">' % (SITE, lp("fr", path)),
        '<link rel="alternate" hreflang="x-default" href="%s%s">' % (SITE, path),
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="%s">' % esc(TITLE),
        '<meta property="og:title" content="%s">' % esc(title),
        '<meta property="og:description" content="%s">' % esc(description),
        '<meta property="og:url" content="%s%s">' % (SITE, canonical),
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % esc(title),
        '<meta name="twitter:description" content="%s">' % esc(description),
        '<link rel="icon" href="%s" type="image/png" sizes="192x192">' % asset("/assets/favicon.png"),
        '<link rel="icon" href="/favicon.ico" sizes="48x48 96x96">',
        '<link rel="apple-touch-icon" href="%s">' % asset("/assets/apple-touch-icon.png"),
        '<link rel="alternate" type="application/rss+xml" title="%s" href="%s">'
        % (esc(TITLE), "/feed-fr.xml" if lang == "fr" else "/feed.xml"),
        '<link rel="stylesheet" href="%s">' % asset("/assets/css/site.css"),
    ]
    # A text page shares the one photograph, the front page the mark, and a
    # project its own still — the picture that stands for it on the grid.
    img, w, h = og_image or SOCIAL_IMAGE
    head.append('<meta property="og:image" content="%s%s">' % (SITE, img))
    if w and h:
        head.append('<meta property="og:image:width" content="%d">' % w)
        head.append('<meta property="og:image:height" content="%d">' % h)
    alt = og_alt or UI[lang]["page_alt"]
    head.append('<meta property="og:image:alt" content="%s">' % esc(alt))
    head.append('<meta name="twitter:image" content="%s%s">' % (SITE, img))
    head.append('<meta name="twitter:image:alt" content="%s">' % esc(alt))
    lds = ([person_ld(lang, person_desc)] if jsonld else []) + (
        extra_ld if isinstance(extra_ld, list) else [extra_ld] if extra_ld else [])
    for ld in lds:
        head.append('<script type="application/ld+json">%s</script>'
                    % json.dumps(ld, ensure_ascii=False))

    return """<!DOCTYPE html>
<html lang="%(lang)s" data-alt="%(alt)s">
<head>
%(head)s
</head>
<body%(cls)s>
<div class="loadbar" aria-hidden="true"></div>
%(header)s
<main id="main">
  <div class="wrap">
%(body)s
  </div>
</main>
<script src="%(site_js)s" defer></script>
</body>
</html>
""" % {
        "head": "\n".join("  " + h for h in head),
        "cls": (' class="%s"' % body_class) if body_class else "",
        "header": header(active, lang, path),
        "lang": lang,
        "alt": lp(other, path),
        "body": body,
        "site_js": asset("/assets/js/site.js"),
    }


_ASSET_HASH = {}


def asset(path):
    """A URL that changes whenever the file behind it does.

    GitHub Pages serves everything with Cache-Control: max-age=600 and gives no
    way to change that, so a browser can hold a stylesheet for ten minutes after
    a deploy. Stamping the file's own content hash into the URL means new HTML
    can never ask for an old stylesheet: the moment the file changes, so does
    the address, and the browser has to fetch it.
    """
    if path not in _ASSET_HASH:
        with open(os.path.join(ROOT, path.lstrip("/")), "rb") as fh:
            _ASSET_HASH[path] = hashlib.sha256(fh.read()).hexdigest()[:10]
    return "%s?v=%s" % (path, _ASSET_HASH[path])


def srcset(post, ext):
    return ", ".join("%s %dw" % (asset("/assets/img/%s-%d.%s" % (post["slug"], w, ext)), w)
                     for w in post["sizes"])


FILTER_ORDER = ("film", "exhibition", "talk", "site-specific", "performance", "music")

# Every tile is cut into a pentagon of its own, drawn around what its picture
# says — the lettering on a poster, a face — so nothing that matters falls in
# the corners it loses. "x y, x y, ..." in percent of the square; a project
# without one gets a regular pentagon.
REGULAR_PENTAGON = "50 0, 100 38, 81 100, 19 100, 0 38"


def clip(post):
    pts = (post.get("pentagon") or REGULAR_PENTAGON).split(",")
    return "polygon(%s)" % ", ".join(
        "%s%% %s%%" % tuple(pt.split()) for pt in pts)


def tile(post, lang="en", eager=False):
    """A grid tile. A plain link — project pages open like any other page."""
    alt = "%s — %s" % (post["title"], post["subtitle"]) if post["subtitle"] else post["title"]
    return """    <a class="tile" href="%(href)s" data-category="%(category)s" style="--shape: %(shape)s" aria-label="%(aria)s">
      <picture>
        <source type="image/webp" srcset="%(webp)s" sizes="(max-width: 740px) 31vw, 26vw">
        <img src="%(jpg)s" alt="%(alt)s" width="%(w)d" height="%(h)d" %(load)s decoding="async">
      </picture>
    </a>""" % {
        # the first row is what a visitor sees first: fetched at once
        "load": 'fetchpriority="high"' if eager else 'loading="lazy"',
        "href": lp(lang, "/work/%s/" % post["slug"]),
        "category": post.get("category", ""),
        "shape": clip(post),
        "webp": srcset(post, "webp"),
        "alt": esc(alt),
        "aria": esc("%s, %s" % (post["title"], post["subtitle"]) if post["subtitle"]
                    else post["title"]),
        "jpg": asset("/assets/img/%s-960.jpg" % post["slug"]),
        "w": post["w"], "h": post["h"],
    }


def grid_order(posts):
    """The grid's order: what is ongoing ("present") first, then the most
    recent project year. Ties keep the order of the content file."""
    def year(p):
        sub = p.get("subtitle", "")
        if "present" in sub:
            return 9999
        m = re.search(r"\d{4}", sub)
        return int(m.group()) if m else 0
    # a project marked "pin" leads the grid, whatever its year
    return sorted(posts, key=lambda p: (bool(p.get("pin")), year(p)), reverse=True)


def build_lang(lang, posts, pages):
    """The front page, the text pages and every project, in one language."""
    # --- index ---------------------------------------------------------------
    grid = ('  <div class="grid-wrap">\n    <div class="grid">\n%s\n    </div>\n  </div>'
            % "\n".join(tile(p, lang, eager=i < 3) for i, p in enumerate(grid_order(posts))))
    # The front page starts with everything; these narrow it. Without script
    # the buttons would do nothing, so they stay hidden until it runs.
    kinds = [k for k in FILTER_ORDER if any(p.get("category") == k for p in posts)]
    words = UI[lang]
    words_link = ('    <a class="filter" href="%s" target="_blank" rel="noopener">%s</a>'
                  % (BLOG, esc(words["words"])))
    items = []
    for k in ["all"] + kinds:
        items.append('    <button type="button" class="filter" data-filter="%s" '
                     'aria-pressed="false" hidden>%s</button>'
                     % (esc(k), esc(words["all"] if k == "all"
                                    else words["filters"][k])))
        if k == "film":
            items.append(words_link)
    projects = ('  <h2 class="sec-title filters" role="group" aria-label="%s">\n'
                % words["filter_aria"]
                + "\n".join(items)
                + '\n  </h2>')
    seo = SEO_FR if lang == "fr" else SEO
    root = "" if lang == "en" else "fr/"
    # The name is in the sidebar; the page itself needs its heading, read by
    # search engines and screen readers but not drawn.
    h1 = '  <h1 class="visually-hidden">%s, %s</h1>' % (TITLE, UI[lang]["role"])
    write(root + "index.html", document(
        title=tab_title(lang=lang),
        description=seo["/"],
        canonical="/",
        og_image=HOME_SOCIAL_IMAGE,
        og_alt=UI[lang]["home_alt"],
        body="\n".join([h1, upcoming_block(pages, lang), projects, grid]),
        active="/",
        jsonld=True,
        extra_ld=website_ld(lang),
        body_class="index-page",
        lang=lang,
    ))

    # --- text pages ----------------------------------------------------------
    for href, label in PAGES:
        key = href.strip("/")
        page = pages[key]
        write("%s%s/index.html" % (root, key), document(
            title=tab_title(page["title"]),
            description=seo[href],
            canonical=href,
            body='  <article class="page">\n    <h1>%s</h1>\n    <div class="page-body">%s</div>\n  </article>'
                 % (esc(page["title"]),
                    page_body(href, page["body"], lang)),
            active=href,
            body_class="text-page",
            jsonld=(href == "/about/"),
            person_desc=ABOUT_PERSON_DESC[lang] if href == "/about/" else None,
            extra_ld=crumbs_ld(lang, [(page["title"], href)]),
            lang=lang,
        ))

    # --- project permalinks --------------------------------------------------
    for p in posts:
        body = """  <article class="project">
    <div class="project-text">
      <h1>%(title)s</h1>
      %(subtitle)s
      %(body)s
    </div>
  </article>""" % {
            "title": esc(p["title"]),
            "subtitle": ('<p class="subtitle">%s</p>' % esc(p["subtitle"])) if p["subtitle"] else "",
            "body": strip_inline_styles(project_body(p)),
        }
        name = p.get("name") or p["title"]
        work_ld = {
            "@context": "https://schema.org",
            "@type": work_type(p),
            "name": name,
            "url": "%s%s" % (SITE, lp(lang, "/work/%s/" % p["slug"])),
            "image": "%s/assets/img/%s-960.jpg" % (SITE, p["slug"]),
            "creator": {"@type": "Person", "@id": PERSON_ID, "name": TITLE,
                        "url": SITE + lp(lang, "/")},
            "description": work_seo(p, lang),
            "inLanguage": lang,
            "isPartOf": {"@id": WEBSITE_ID},
        }
        if p["subtitle"]:
            work_ld["genre"] = p["subtitle"]
        if work_year(p):
            work_ld["dateCreated"] = work_year(p)
        write("%swork/%s/index.html" % (root, p["slug"]), document(
            title=tab_title(p["title"]),
            description=work_seo(p, lang),
            canonical="/work/%s/" % p["slug"],
            body=body,
            active="/",
            og_image=("/assets/img/%s-960.jpg" % p["slug"], 960,
                      round(960 * p["h"] / p["w"])),
            og_alt="%s — %s" % (name, p["subtitle"]) if p["subtitle"] else name,
            body_class="text-page",
            extra_ld=[work_ld, crumbs_ld(lang, [(name, "/work/%s/" % p["slug"])])],
            lang=lang,
        ))



def build():
    posts = json.load(open(os.path.join(ROOT, "content/posts.json"), encoding="utf-8"))
    pages = json.load(open(os.path.join(ROOT, "content/pages.json"), encoding="utf-8"))

    # The French text, keyed by slug and by page, laid over the English. A
    # project or page not yet translated keeps its English words.
    def load(path):
        full = os.path.join(ROOT, path)
        return json.load(open(full, encoding="utf-8")) if os.path.exists(full) else {}
    posts_fr, pages_fr = load("content/fr/posts.json"), load("content/fr/pages.json")
    in_lang = {
        "en": (posts, pages),
        "fr": ([dict(p, **posts_fr.get(p["slug"], {}), _lang="fr") for p in posts],
               {k: dict(v, **pages_fr.get(k, {})) for k, v in pages.items()}),
    }

    # --- the name question ---------------------------------------------------
    # The header carries her name on the home page. Open anything else and it
    # slips into one of the questions people actually ask about that name; the
    # link still goes home, where the name is itself again.
    questions = {"en": json.load(open(os.path.join(ROOT, "content/questions.json"),
                                      encoding="utf-8"))}
    questions["fr"] = load("content/fr/questions.json") or questions["en"]
    write("assets/js/name.js", """/* Generated by build.py from content/questions.json and
   content/fr/questions.json — do not edit. */
(function () {
    'use strict';
    var ALL = %(questions)s;
    var QUESTIONS = ALL[document.documentElement.lang] || ALL.en;

    var el = document.querySelector('.logo-text');
    if (!el) return;

    // The home page is where the name stays put.
    if (document.body && document.body.classList.contains('index-page')) return;

    var q = QUESTIONS[Math.floor(Math.random() * QUESTIONS.length)];
    el.textContent = q;
    el.parentNode.parentNode.classList.add('is-question');
    // a question is too wide to share a line with the language switch
    var brand = el.closest('.brand');
    if (brand) brand.classList.add('has-question');
}());
""" % {"questions": json.dumps(questions, ensure_ascii=False, indent=8)})

    for lang in LANGS:
        build_lang(lang, *in_lang[lang])

    # --- legacy Tumblr permalinks -------------------------------------------
    # /post/<id>/<slug> was the shape of every old link; keep them alive.
    # The meta-refresh and the script target are not plain link attributes, so
    # they are written relative here rather than by the rewriter.
    def stub(post, depth):
        rel = "../" * depth + "work/%s/" % post["slug"]
        return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="0; url=%(rel)s">
  <link rel="canonical" href="%(site)s/work/%(slug)s/">
  <title>%(title)s</title>
  <meta name="robots" content="noindex">
</head>
<body><p>Moved to <a href="%(rel)s">%(title)s</a>.</p>
<script>location.replace("%(rel)s");</script>
</body>
</html>
""" % {"rel": rel, "site": SITE, "slug": post["slug"], "title": esc(post["title"])}

    for p in posts:
        if "id" not in p:              # added after the move: no old link
            continue
        write("post/%s/%s/index.html" % (p["id"], p["slug"]), stub(p, 3))
        write("post/%s/index.html" % p["id"], stub(p, 2))

    # --- 404 -----------------------------------------------------------------
    # GitHub Pages serves this for any unknown path while the address bar keeps
    # the path that was asked for, so relative URLs would resolve from the wrong
    # place. It is therefore standalone: styles inline, home link worked out at
    # runtime so it is right on the domain root and on a project subpath alike.
    write("404.html", r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>not found %(sep)s %(title)s</title>
  <meta name="robots" content="noindex">
  <style>
    body { margin: 0; font: 400 13px/1.4 "Helvetica Neue", Helvetica, Arial, sans-serif;
           color: #000; background: #fff; }
    main { padding: 70px 25px 70px 50px; max-width: 800px; }
    h1 { font-size: 30px; font-weight: 700; line-height: 1; margin: 0 0 20px;
         text-transform: lowercase; }
    a { color: #000; font-weight: 700; text-decoration: none;
        transition: color .25s linear; }
    a:hover { color: #ff6f26; }
  </style>
</head>
<body>
  <main>
    <h1>not found</h1>
    <p>That page has moved or never existed.
       <a id="home" href="/">Back to the work</a>.</p>
    <p lang="fr">Cette page a déménagé, ou n’a jamais existé.
       <a id="home-fr" href="/fr/">Retour aux projets</a>.</p>
  </main>
  <script>
    // On user.github.io/repo/ the site root is the first path segment.
    var seg = location.pathname.split("/")[1];
    var base = /\.github\.io$/.test(location.hostname) && seg ? "/" + seg + "/" : "/";
    document.getElementById("home").href = base;
    document.getElementById("home-fr").href = base + "fr/";
  </script>
</body>
</html>
""" % {"title": esc(TITLE.lower()), "sep": SEP})

    # --- sitemap & feed ------------------------------------------------------
    # Every page with its twin in the other language, and each project with
    # its picture, the way search engines want a bilingual site described.
    pics = {"/work/%s/" % p["slug"]: "%s/assets/img/%s-960.jpg" % (SITE, p["slug"])
            for p in posts}
    paths = ["/"] + [h for h, _ in PAGES] + list(pics)

    def entry(lang, u):
        twins = "".join(
            '    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>\n'
            % (h, SITE, lp(l, u))
            for h, l in (("en", "en"), ("fr", "fr"), ("x-default", "en")))
        pic = ("    <image:image><image:loc>%s</image:loc></image:image>\n" % pics[u]
               if u in pics else "")
        return "  <url>\n    <loc>%s%s</loc>\n%s%s  </url>\n" % (SITE, lp(lang, u), twins, pic)

    write("sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
          '        xmlns:xhtml="http://www.w3.org/1999/xhtml"\n'
          '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
          + "".join(entry(l, u) for l in LANGS for u in paths)
          + "</urlset>\n")

    for lang, name in (("en", "feed.xml"), ("fr", "feed-fr.xml")):
        items = "".join(
            "    <item>\n"
            "      <title>%s</title>\n"
            "      <link>%s%s</link>\n"
            "      <guid>%s%s</guid>\n"
            "      <description>%s</description>\n"
            "    </item>\n" % (
                esc(p["title"]), SITE, lp(lang, "/work/%s/" % p["slug"]),
                SITE, lp(lang, "/work/%s/" % p["slug"]), esc(work_seo(p, lang)))
            for p in posts)
        write(name,
              '<?xml version="1.0" encoding="UTF-8"?>\n'
              '<rss version="2.0"><channel>\n'
              "    <title>%s</title>\n    <link>%s%s</link>\n"
              "    <description>%s</description>\n    <language>%s</language>\n%s"
              "</channel></rss>\n" % (esc(TITLE), SITE, lp(lang, "/"),
                                      esc(UI[lang]["tagline"]), lang, items))

    write("robots.txt", "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % SITE)
    open(os.path.join(ROOT, ".nojekyll"), "w").close()

    print("built %d projects, %d pages" % (len(posts), len(PAGES)))


# Every internal path is authored root-absolute, then rewritten relative to the
# page that carries it. That way one build serves correctly from the domain root
# (www.ronyefrat.work) and from a GitHub Pages project subpath
# (user.github.io/repo/) without rebuilding.

_ATTR = re.compile(r'\b(href|src|data-full|data-alt|action)="/(?!/)([^"]*)"')
_SET = re.compile(r'\b(srcset|data-fullset)="([^"]*)"')


def relativize(html, depth):
    prefix = "../" * depth if depth else "./"

    def attr(m):
        return '%s="%s%s"' % (m.group(1), prefix, m.group(2))

    def srcset(m):
        parts = []
        for entry in m.group(2).split(","):
            entry = entry.strip()
            if entry.startswith("/") and not entry.startswith("//"):
                entry = prefix + entry[1:]
            parts.append(entry)
        return '%s="%s"' % (m.group(1), ", ".join(parts))

    return _SET.sub(srcset, _ATTR.sub(attr, html))


def write(path, content):
    if path.endswith(".html"):
        content = blank_external(content)
        content = relativize(content, path.count("/"))
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)


if __name__ == "__main__":
    build()
