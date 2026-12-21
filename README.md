# Phishing-labo: geïsoleerde Docker-omgeving

Ethical Hacking · AP Hogeschool Antwerpen · Kjento Cleybergh

Een volledig **localhost** phishing-lab met **GoPhish** (phishing-framework) en
**Mailpit** (lokale testmailserver + mail-sink). Draait identiek op **Docker
Desktop** (laptop/pc) en op een **Linux-VM**. Geen enkele phishingmail verlaat
het lab.

---

## 1. Architectuur in één oogopslag

```
          ┌─────────────────────────── jouw machine / VM ───────────────────────────┐
          │                                                                         │
 browser  │   http://127.0.0.1:3333   ┌───────────────┐   SMTP (mailpit:1025)       │
 ─────────┼──────────────────────────▶│   GoPhish     │──────────────┐              │
 (admin)  │                           │  admin + phish │              ▼              │
          │   http://127.0.0.1:8080   └───────────────┘      ┌─────────────────┐     │
 slachtof.│◀──────────────────────────  landingspagina       │    Mailpit      │    │
 (test)   │                                                   │  SMTP-sink +    │    │
          │   http://127.0.0.1:8025  ────────────────────────▶│  web-UI (8025)  │    │
          │   (bekijk 'verzonden' mail)                       └─────────────────┘    │
          │                                                                          │
          │   netwerk: phishlab (docker bridge), poorten enkel op 127.0.0.1         │
          └──────────────────────────────────────────────────────────────────────────┘
```

| Component | Rol | Bereikbaar op |
| --- | --- | --- |
| GoPhish admin | Campagnes beheren, resultaten zien, API | `http://127.0.0.1:3333` |
| GoPhish phish | Serveert de landingspagina naar het 'slachtoffer' | `http://127.0.0.1:8080` |
| Mailpit web-UI | Toont elke door GoPhish verstuurde mail | `http://127.0.0.1:8025` |
| Mailpit SMTP | Ontvangt mail van GoPhish (intern) | `mailpit:1025` (in het dockernetwerk) |
| Awareness-pagina | Educatieve pagina na het invullen | `http://127.0.0.1:8090/awareness.html` |

---

## 2. Vereisten

**Linux-VM (Ubuntu)**
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"   # even uit- en opnieuw inloggen
```

Controleer:
```bash
docker --version
docker compose version
```

> Werk je via een VM + SSH, tunnel dan alle poorten naar je laptop (incl. 8090
> voor de awareness-pagina):
> ```bash
> ssh -L 3333:127.0.0.1:3333 -L 8025:127.0.0.1:8025 -L 8080:127.0.0.1:8080 -L 8090:127.0.0.1:8090 kj@<vm-ip>
> ```

---

## 3. Starten

Vanuit de map met `docker-compose.yml`:

```bash
docker compose pull      # eenmalig internet nodig: images ophalen
docker compose up -d     # start het lab in de achtergrond
docker compose ps        # controleer dat beide containers 'running' zijn
```

### Het GoPhish-adminwachtwoord ophalen
GoPhish genereert bij de **allereerste start** een willekeurig adminwachtwoord
en logt dat één keer. Haal het op uit de logs:

```bash
docker compose logs gophish | grep -i "password"
```

Log daarna in op `http://127.0.0.1:3333` met gebruiker **admin** en dat
wachtwoord. GoPhish vraagt meteen om het te wijzigen.

---

## 4. Sending Profile instellen (GoPhish → Mailpit)

In de GoPhish-admin-UI, onder **Sending Profiles → New Profile**:

| Veld | Waarde |
| --- | --- |
| Name | `Mailpit-lab` |
| From | `no-reply@nova-bank.test` (fictief domein) |
| Host | `mailpit:1025` |
| Username / Password | leeg laten (of willekeurig, Mailpit accepteert alles) |
| TLS | **uit** |

Klik **Send Test Email**, open daarna `http://127.0.0.1:8025/`, de testmail
staat in Mailpit. Zo bewijs je dat mail binnen het lab blijft.

![Sending Profile](screenshots/01-sending-profile.png)
![Sending Profile](screenshots/01.1-sending-profile.png)
![Sending Profile](screenshots/01.2-sending-profile.png)

---

## 5. Isolatie: waarom er niets naar buiten lekt

1. **Poorten op `127.0.0.1`.** Alle services zijn enkel vanaf deze machine
   bereikbaar, niet vanaf het netwerk/internet.
