# Python-toolkit: GoPhish-resultaten → rapport

Ethical Hacking · AP Hogeschool Antwerpen · Kjento Cleybergh

`gophish_report.py` haalt via de **GoPhish-API** automatisch de campagneresultaten
op, analyseert ze (trechter, **klikratio**, **kwetsbaarste tijdstippen**) en schrijft
een **leesbaar Markdown-rapport** (`report.md`).

---

## 1. Installatie

```bash
# Op Ubuntu 24.04+ (aanrader):
sudo apt install -y python3-requests
```

---

## 2. API-sleutel

In GoPhish: rechtsboven **Account Settings → API Key** → kopieer de sleutel.

```bash
export GOPHISH_API_KEY="plak-hier-je-sleutel"
```

> Zet je API-sleutel nooit in screenshots of in je verslag, het is een geheim.

---

## 3. Gebruik

```bash
python3 gophish_report.py --url http://127.0.0.1:3333
```

Bekijk het rapport met `cat report.md`.

---

## 4. Wat het rapport bevat

- **Trechter:** verzonden → geopend → geklikt → gegevens ingevuld.
- **Klikratio** t.o.v. verzonden.
- **Kwetsbaarste tijdstippen:** piekuren en drukste weekdag (lokale tijd),
  de link met de psychologie van timing uit het theoriedocument.