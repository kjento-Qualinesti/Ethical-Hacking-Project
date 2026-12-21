#!/usr/bin/env python3
"""
gophish_report.py - GoPhish-resultaten ophalen, analyseren en rapporteren.
Ethical Hacking labo (AP Hogeschool) - Kjento Cleybergh.

Haalt via de GoPhish-API de campagneresultaten op, berekent de trechter,
de klikratio en de kwetsbaarste tijdstippen, en schrijft 'report.md'.

Gebruik:
  export GOPHISH_API_KEY="jouw-sleutel"
  python3 gophish_report.py --url http://127.0.0.1:3333
"""

import argparse
import os
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

import requests

FUNNEL = ["Email Sent", "Email Opened", "Clicked Link", "Submitted Data"]
WEEKDAGEN = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
TIJD = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:?\d{2})?")


def parse_tijd(s):
    """Zet een GoPhish-tijd (ISO, ook met nanoseconden/Z) om naar lokale tijd."""
    m = TIJD.search(s or "")
    if not m:
        return None
    datum, tijd, frac, tz = m.groups()
    dt = datetime.fromisoformat(f"{datum}T{tijd}.{(frac or '0')[:6].ljust(6, '0')}")
    if tz in (None, "", "Z"):
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        tz = tz.replace(":", "")
        teken = 1 if tz[0] == "+" else -1
        offset = timedelta(hours=int(tz[1:3]), minutes=int(tz[3:5]))
        dt = dt.replace(tzinfo=timezone(teken * offset))
    return dt.astimezone()


def main():
    parser = argparse.ArgumentParser(description="GoPhish-resultaten -> report.md")
    parser.add_argument("--url", default="http://127.0.0.1:3333", help="GoPhish admin-URL")
    args = parser.parse_args()

    api_key = os.environ.get("GOPHISH_API_KEY")
    if not api_key:
        sys.exit("Zet eerst je API-sleutel: export GOPHISH_API_KEY=...")

    # Campagnes ophalen via de API
    antwoord = requests.get(
        args.url.rstrip("/") + "/api/campaigns/",
        headers={"Authorization": "Bearer " + api_key},
        timeout=20,
    )
    antwoord.raise_for_status()
    campagnes = antwoord.json()
    if not campagnes:
        sys.exit("Geen campagnes gevonden.")

    regels = ["# Phishing-campagne - resultatenrapport", ""]

    for campagne in campagnes:
        timeline = campagne.get("timeline", []) or []

        # Trechter (unieke doelen per fase) + tijdstippen van klikken/invullen
        uniek = {fase: set() for fase in FUNNEL}
        uren, dagen = Counter(), Counter()
        for event in timeline:
            bericht = event.get("message", "")
            email = event.get("email", "")
            if bericht in uniek and email:
                uniek[bericht].add(email)
            if bericht in ("Clicked Link", "Submitted Data"):
                dt = parse_tijd(event.get("time"))
                if dt:
                    uren[dt.hour] += 1
                    dagen[dt.weekday()] += 1

        aantal = {fase: len(uniek[fase]) for fase in FUNNEL}
        verzonden = aantal["Email Sent"] or len(campagne.get("results", []))
        pct = lambda n: (100 * n / verzonden) if verzonden else 0

        regels += [
            f"## {campagne.get('name', 'Campagne')}", "",
            "| Fase | Aantal | % van verzonden |",
            "| --- | ---: | ---: |",
            f"| Verzonden | {aantal['Email Sent']} | 100,0% |",
            f"| Geopend | {aantal['Email Opened']} | {pct(aantal['Email Opened']):.1f}% |",
            f"| Geklikt | {aantal['Clicked Link']} | {pct(aantal['Clicked Link']):.1f}% |",
            f"| Gegevens ingevuld | {aantal['Submitted Data']} | {pct(aantal['Submitted Data']):.1f}% |",
            "",
            f"**Klikratio: {pct(aantal['Clicked Link']):.1f}%**", "",
        ]
        if uren:
            piek = ", ".join(f"{u:02d}u ({n}x)" for u, n in uren.most_common(3))
            drukste_dag = WEEKDAGEN[dagen.most_common(1)[0][0]]
            regels += [f"**Kwetsbaarste tijdstippen:** {piek} - drukste dag: {drukste_dag}.", ""]

    with open("report.md", "w", encoding="utf-8") as bestand:
        bestand.write("\n".join(regels))
    print("Rapport geschreven naar report.md")


if __name__ == "__main__":
    main()