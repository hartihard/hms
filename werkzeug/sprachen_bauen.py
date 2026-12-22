#!/usr/bin/env python3
"""Baut /en /pl /ro /tr (je Hauptseite, abschlepp/, truck/) und sitemap.xml aus den deutschen Seiten und werkzeug/sprachen.json.

Aufruf im Projektordner: python3 werkzeug/sprachen_bauen.py
Bricht ab, wenn ein deutscher Text auf keiner Seite mehr gefunden wird.
"""
import hashlib
import html
import json
import re
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
BASIS = "https://www.hms-hartmann.de/"
# Unterordner: (Schlüssel für den Titel, Schlüssel für die Beschreibung)
SEITEN = {"": ("title", ("claim_b", "claim")), "abschlepp/": ("a_title", ("a_p",)), "truck/": ("k_title", ("tk_p",)),
          "demo/": ("dm_title", ("d_p",))}
NUR_KOPF = ("title", "a_title", "k_title", "dm_title", "legal_de")
DATEIEN = ("style.css", "zaehler.js", "impressum.html", "datenschutz.html", "favicon.svg", "video/", "bilder/", "demo.js", "demo/daten/")
NAMEN = {"de": "Deutsch", "en": "English", "pl": "Polski", "ro": "Română", "tr": "Türkçe"}


def umschalter(aktiv, unter):
    hoch = "../" * (unter.count("/") + (aktiv != "de"))
    links = []
    for kuerzel, name in NAMEN.items():
        ziel = (hoch or "./") + ("" if kuerzel == "de" else f"{kuerzel}/") + unter
        markierung = ' aria-current="true"' if kuerzel == aktiv else ""
        links.append(f'<a href="{ziel}" lang="{kuerzel}" hreflang="{kuerzel}" title="{name}" aria-label="{name}"{markierung}>{kuerzel.upper()}</a>')
    return '<div class="lang-switch" role="group" aria-label="Sprache / Language">' + "".join(links) + "</div>"


def adresse(kuerzel, unter):
    return BASIS + ("" if kuerzel == "de" else f"{kuerzel}/") + unter


def hreflang(aktiv, unter):
    zeilen = [f'<link rel="canonical" href="{adresse(aktiv, unter)}">']
    zeilen += [f'<link rel="alternate" hreflang="{k}" href="{adresse(k, unter)}">' for k in NAMEN]
    zeilen.append(f'<link rel="alternate" hreflang="x-default" href="{adresse("de", unter)}">')
    return "\n  ".join(zeilen)


def sitemap():
    zeilen = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for unter in (u for u in SEITEN if u != "demo/"):   # Demo-Zugang nicht für Suchmaschinen
        for aktiv in NAMEN:
            zeilen += ["  <url>", f"    <loc>{adresse(aktiv, unter)}</loc>"]
            zeilen += [f'    <xhtml:link rel="alternate" hreflang="{k}" href="{adresse(k, unter)}"/>' for k in NAMEN]
            zeilen += [f'    <xhtml:link rel="alternate" hreflang="x-default" href="{adresse("de", unter)}"/>', "  </url>"]
    zeilen += [f"  <url><loc>{BASIS}{name}</loc></url>" for name in ("impressum.html", "datenschutz.html")]
    return "\n".join(zeilen + ["</urlset>"]) + "\n"


def einbauen(seite, aktiv, unter):
    seite = re.sub(r"<!--SPRACHEN-->.*", lambda _: "<!--SPRACHEN-->" + umschalter(aktiv, unter), seite)
    return re.sub(r"<!--HREFLANG-->.*?(?=\n  <link rel=\"stylesheet\")", lambda _: "<!--HREFLANG-->" + hreflang(aktiv, unter), seite, flags=re.S)


def ersetze(text, alt, neu):
    if alt not in text:
        raise SystemExit(f"Deutscher Text nicht gefunden: {alt!r}")
    return text.replace(alt, neu)


