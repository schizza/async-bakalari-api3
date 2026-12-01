# Modul Absence

Modul `Absence` načítá absenci přihlášeného žáka z endpointu `GET /api/3/absence/student`.
Umí:

- stáhnout absenci rozepsanou po dnech,
- stáhnout absenci rozepsanou po předmětech (pokud ji škola poskytuje),
- sečíst počty hodin za celý školní rok,
- spočítat celkové procento zameškaných hodin a porovnat ho s hranicí školy,
- vrátit data jako JSON nebo čitelný text.

Tento modul provádí autorizované dotazy.
Před použitím tedy musíte mít platné přihlašovací údaje (tokeny) v instanci `Bakalari`.
Viz [první přihlášení](../bakalari/first_login.md) a [Credentials](../bakalari/credentials.md).

Modul je dostupný od verze `0.11.0`.

---

## Třída Absence

```py linenums="1" title="class Absence"
from async_bakalari_api import Bakalari
from async_bakalari_api.absence import Absence

class Absence:
    """Client for fetching and parsing the student absence endpoint."""

    def __init__(self, bakalari: Bakalari) -> None: ...
```

!!! notice ""
    - Konstruktor přijímá pouze instanci `Bakalari`.
    - Modul využívá interně autorizované volání (`send_auth_request`) a tokeny si automaticky obnovuje.

### Použití s context managerem

```py linenums="1" title="Context manager"
from async_bakalari_api import Bakalari
from async_bakalari_api.absence import Absence

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Absence(bakalari) as absence:
    report = await absence.fetch()
    print(report.format())
```

Context manager zajistí otevření a zavření HTTP session přes `Bakalari`.

---

## Hlavní metody

### fetch

```py linenums="1"
async def fetch(self) -> AbsenceReport: ...
```

- Zavolá endpoint a vrátí rozparsovaný `AbsenceReport`.
- Vedlejší efekt: poslední načtený report je uložen v `get_last()`.
- Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

### get_last

```py linenums="1"
last: AbsenceReport | None = absence.get_last()
```

Vrátí poslední úspěšně načtený report (nebo `None`).

### parse

```py linenums="1"
@staticmethod
def parse(data: dict[str, Any]) -> AbsenceReport: ...
```

Statická metoda, která převede surovou odpověď endpointu na `AbsenceReport`.
Hodí se pro testy nebo pro zpracování dat uložených dřív.
Dny bez platného `Date` a předměty bez názvu se přeskočí s varováním v logu, počty se převádějí na `int` a dny se seřadí od nejstaršího.

---

## Datové struktury

### AbsenceReport

```py linenums="1"
class AbsenceReport:
    percentage_threshold: float | None
    days: list[AbsenceDay]
    subjects: list[AbsenceSubject]

    has_subjects: bool
    totals: AbsenceTotals
    lessons_total: int | None
    absences_total: int | None
    percentage: float | None
    over_threshold: bool | None

    def days_between(self, date_from, date_to=None) -> list[AbsenceDay]: ...
    def days_with_absence(self) -> list[AbsenceDay]: ...
    def as_dict(self) -> dict[str, Any]: ...
    def format(self) -> str: ...
```

- `percentage_threshold`: hranice absence ze serveru (`PercentageThreshold`), jako zlomek (`0.18` = 18 %).
- `days`: absence po dnech, od nejstaršího.
- `subjects`: absence po předmětech.
- `has_subjects`: `True`, pokud škola rozpis po předmětech poskytuje.
- `totals`: součet počtů hodin přes všechny dny.
- `lessons_total`: součet odučených hodin přes předměty.
- `absences_total`: součet zameškaných hodin přes předměty.
- `percentage`: celkové procento zameškaných hodin jako zlomek (`absences_total / lessons_total`).
- `over_threshold`: zda `percentage` dosáhlo hranice `percentage_threshold`.
- `days_between(date_from, date_to)`: dny v uzavřeném intervalu, přijímá `date` i `datetime`.
- `days_with_absence()`: jen dny, které mají alespoň jeden nenulový počet.
- `as_dict()`: snapshot vhodný pro JSON (data jako ISO řetězce, procenta jako zlomky).
- `format()`: čitelný souhrn s tabulkou předmětů.

!!! warning "Rozpis po předmětech vyžaduje oprávnění"
    Bez oprávnění `ShowAbsencePercentage` vrací server prázdné `AbsencesPerSubject`.
    Hodnoty, které se z něj počítají (`lessons_total`, `absences_total`, `percentage`, `over_threshold`), jsou pak `None`, nikdy `0`.
    Počty hodin po dnech (`days`, `totals`) jsou dostupné vždy.

### AbsenceDay

Počty hodin jednoho dne, názvy odpovídají polím API:

```py linenums="1"
class AbsenceDay:
    date: date
    unsolved: int          # Unsolved: nerozhodnuté
    ok: int                # Ok: omluvené
    missed: int            # Missed: neomluvené
    late: int              # Late: pozdní příchody
    soon: int              # Soon: brzké odchody
    school: int            # School: školní akce
    distance_teaching: int # DistanceTeaching: distanční výuka

    absent: int            # ok + missed + unsolved
    is_empty: bool         # všechny počty nulové
```

### AbsenceSubject

Absence v jednom předmětu:

```py linenums="1"
class AbsenceSubject:
    name: str
    lessons_count: int     # LessonsCount: odučené hodiny
    base: int              # Base: zameškané hodiny
    late: int
    soon: int
    school: int
    distance_teaching: int

    percentage: float | None  # base / lessons_count, None bez odučených hodin
```

### AbsenceTotals

Součet denních počtů za celý report, stejná pole jako `AbsenceDay` bez `date`, včetně `absent`.

!!! note "Význam počtů"
    Dokumentace API význam jednotlivých polí nepopisuje.
    Komentáře výše vychází z webového rozhraní Bakalářů.

---

## Příklad

```py linenums="1" title="Souhrn absence"
from async_bakalari_api import Bakalari
from async_bakalari_api.absence import Absence

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Absence(bakalari) as absence:
    report = await absence.fetch()

totals = report.totals
print(f"omluvené: {totals.ok}, neomluvené: {totals.missed}, nerozhodnuté: {totals.unsolved}")

if report.percentage is not None:
    print(f"zameškáno {report.percentage:.1%}, hranice {report.percentage_threshold:.0%}")
    if report.over_threshold:
        print("Pozor, hranice absence dosažena.")

for day in report.days_with_absence():
    print(day.date, day.absent)
```

Výstup `report.format()`:

```text
omluvené: 7  neomluvené: 1  nerozhodnuté: 1  pozdní příchody: 1  brzké odchody: 2  školní akce: 3  distanční: 4
zameškáno: 8/40 hodin, 20.0% (hranice 18%)

  Český jazyk a literatura    3/18     16.7%
  Matematika                  5/22     22.7%
```