2. **Mailpit is een sink.** Het aanvaardt SMTP maar relayt *nooit* door naar een
   echte mailserver. Zet je GoPhish-sending-profile op `mailpit:1025`, dan is er
   geen pad naar een echte inbox, ook niet per ongeluk.
3. **Fictieve accounts en domein.** Gebruik enkel testdoelen met een fictief
   domein (bv. `*.test`, dat nooit publiek resolvet). Geen echte personen.
4. **Internet enkel bij setup.** Na `docker compose pull` kan de VM/machine
   offline. Voor maximale zekerheid: draai het lab in een VM zonder netwerkkaart
   of met een host-only netwerk.

---

## 6. Landing Page

Menu **Landing Pages → New Page**. Naam `NovaBank-login`. Klik **eerst** op
**`< >` Source**, plak dan `landingspagina.html`. Vink **Capture Submitted Data**
aan en zet een **Redirect to** (zie de awareness-pagina hieronder).

![Landing Page in Source-modus](screenshots/02-landing-page.png)

### Awareness-pagina (redirect na invullen)

Na het invullen sturen we het testdoel naar een educatieve pagina
(`awareness.html`, "Dit was een phishing-simulatie"). Host die met een eenvoudige
webserver in de VM, in de map waar `awareness.html` staat:

```bash
cd phishlab/poc          # map met awareness.html
python3 -m http.server 8090
```

Zet daarna in de landing page het veld **Redirect to** op:

```
http://127.0.0.1:8090/awareness.html
```

Zorg dat poort **8090** mee in je SSH-tunnel zit (zie vereisten). Zo doorloopt het
testdoel de volledige flow: lokmail → nagemaakte login → credential capture →
educatieve afsluiting.

---

## 7. Email Template

Menu **Email Templates → New Template**. Naam `NovaBank-lure`, onderwerp
`Actie vereist: bevestig je NovaBank-account`. Opnieuw **eerst Source**, dan
`email-template.html` plakken. Laat **Add Tracking Image** aanstaan.

![Email Template in Source-modus](screenshots/03-email-template.png)

---

## 8. Testdoelen (fictief)

Menu **Users & Groups → New Group**. Naam `Testdoelen`. Voeg enkel **verzonnen**
personen toe met een `@novabank.test`-adres (dat domein resolvet nooit publiek).

![Testgroep](screenshots/04-testgroep.png)

---

## 9. Campagne aanmaken en lanceren

Menu **Campaigns → New Campaign**. Template `NovaBank-lure`, Landing Page
`NovaBank-login`, **URL** `http://127.0.0.1:8080`, Sending Profile `Mailpit-lab`,
Group `Testdoelen`. Klik **Launch Campaign**.

![Campagne aanmaken](screenshots/05-campagne.png)

---

## 10. De keten controleren

**Mailpit** (`http://127.0.0.1:8025`), de mail rendert als een echte NovaBank-mail
met simulatie-banner en knop:

![Mail in Mailpit](screenshots/06-mail-mailpit.png)

Klik de knop → je landt op de **gelabelde NovaBank-landingspagina**:

![Landingspagina](screenshots/07-landingspagina.png)

Vul test-gegevens in en klik **Aanmelden** (simuleert een slachtoffer dat gegevens
afgeeft). Na het invullen word je doorgestuurd naar de **awareness-pagina**, de
educatieve afsluiting van de flow:

![Awareness-pagina](screenshots/08-awareness.png)

---

## 11. Resultaten in GoPhish

Menu **Campaigns → jouw campagne**. De trechter loopt op:
**Email Sent → Opened → Clicked Link → Submitted Data**.

![Resultaten / trechter](screenshots/09-resultaten-funnel.png)

---

## 12. Rapport genereren (Python-toolkit)

`gophish_report.py` haalt via de **GoPhish-API** de resultaten op en schrijft een
rapport met **klikratio** en **kwetsbaarste tijdstippen**.

```bash
sudo apt install -y python3-requests
export GOPHISH_API_KEY="<jouw-api-sleutel-uit-Account-Settings>"
python3 gophish_report.py --url http://127.0.0.1:3333
cat report.md
```

![Rapport-output](screenshots/10-rapport.png)

---

## 13. Beheer

