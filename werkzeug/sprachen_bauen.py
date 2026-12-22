#!/usr/bin/env python3
"""Baut /en /pl /ro /tr aus index.html und werkzeug/sprachen.json.

Aufruf im Projektordner: python3 werkzeug/sprachen_bauen.py
Bricht ab, wenn ein deutscher Text auf der Seite nicht mehr gefunden wird.
"""
import hashlib
import html
import json
import re
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
BASIS = "https://www.hms-hartmann.de/"
NAMEN = {"de": "Deutsch", "en": "English", "pl": "Polski", "ro": "Română", "tr": "Türkçe"}


def umschalter(aktiv):
    prefix = "./" if aktiv == "de" else "../"
    links = []
    for kuerzel, name in NAMEN.items():
        ziel = prefix if kuerzel == "de" else f"{prefix}{kuerzel}/"
        markierung = ' aria-current="true"' if kuerzel == aktiv else ""
        links.append(f'<a href="{ziel}" lang="{kuerzel}" hreflang="{kuerzel}" title="{name}" aria-label="{name}"{markierung}>{kuerzel.upper()}</a>')
    return '<div class="lang-switch" role="group" aria-label="Sprache / Language">' + "".join(links) + "</div>"


def hreflang(aktiv):
    adresse = lambda k: BASIS if k == "de" else f"{BASIS}{k}/"
    zeilen = [f'<link rel="canonical" href="{adresse(aktiv)}">']
    zeilen += [f'<link rel="alternate" hreflang="{k}" href="{adresse(k)}">' for k in NAMEN]
    zeilen.append(f'<link rel="alternate" hreflang="x-default" href="{BASIS}">')
    return "\n  ".join(zeilen)


def einbauen(seite, aktiv):
    seite = re.sub(r"<!--SPRACHEN-->.*", lambda _: "<!--SPRACHEN-->" + umschalter(aktiv), seite)
    return re.sub(r"<!--HREFLANG-->.*?(?=\n  <link rel=\"stylesheet\")", lambda _: "<!--HREFLANG-->" + hreflang(aktiv), seite, flags=re.S)


def ersetze(text, alt, neu):
    if alt not in text:
        raise SystemExit(f"Deutscher Text nicht gefunden: {alt!r}")
    return text.replace(alt, neu)


def uebersetze(seite, kuerzel, texte, deutsch):
    t = {k: html.escape(v, quote=False) for k, v in texte.items()}
    d = {k: html.escape(v, quote=False) for k, v in deutsch.items()}
    seite = ersetze(seite, '<html lang="de">', f'<html lang="{kuerzel}">')
    seite = re.sub(r"<title>.*?</title>", lambda _: f"<title>{t['title']} | HMS Hartmann</title>", seite)
    seite = re.sub(r'(<meta name="description" content=").*?(">)', lambda m: m[1] + html.escape(f"{texte['title']}. {texte['claim_b']} {texte['claim']}") + m[2], seite)
    beschreibung = html.escape(f"{texte['title']}. {texte['claim_b']} {texte['claim']}")
    seite = re.sub(r'(<meta property="og:title" content=").*?(">)', lambda m: m[1] + html.escape(f"{texte['title']} | HMS Hartmann") + m[2], seite)
    seite = re.sub(r'(<meta property="og:description" content=").*?(">)', lambda m: m[1] + beschreibung + m[2], seite)
    # Lange Texte zuerst, jeweils nur als vollständiger Textknoten.
    for k in sorted((k for k in d if k not in ("title", "legal_de")), key=lambda k: -len(d[k])):
        muster = re.compile(r"(>\s*)" + re.escape(d[k]) + r"(\s*<|:\s*<)")
        seite, anzahl = muster.subn(lambda m: m[1] + t[k] + m[2], seite)
        if not anzahl:
            raise SystemExit(f"Deutscher Text nicht gefunden ({k}): {d[k]!r}")
    for k in ("imprint", "privacy"):
        seite = ersetze(seite, f">{t[k]}</a>", f">{t[k]} ({t['legal_de']})</a>")
    seite = ersetze(seite, 'aria-label="Hauptnavigation"', 'aria-label="Menu"')
    for datei in ("style.css", "zaehler.js", "impressum.html", "datenschutz.html", "favicon.svg", "video/hms-film-v2.mp4", "video/hms-film-v2.jpg", "video/hms-truck-film.mp4", "video/hms-truck-film.jpg",
                  *(f"bilder/{n}.webp" for n in ("abschlepp-auftrag", "fahrer-app", "abschlepp-verwahrung", "truck-disposition", "truck-werkstatt",
                                              "truck-rahmenauftraege", "truck-schuettgut", "truck-schwertransport", "truck-maengel", "truck-reifenhotel", "truck-kostenvoranschlag", "truck-offene-posten", "truck-dienstplan", "truck-fahrer-app"))):
        seite = ersetze(seite, f'="{datei}"', f'="../{datei}"')
    return einbauen(seite, kuerzel)


def versioniere(seite, version):
    """Haengt ?v=<Hash> an style.css, damit Browser nach Designaenderungen sofort neu laden."""
    return re.sub(r'(href="(?:\.\./)?style\.css)(?:\?v=[0-9a-f]+)?"', lambda m: f'{m[1]}?v={version}"', seite)


def main():
    texte = json.loads((WURZEL / "werkzeug" / "sprachen.json").read_text(encoding="utf-8"))
    deutsch = texte.pop("de")
    for kuerzel, eintraege in texte.items():
        if set(eintraege) != set(deutsch):
            raise SystemExit(f"{kuerzel}: Schlüssel weichen ab: {set(eintraege) ^ set(deutsch)}")
    start = WURZEL / "index.html"
    version = hashlib.sha256((WURZEL / "style.css").read_bytes()).hexdigest()[:8]
    seite = einbauen(start.read_text(encoding="utf-8"), "de")
    seite = re.sub(r"style\.css\?v=[0-9a-f]+", "style.css", seite)
    ergebnisse = {k: uebersetze(seite, k, e, deutsch) for k, e in texte.items()}
    start.write_text(versioniere(seite, version), encoding="utf-8")
    for kuerzel, inhalt in ergebnisse.items():
        ordner = WURZEL / kuerzel
        ordner.mkdir(exist_ok=True)
        (ordner / "index.html").write_text(versioniere(inhalt, version), encoding="utf-8")
    for name in ("impressum.html", "datenschutz.html"):
        datei = WURZEL / name
        datei.write_text(versioniere(datei.read_text(encoding="utf-8"), version), encoding="utf-8")
    print("Gebaut:", ", ".join(ergebnisse))


if __name__ == "__main__":
    main()
