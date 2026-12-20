# async Bakaláři API v3

`async Bakaláři API v3` je asynchronní klient v Pythonu pro servery škol, které používají systém Bakaláři.
Knihovna se stará o přihlášení, obnovu tokenů a převod odpovědí serveru na přehledné datové třídy.
Je základem integrace [bakalari-ha](https://github.com/schizza/bakalari-ha) pro Home Assistant a součástí balíčku je i [příkazová řádka `bakalari`](cli/index.md).

!!! tip "Podporujte vývoj"
    Knihovna vzniká po večerech.
    Pokud vám ušetřila čas, můžete přispět na kafe přes [GitHub Sponsors](https://github.com/sponsors/schizza), [Ko-fi](https://ko-fi.com/schizza) nebo [Buy Me a Coffee](https://buymeacoffee.com/schizza).

## Přehled modulů

| Modul | Co umí |
| --- | --- |
| [Bakalari](bakalari/index.md) | přihlášení, tokeny, autorizované požadavky, [seznam škol](bakalari/seznam_skol.md) |
| [Komens](komens/index.md) | přijaté zprávy a nástěnka, nepřečtené zprávy, označení jako přečtené, přílohy |
| [Marks](marks/index.md) | známky po předmětech, nové a nepodepsané známky, filtry, průměry, snapshot, podepsání |
| [Timetable](timetable/index.md) | aktuální a stálý rozvrh, změny, filtr na třídu, skupinu, učitele, učebnu nebo žáka |
| [Homeworks](homeworks/index.md) | domácí úkoly, nesplněné úkoly, označení jako hotový, počet úkolů k udělání, přílohy |
| [Absence](absence/index.md) | absence po dnech a předmětech, součty, procento proti hranici školy |
| [Events](events/index.md) | akce školy (všechny, moje, veřejné), filtry podle dne, období a typu |
| [Substitutions](substitutions/index.md) | změny v rozvrhu na 14 dní jako plochý seznam |
| [User](user/index.md) | informace o uživateli, povolené moduly a práva, přítomnost žáka ve škole, token pro web |
| [Subjects](subjects/index.md) | předměty s kontakty na učitele, probraná témata |
| [Measures](measures/index.md) | výchovná opatření (pochvaly a důtky) |
| [FinalMarks](final_marks/index.md) | vysvědčení za celé studium |
| [Payments](payments/index.md) | třídní fond: zůstatek, pohyby, platební údaje |
| [CLI](cli/index.md) | všechny moduly z příkazové řádky, výstup do JSON, vlastní požadavek |

Všechny moduly sdílejí jednu instanci `Bakalari`, která drží HTTP session i tokeny.

## Instalace

Knihovna vyžaduje Python 3.13 nebo novější.
Instaluje se z [PyPI](https://pypi.org/project/async-bakalari-api/), vývojová verze přímo z GitHubu.

=== ":simple-pypi: PyPI"

    ```shell
    python3 -m pip install async-bakalari-api
    ```

=== ":octicons-mark-github-16: GitHub (větev dev)"

    ```shell
    python3 -m pip install "git+https://github.com/schizza/async-bakalari-api3.git@dev#egg=async-bakalari-api"
    ```

!!! note ""
    Podrobný postup včetně vytvoření virtuálního prostředí je v [podrobné instalaci](podrobna_instalace.md).

## Rychlý start

### 1. Server školy

Seznam škol se stahuje z veřejné služby Bakalářů.
Je dlouhý, proto ho omezte na město a výsledek si uložte do souboru.

```py linenums="1"
from async_bakalari_api import Bakalari, Schools

bakalari = Bakalari()
schools = await bakalari.schools_list(town="Chomutov")
if schools:
    await schools.save_to_file("skoly.json")

# příště už jen ze souboru
schools = await Schools().load_from_file("skoly.json")
server = schools.get_url("Základní škola")  # část názvu musí být jednoznačná
```

### 2. Přihlášení a tokeny

Heslo je potřeba jen při prvním přihlášení.
Se zapnutým `auto_cache_credentials` si klient tokeny načte ze souboru a po každé obnově je tam zase uloží.

```py linenums="1"
from async_bakalari_api import Bakalari

bakalari = Bakalari(server, auto_cache_credentials=True, cache_filename="credentials.json")

async with bakalari:
    if not bakalari.credentials.access_token:
        await bakalari.first_login("jmeno", "heslo")
```

### 3. Moduly

```py linenums="1"
import asyncio
from datetime import date

from async_bakalari_api import Absence, Bakalari, Events, Homeworks, Komens, Marks, Timetable


async def main() -> None:
    bakalari = Bakalari(server, auto_cache_credentials=True, cache_filename="credentials.json")

    async with bakalari:
        messages = await Komens(bakalari).fetch_messages()
        print(f"Zpráv: {len(messages)}, nepřečtených: {sum(not m.read for m in messages)}")

        marks = Marks(bakalari)
        await marks.fetch_marks()
        print(await marks.format_all_marks())

        week = await Timetable(bakalari).fetch_actual()
        print(week.format_week())

        homeworks = await Homeworks(bakalari).fetch_homeworks()
        for hw in homeworks.get_unfinished():
            print(hw.date_end, hw.content)

        report = await Absence(bakalari).fetch()
        print(report.format())

        events = await Events(bakalari).fetch_my(from_date=date.today())
        for event in events.upcoming():
            print(event.start, event.title)


asyncio.run(main())
```

Každý modul lze použít i jako asynchronní context manager, který otevře a zavře HTTP session za vás.

```py
async with Absence(bakalari) as absence:
    report = await absence.fetch()
```

## Logování

Knihovna loguje přes standardní `logging` a nabízí barevný strukturovaný formát s poli `event`, `url`, `method`, `latency_ms`, `retries`, `status` a `error`.

```py linenums="1"
import logging

from async_bakalari_api import configure_logging

configure_logging(logging.DEBUG)   # podrobné logy
configure_logging(logging.ERROR)   # jen chyby
```

Úroveň lze řídit i proměnnou prostředí `BAKALARI_LOG_LEVEL=DEBUG|INFO|WARNING|ERROR`.

## Výjimky

Doménové chyby jsou ve jmenném prostoru `Ex` (`async_bakalari_api.exceptions`).

| Výjimka | Kdy nastane |
| --- | --- |
| `Ex.InvalidLogin` | špatné jméno nebo heslo při `first_login` |
| `Ex.AccessTokenExpired`, `Ex.InvalidToken` | neplatný access token, klient ho sám obnoví a požadavek zopakuje |
| `Ex.RefreshTokenExpired`, `Ex.InvalidRefreshToken`, `Ex.RefreshTokenRedeemd` | obnova už není možná, je nutné nové `first_login` |
| `Ex.TokenMissing` | autorizovaný požadavek bez tokenů |
| `Ex.InvalidResponse` | server nevrátil očekávaný tvar odpovědi |
| `Ex.BadRequestException` | ostatní chyby HTTP (4xx, 5xx) |
| `Ex.InvalidHTTPMethod` | endpoint nepodporuje použitou metodu |
| `Ex.TimeoutException` | požadavek vypršel |
| `Ex.BadEndpointUrl` | chybí server nebo je URL endpointu špatně složená |
| `Ex.CacheError` | zapnuté ukládání tokenů bez názvu souboru |

```py linenums="1" title="Ošetření chyb"
from async_bakalari_api import Bakalari
from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex

bakalari = Bakalari(server="https://server_skoly")

try:
    async with bakalari:
        resp = await bakalari.send_auth_request(EndPoint.MARKS)
except Ex.RefreshTokenExpired:
    # tokeny už nejde obnovit, je nutné přihlášení jménem a heslem
    await bakalari.first_login("jmeno", "heslo")
except Ex.BadRequestException as err:
    print(f"Chybný požadavek: {err}")
```

## Home Assistant

Pokud chcete data z Bakalářů na nástěnce v Home Assistantu, nemusíte nic programovat.

- [bakalari-ha](https://github.com/schizza/bakalari-ha) je integrace postavená na této knihovně.
- [bakalari-ha-frontend](https://github.com/schizza/Bakalari-ha-frontend) přidává Lovelace karty pro přehled, rozvrh, známky, úkoly, zprávy a absenci.

## Co ještě chybí

Z [dokumentace API](https://github.com/bakalari-api/bakalari-api-v3/tree/master/moduly) knihovna zatím nepokrývá odesílání zpráv v Komens, předvídač průměru, pověřence GDPR a učitelskou třídní knihu.
Návrhy a hlášení chyb vítám v [Issues](https://github.com/schizza/async-bakalari-api3/issues).