def uebersetze(seite, kuerzel, texte, deutsch, unter, gefunden):
    t = {k: html.escape(v, quote=False) for k, v in texte.items()}
    d = {k: html.escape(v, quote=False) for k, v in deutsch.items()}
    titel_schluessel, text_schluessel = SEITEN[unter]
    titel = texte[titel_schluessel] + (" | HMS Hartmann" if not unter else " | HMS")
    beschreibung = " ".join(texte[k] for k in text_schluessel)
    if not unter:
        beschreibung = f"{texte['title']}. {beschreibung}"
    seite = ersetze(seite, '<html lang="de">', f'<html lang="{kuerzel}">')
    seite = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(titel, quote=False)}</title>", seite)
    for feld, wert in (('name="description"', beschreibung), ('property="og:title"', titel), ('property="og:description"', beschreibung)):
        seite = re.sub(rf'(<meta {feld} content=").*?(">)', lambda m: m[1] + html.escape(wert) + m[2], seite)
    # Lange Texte zuerst, jeweils nur als vollständiger Textknoten.
    for k in sorted((k for k in d if k not in NUR_KOPF), key=lambda k: -len(d[k])):
        muster = re.compile(r"(>\s*)" + re.escape(d[k]) + r"(\s*<|:\s*<)")
        seite, anzahl = muster.subn(lambda m: m[1] + t[k] + m[2], seite)
        if anzahl:
            gefunden.add(k)
    for k in ("imprint", "privacy"):
        seite = ersetze(seite, f">{t[k]}</a>", f">{t[k]} ({t['legal_de']})</a>")
    seite = ersetze(seite, 'aria-label="Hauptnavigation"', 'aria-label="Menu"')
    # Gemeinsame Dateien liegen eine Ebene höher als bei der deutschen Seite.
    hoch = "../" * unter.count("/")
    for datei in DATEIEN:
        seite = ersetze(seite, f'="{hoch}{datei}', f'="../{hoch}{datei}') if f'="{hoch}{datei}' in seite else seite
    return einbauen(seite, kuerzel, unter)


def versioniere(seite, version):
    """Haengt ?v=<Hash> an style.css, damit Browser nach Designaenderungen sofort neu laden."""
    return re.sub(r'(href="(?:\.\./)*style\.css)(?:\?v=[0-9a-f]+)?"', lambda m: f'{m[1]}?v={version}"', seite)


def main():
    texte = json.loads((WURZEL / "werkzeug" / "sprachen.json").read_text(encoding="utf-8"))
    deutsch = texte.pop("de")
    for kuerzel, eintraege in texte.items():
        if set(eintraege) != set(deutsch):
            raise SystemExit(f"{kuerzel}: Schlüssel weichen ab: {set(eintraege) ^ set(deutsch)}")
    version = hashlib.sha256((WURZEL / "style.css").read_bytes()).hexdigest()[:8]
    gefunden, ausgaben = set(), {}
    for unter in SEITEN:
        start = WURZEL / unter / "index.html"
        seite = einbauen(start.read_text(encoding="utf-8"), "de", unter)
        seite = re.sub(r"style\.css\?v=[0-9a-f]+", "style.css", seite)
        ausgaben[start] = seite
        for kuerzel, eintraege in texte.items():
            ausgaben[WURZEL / kuerzel / unter / "index.html"] = uebersetze(seite, kuerzel, eintraege, deutsch, unter, gefunden)
    fehlend = set(deutsch) - set(NUR_KOPF) - gefunden
    if fehlend:
        raise SystemExit(f"Deutsche Texte auf keiner Seite gefunden: {sorted(fehlend)}")
    for ziel, inhalt in ausgaben.items():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(versioniere(inhalt, version), encoding="utf-8")
    (WURZEL / "sitemap.xml").write_text(sitemap(), encoding="utf-8")
    for name in ("impressum.html", "datenschutz.html"):
        datei = WURZEL / name
        datei.write_text(versioniere(datei.read_text(encoding="utf-8"), version), encoding="utf-8")
    print("Gebaut:", len(ausgaben), "Seiten")


if __name__ == "__main__":
    main()
