<p align="center">
  <a href="https://pypi.org/project/async-bakalari-api/"><img alt="PyPI" src="https://img.shields.io/pypi/v/async-bakalari-api?label=PyPI"></a>
  <a href="https://pypi.org/project/async-bakalari-api/"><img alt="Python" src="https://img.shields.io/pypi/pyversions/async-bakalari-api"></a>
  <a href="https://github.com/schizza/async-bakalari-api3/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/schizza/async-bakalari-api3/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://codecov.io/gh/schizza/async-bakalari-api3"><img alt="codecov" src="https://codecov.io/gh/schizza/async-bakalari-api3/graph/badge.svg?token=KC2WYAOLOP"></a>
  <a href="LICENSE.md"><img alt="License" src="https://img.shields.io/github/license/schizza/async-bakalari-api3"></a>
</p>

# async Bakaláři API v3

Asynchronní klient v Pythonu pro [Bakaláři API v3](https://github.com/bakalari-api/bakalari-api-v3), tedy pro servery škol, které používají systém Bakaláři.
Knihovna se stará o přihlášení, obnovu tokenů a převod odpovědí serveru na přehledné datové třídy.
Je základem integrace [bakalari-ha](https://github.com/schizza/bakalari-ha) pro Home Assistant a součástí balíčku je i příkazová řádka `bakalari`.

🇨🇿 Podrobná dokumentace je na [async-bakalari-api.schizza.cz](https://async-bakalari-api.schizza.cz).
📋 Seznam změn najdete v [CHANGELOG.md](https://github.com/schizza/async-bakalari-api3/blob/main/CHANGELOG.md).

> **English:** asynchronous Python client for the Czech school system Bakaláři (API v3).
> Covers login and token refresh, messages, marks, timetable, homeworks, absence and school events.
> The documentation is in Czech because the system itself is used only in Czech schools.

## ☕ Líbí se vám to?

Knihovna vzniká po večerech mezi kontrolou žákovské a hledáním ztracených přezůvek.
Pokud vám ušetřila čas nebo nervy, můžete mi poslat pár šušňů na kafe.
Žádná částka není malá, i jedna káva pomůže udržet servery škol v dobré náladě.

[![GitHub Sponsors](https://img.shields.io/badge/GitHub-Sponsors-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/schizza)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-schizza-ff5e5b?logo=kofi&logoColor=white)](https://ko-fi.com/schizza)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-schizza-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/schizza)

## Obsah

- [Co knihovna umí](#co-knihovna-umí)
- [Instalace](#instalace)
- [Rychlý start](#rychlý-start)
- [Moduly](#moduly)
- [Příkazová řádka](#příkazová-řádka)
- [Home Assistant](#home-assistant)
- [Logování a chyby](#logování-a-chyby)
- [Co ještě chybí](#co-ještě-chybí)
- [Vývoj](#vývoj)
- [Licence](#licence)

## Co knihovna umí

| Modul | Co umí | Endpointy |
| --- | --- | --- |
| `Bakalari` | přihlášení jménem a heslem, automatická obnova a ukládání tokenů, seznam škol zapojených do Bakalářů | `/api/login`, `sluzby.bakalari.cz` |
| `Komens` | přijaté zprávy a nástěnka, nepřečtené zprávy, označení jako přečtené, stažení příloh | `/api/3/komens/*` |
| `Marks` | známky po předmětech, nové a nepodepsané známky, filtrování podle data, průměry, plochý výpis a snapshot pro ukládání, podepsání známek, předvídač průměru | `/api/3/marks`, `/api/3/marks/SetClassificationConfirmation`, `/api/3/marks/what-if`, `/api/3/marks/count-new` |
| `Timetable` | aktuální rozvrh pro libovolný týden a stálý rozvrh, změny a suplování, filtr na třídu, skupinu, učitele, učebnu nebo žáka | `/api/3/timetable/actual`, `/api/3/timetable/permanent` |
| `Homeworks` | domácí úkoly v zadaném období, nesplněné úkoly, označení úkolu jako hotový, počet úkolů k udělání, přílohy | `/api/3/homeworks/*` |
| `Absence` | absence po dnech a po předmětech, součty za školní rok, procento zameškaných hodin proti hranici školy | `/api/3/absence/student` |
| `Events` | akce školy (všechny, moje, veřejné), filtrování podle dne, období, typu a nadcházející akce | `/api/3/events`, `/api/3/events/my`, `/api/3/events/public` |
| `Substitutions` | změny v rozvrhu na 14 dní (suplování, odpadlé a přidané hodiny) jako plochý seznam | `/api/3/substitutions` |
| `User` | informace o uživateli a povolených modulech a právech, přítomnost žáka ve škole, jednorázový token pro přihlášení do webu, moduly webu | `/api/3/user`, `/api/3/user/student-at-school`, `/api/3/logintoken`, `/api/3/webmodule` |
| `Subjects` | předměty s kontakty na učitele, probraná témata v předmětu | `/api/3/subjects`, `/api/3/subjects/themes/{id}` |
| `Measures` | výchovná opatření (pochvaly a důtky) za celé studium | `/api/3/marks/measures` |
| `FinalMarks` | vysvědčení za celé studium včetně průměrů a absence | `/api/3/marks/final` |
| `Payments` | třídní fond: zůstatek, pohyby po měsících, platební údaje | `/api/3/payments/classfund/*` |
| CLI `bakalari` | všechny moduly z příkazové řádky, uložení výstupů do JSON, vlastní požadavek na libovolný endpoint | |

Všechny moduly jsou asynchronní a sdílejí jednu instanci `Bakalari`, která drží HTTP session i tokeny.
Odpovědi serveru se převádějí na datové třídy s pomocnými metodami a každý modul umí vrátit data i jako JSON.

## Instalace

Knihovna vyžaduje Python 3.13 nebo novější.

```shell
python3 -m pip install async-bakalari-api
```

Vývojovou verzi lze nainstalovat přímo z GitHubu.

```shell
python3 -m pip install "git+https://github.com/schizza/async-bakalari-api3.git@dev#egg=async-bakalari-api"
```

## Rychlý start

### 1. Najděte server školy

Seznam škol se stahuje z veřejné služby Bakalářů a je dlouhý, proto ho omezte na město a výsledek si uložte.

```python
from async_bakalari_api import Bakalari, Schools


async def najdi_skolu() -> str:
    bakalari = Bakalari()
    schools = await bakalari.schools_list(town="Chomutov")
    if schools is None:
        raise RuntimeError("Seznam škol se nepodařilo stáhnout")
    await schools.save_to_file("skoly.json")
    return schools.get_url("Základní škola")  # část názvu musí být jednoznačná
```

Příště už stačí seznam načíst ze souboru.

```python
schools = await Schools().load_from_file("skoly.json")
server = schools.get_url("Základní škola")
```

### 2. Přihlaste se a nechte si ukládat tokeny

Heslo je potřeba jen při prvním přihlášení.
Při zapnutém `auto_cache_credentials` si klient tokeny sám načte ze souboru a po každé obnově je tam zase uloží.

```python
from async_bakalari_api import Bakalari

bakalari = Bakalari(
    server,
    auto_cache_credentials=True,
    cache_filename="credentials.json",
)

async with bakalari:
    if not bakalari.credentials.access_token:
        await bakalari.first_login("jmeno", "heslo")
```

### 3. Použijte moduly

```python
import asyncio
from datetime import date

from async_bakalari_api import (
    Absence,
    Bakalari,
    Events,
    Homeworks,
    Komens,
    Marks,
    Timetable,
)


async def main() -> None:
    bakalari = Bakalari(
        server, auto_cache_credentials=True, cache_filename="credentials.json"
    )

    async with bakalari:
        messages = await Komens(bakalari).fetch_messages()
        print(
            f"Zpráv: {len(messages)}, nepřečtených: {sum(not m.read for m in messages)}"
        )

        marks = Marks(bakalari)
        await marks.fetch_marks()
        print(await marks.format_all_marks())

        week = await Timetable(bakalari).fetch_actual()
        print(week.format_week())

        homeworks = await Homeworks(bakalari).fetch_homeworks()
        for hw in homeworks.get_unfinished():
            print(hw.subject.abbrev if hw.subject else "", hw.date_end, hw.content)

        report = await Absence(bakalari).fetch()
        print(report.format())

        events = await Events(bakalari).fetch_my(from_date=date.today())
        for event in events.upcoming():
            print(event.start, event.title)


asyncio.run(main())
```

Každý modul lze použít i jako asynchronní context manager, který otevře a zavře HTTP session za vás.

```python
async with Absence(bakalari) as absence:
    report = await absence.fetch()
```

## Moduly

### Komens (zprávy)

```python
komens = Komens(bakalari)

messages = await komens.fetch_messages()  # přijaté zprávy
noticeboard = await komens.fetch_noticeboard()  # nástěnka
unread = await komens.get_unread_messages()
count = await komens.count_unread_messages()  # přímý dotaz na server

msg = messages.get_message_by_id("ID zprávy")
today = messages.get_messages_by_date(date.today())

await komens.message_mark_read(msg.mid)
filename, data = await komens.get_attachment(msg.attachments[0].id)
```

Každá zpráva (`MessageContainer`) má `mid`, `title`, `text`, `sent`, `sender`, `read` a seznam `attachments`.

### Marks (známky)

```python
marks = Marks(bakalari)
await marks.fetch_marks()

subjects = await marks.get_subjects()
new = await marks.get_new_marks()  # jen nové známky, seskupené po předmětech
unsigned = await marks.get_unconfirmed_marks()  # známky čekající na podpis rodiče
flat = await marks.get_flat(date_from=datetime(2026, 9, 1), order="desc")
snapshot = await marks.get_snapshot()  # dict se subjects, marks_grouped a marks_flat
summary = await marks.get_all_marks_summary()  # průměry a počty

new_ids, new_items = await marks.diff_ids(previous_ids)  # co přibylo od minula
await marks.async_sign_marks([s.id for s in unsigned])  # podepsání známek

# předvídač: jaký bude průměr, když přijde jednička s váhou 5 a dvojka
result = await marks.what_if(subjects[0].id, [PredictedMark("1", weight=5), ("2", 1)])
print(result.average_text)
```

### Timetable (rozvrh)

```python
from async_bakalari_api.timetable import TimetableContext

tt = Timetable(bakalari)

week = await tt.fetch_actual(for_date=date(2026, 12, 21))
permanent = await tt.fetch_permanent()
class_week = await tt.fetch_actual(
    context=TimetableContext(kind="class", id="ID třídy")
)

for day in week.days:
    print(day.date.date(), day.day_type, day.description)
    for atom in day.atoms:
        subject, teacher, room, groups = week.resolve(atom)
        hour = week.hours[atom.hour_id]
        print(
            f"  {hour.caption}. {hour.begin_time} {subject.abbrev if subject else ''}",
            atom.change,
        )
```

Změny v rozvrhu (suplování, odpadlé hodiny, přesuny) jsou u hodiny v `atom.change`, typ dne je v `day.day_type`.

### Homeworks (úkoly)

```python
hw = Homeworks(bakalari)

homeworks = await hw.fetch_homeworks(
    from_date=date(2026, 9, 1), to_date=date(2026, 12, 31)
)
todo = homeworks.get_unfinished()
math = homeworks.get_homeworks_by_subject("M")
due = homeworks.get_homeworks_by_date(date.today(), date.today() + timedelta(days=7))

count = await hw.count_actual()  # počet úkolů k udělání podle serveru
await hw.set_finished("ID úkolu")  # označit jako hotový
filename, data = await hw.get_attachment("ID přílohy")
```

Úkol rozlišuje `finished` (označil žák), `done` a `closed` (nastavil učitel).

### Absence

```python
report = await Absence(bakalari).fetch()

report.totals.ok, report.totals.missed, report.totals.unsolved
report.percentage, report.percentage_threshold, report.over_threshold
report.days_with_absence()
report.subjects  # jen pokud to škola povoluje
report.as_dict()
```

### Events (akce)

```python
events = Events(bakalari)

mine = await events.fetch_my()  # celý školní rok
public = await events.fetch_public(from_date=date.today())
everything = await events.fetch_all()

events_today = mine.on_date(date.today())
next_week = mine.between(date.today(), date.today() + timedelta(days=7))
trips = mine.by_type("exkurze")

for event in mine.upcoming():
    print(event.start, event.end, event.whole_day, event.title, event.type_name)
```

Akce má jednu nebo více `times` (každá s `start`, `end` a `whole_day`), typ, třídy, učitele, místnosti a žáky.

### Substitutions (změny v rozvrhu)

```python
report = await Substitutions(bakalari).fetch()  # 14 dní od pondělí tohoto týdne
report = await Substitutions(bakalari).fetch(from_date=date.today())

for change in report.changes.on_date(date.today()):
    print(change.hours, change.change_type, change.description, change.is_cancelled)
```

Na rozdíl od rozvrhu je to plochý seznam změn, vhodný pro upozornění typu „zítra odpadá první hodina".

### User (uživatel)

```python
user = User(bakalari)

info = await user.fetch()
info.full_name, info.user_type, info.school_class.abbrev if info.school_class else None
info.has_module("Events"), info.has_right("Absence", "ShowAbsencePercentage")

at_school = await user.student_at_school()  # modul Přístupový systém
token = await user.login_token()  # jednorázový token pro web Bakalářů
```

Podle `enabled_modules` poznáte, které části API škola zpřístupňuje, dřív než na ně pošlete požadavek.

### Subjects (předměty), Measures (výchovná opatření), FinalMarks (vysvědčení)

```python
subjects = await Subjects(bakalari).fetch()
teacher = subjects.get_by_abbrev("M").teacher
print(teacher.name, teacher.email, teacher.phones)
themes = await Subjects(bakalari).fetch_themes(subjects[0].id)

measures = await Measures(bakalari).fetch()
for m in measures.praises():
    print(m.date, m.type_label, m.text)

terms = await FinalMarks(bakalari).fetch()
print(terms.latest().format())
```

### Payments (třídní fond)

```python
payments = Payments(bakalari)

summary = await payments.fetch_summary()  # zůstatek a útrata
fund = await payments.fetch_classfund(sort="desc")
for item in fund.expenses():
    print(item.date, item.description, item.amount)
info = await payments.fetch_payment_info()  # účet a symboly pro platbu
```

Modul funguje jen na školách, které mají zapnuté Platby.

## Příkazová řádka

Po instalaci je dostupný příkaz `bakalari`.
Při prvním spuštění s přepínačem `-a` si uloží server školy a tokeny, další běhy už potřebují jen `-a`.

```shell
# první přihlášení, vytvoří config.json a credentials.json
bakalari -a -F jmeno heslo -t Chomutov -s "Základní škola"

# dále stačí
bakalari -a komens -u                 # nepřečtené zprávy
bakalari -a marks --summary           # průměry a počty známek
bakalari -a marks -l --from 2026-09-01
bakalari -a marks --what-if ID_PREDMETU --mark 1:5 --mark 2   # předvídač průměru
bakalari -a timetable                 # rozvrh na tento týden
bakalari -a timetable -p              # stálý rozvrh
bakalari -a homeworks -u              # nesplněné úkoly
bakalari -a absence                   # souhrn absence
bakalari -a events -u                 # nadcházející akce
bakalari -a events --public --from 2026-09-01 -s akce.json
bakalari -a substitutions             # změny v rozvrhu na 14 dní
bakalari -a user                      # informace o uživateli a modulech
bakalari -a user --at-school          # je žák ve škole?
bakalari -a subjects                  # předměty s kontakty na učitele
bakalari -a measures                  # pochvaly a důtky
bakalari -a final -l                  # poslední vysvědčení
bakalari -a payments --summary        # zůstatek třídního fondu

# libovolný endpoint
bakalari -a request /api/3/user
```

Seznam škol nevyžaduje přihlášení.

```shell
bakalari -N -t Brno schools -l
bakalari -N schools -s skoly.json
```

Úplný popis přepínačů je v [dokumentaci CLI](https://async-bakalari-api.schizza.cz/cli/) nebo pod `bakalari -h` a `bakalari <příkaz> -h`.

## Home Assistant

Pokud chcete data z Bakalářů na nástěnce v Home Assistantu, nemusíte nic programovat.

- [bakalari-ha](https://github.com/schizza/bakalari-ha) je integrace postavená na této knihovně: senzory známek, zpráv, úkolů, absence, rozvrh a kalendář pro každé dítě.
- [bakalari-ha-frontend](https://github.com/schizza/Bakalari-ha-frontend) přidává Lovelace karty pro přehled, rozvrh, známky, úkoly, zprávy a absenci.

## Logování a chyby

Knihovna loguje přes standardní `logging` a nabízí barevný strukturovaný formát s poli `event`, `url`, `method`, `latency_ms`, `retries` a `status`.

```python
import logging
from async_bakalari_api import configure_logging

configure_logging(logging.DEBUG)  # nebo proměnná prostředí BAKALARI_LOG_LEVEL=DEBUG
```

Chyby jsou ve jmenném prostoru `Ex`.

| Výjimka | Kdy nastane |
| --- | --- |
| `Ex.InvalidLogin` | špatné jméno nebo heslo při `first_login` |
| `Ex.AccessTokenExpired`, `Ex.InvalidToken` | neplatný access token, klient ho sám obnoví a požadavek zopakuje |
| `Ex.RefreshTokenExpired`, `Ex.InvalidRefreshToken` | obnova už není možná, je nutné nové `first_login` |
| `Ex.TokenMissing` | autorizovaný požadavek bez tokenů |
| `Ex.InvalidResponse` | server nevrátil očekávaný tvar odpovědi |
| `Ex.BadRequestException` | ostatní chyby HTTP (4xx, 5xx) |
| `Ex.TimeoutException` | požadavek vypršel |
| `Ex.BadEndpointUrl` | chybí server nebo je URL endpointu špatně složená |
| `Ex.CacheError` | zapnuté ukládání tokenů bez názvu souboru |

## Co ještě chybí

Z [dokumentace API](https://github.com/bakalari-api/bakalari-api-v3/tree/master/moduly) knihovna zatím nepokrývá:

- odesílání zpráv v Komens (`komens/message`, `komens/message-types`, koncepty),
- pověřence GDPR (`gdpr/*`),
- učitelskou třídní knihu (`classbook`, `lesson/*`), ke které rodič ani žák nemá práva.

Návrhy a hlášení chyb vítám v [Issues](https://github.com/schizza/async-bakalari-api3/issues).

## Vývoj

```shell
git clone https://github.com/schizza/async-bakalari-api3.git
cd async-bakalari-api3
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt -e .

ruff check . && ruff format --check .
pytest
```

Pull requesty směřujte do větve `dev`.
Větev `main` odpovídá poslední vydané verzi na PyPI.

## Licence

Knihovna je dostupná pod licencí [Apache 2.0](LICENSE.md).
Bakaláři je ochranná známka společnosti BAKALÁŘI software s.r.o., tento projekt s ní není nijak spojen.