```bash
docker compose logs -f gophish   # live logs volgen
docker compose logs mailpit      # logs zien
docker compose stop              # pauzeren
docker compose start             # hervatten
docker compose down              # stoppen + containers verwijderen
docker compose down -v           # idem + volumes wissen (schone lei)
```

---

## 14. Troubleshooting

| Symptoom | Oorzaak / oplossing |
| --- | --- |
| `127.0.0.1:3333` geeft niets | GoPhish nog aan het opstarten; check `docker compose logs gophish` |
| Admin-UI wil https | Deze opzet zet admin op **http**; gebruik expliciet `http://` in de browser |
| Testmail komt niet in Mailpit | Host moet `mailpit:1025` zijn (niet `localhost`); TLS uit |
| Klik op mail-knop → connection refused | Poort `8080` niet getunneld; voeg `-L 8080:127.0.0.1:8080` toe aan je SSH-tunnel |
| Awareness-pagina geeft 404 | `python3 -m http.server 8090` in de verkeerde map gestart; start hem in de map met `awareness.html` |
| HTML toont als platte tekst | In de editor eerst op **Source** klikken, dan pas plakken |
| Image `gophish/gophish` niet gevonden | Bouw zelf uit de officiële GoPhish-bron (GitHub `gophish/gophish`, bevat een Dockerfile) en vervang de `image:`-regel door een `build:`-sectie |
| Poort al in gebruik | Pas de host-poort links van de `:` aan in `docker-compose.yml` |

---

## 15. Veiligheid & ethiek

- Alles draait **localhost** in Docker; Mailpit is een **sink** (verstuurt nooit
  naar buiten).
- Enkel **fictieve testaccounts** met een `*.test`-domein, geen echte personen.
- **Fictief merk** (NovaBank) met zichtbare simulatie-banner, geen kloon van een
  bestaande dienst.
- Na het invullen volgt een **awareness-pagina** (leerzaam, niet bestraffend).
- De `Replay Credentials`-functie van GoPhish wordt **niet** gebruikt.
---

## 16. Achtergrond: enkele theoretische aandachtspunten

Korte samenvatting van een paar begrippen uit het theoretisch onderzoek; de
volledige uitwerking staat in het verslag.

**Wat betekent "de secure email gateway omzeilen"?**
Een secure email gateway (SEG) is de filter die alle inkomende mail scant vóór ze
in de inbox belandt (reputatie van de afzender, links, bijlagen, gekende
phishing-kenmerken). "Omzeilen" wil zeggen: ervoor zorgen dat de phishingmail
tóch door die filter raakt, bijvoorbeeld door het eigen domein een correcte
SPF/DKIM/DMARC te geven, de link te verbergen achter een URL-shortener of QR-code,
de kwaadaardige pagina pas ná levering actief te maken, of de mail te hosten op
een vertrouwde clouddienst.

**Hoe effectief zijn SPF/DKIM/DMARC, en waarom is DMARC-rapportage belangrijk?**
Correct ingesteld (SPF en DKIM uitgelijnd, DMARC op `reject`) stopt deze laag het
rechtstreeks vervalsen van je eigen domein zo goed als volledig. Beperkingen: het
doet niets tegen lookalike-domeinen, en veel organisaties blijven op `p=none`
staan. De **DMARC-rapportage (RUA)** is net wat een correcte configuratie mogelijk
maakt: de aggregate-rapporten tonen welke bronnen namens je domein verzenden, zodat
je eerst alle legitieme verzenders kunt opnemen en pas daarna veilig opschuift van
`p=none` naar `quarantine` en `reject` zonder eigen mail te blokkeren.

**Kan phishing zonder mail of kwaadaardige URL?**
Ja. De essentie is misleiding, niet het kanaal. Voorbeelden zonder lokmail of
neppagina:
- **Vishing:** telefonisch, de aanvaller speelt helpdesk/bank en vraagt het
  wachtwoord of een MFA-code.
- **MFA-fatigue (push-bombing):** de aanvaller heeft het wachtwoord al en spamt
  push-goedkeuringen tot het slachtoffer "Goedkeuren" tikt.
- **Device-code phishing:** het slachtoffer voert een code in op de échte
  Microsoft-pagina en autoriseert zo het toestel van de aanvaller (legitieme URL).
- **Evil twin / valse wifi:** een nep-wifinetwerk met captive portal dat om
  inloggegevens vraagt.
- **Quishing met een fysieke QR-code:** een kwaadaardige QR-sticker, zonder mail.