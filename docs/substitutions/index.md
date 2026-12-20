# Modul Substitutions

Modul `Substitutions` načítá změny v rozvrhu (suplování, odpadlé, přidané a přesunuté hodiny) z endpointu `GET /api/3/substitutions`.
Na rozdíl od [rozvrhu](../timetable/index.md) jde o plochý seznam změn, který se hodí pro upozornění typu „zítra odpadá první hodina".

Umí:

- stáhnout změny na 14 dní od pondělí tohoto týdne nebo od zadaného data,
- vyhledat změny podle dne, rozsahu dní nebo typu změny,
- vrátit jen zrušené hodiny,
- vrátit data jako JSON nebo čitelný text.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída Substitutions

```py linenums="1" title="class Substitutions"
from async_bakalari_api import Bakalari, Substitutions

class Substitutions:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

### fetch

```py
async def fetch(self, from_date: date | datetime | None = None) -> SubstitutionReport
```

- Bez `from_date` server vrátí 14 dní od pondělí tohoto týdne, s ním 14 dní od zadaného data včetně.
- Vrací `SubstitutionReport`, poslední výsledek je v `get_last()`.
- Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

### parse

```py
@staticmethod
def parse(data: dict[str, Any]) -> SubstitutionReport
```

Záznamy bez platného `Day` se přeskočí s varováním v logu.
Změny jsou seřazené podle dne, pořadí v rámci dne zůstává tak, jak ho poslal server.

---

## Datové struktury

### SubstitutionReport

```py linenums="1"
class SubstitutionReport:
    date_from: date | None
    date_to: date | None
    changes: SubstitutionList

    def as_dict(self) -> dict[str, Any]: ...
    def format(self) -> str: ...
```

### Substitution

```py linenums="1"
class Substitution:
    day: date
    change_subject: str | None   # předmět, kterého se změna týká
    hours: str | None            # např. "1. hod" nebo "3. - 4. hod"
    change_type: str | None      # Canceled, Added, Removed, Substitution, ...
    description: str | None      # např. "Vyjmuto z rozvrhu"
    time: str | None             # např. "8:00 - 8:45"
    type_abbrev: str | None
    type_name: str | None
    display_type: str | None     # např. "SubstituteTeacher"
    begin_time: str | None       # např. "12:45"
    end_time: str | None
    subject_abbrev: str | None   # předmět z podrobností hodiny
    class_abbrev: str | None     # např. "6.B"
    group_abbrev: str | None     # např. "celá"
    room_abbrev: str | None      # učebna

    subject: str | None          # change_subject, jinak subject_abbrev
    is_cancelled: bool           # change_type je Canceled, Cancelled nebo Removed
    def as_dict(self) -> dict[str, Any]: ...
```

!!! note "Hodnoty change_type"
    Knihovna přebírá `ChangeType` beze změny z API.
    V dokumentaci API se vyskytují `Canceled`, `Added` a `Removed`, reálný server posílá i `Substitution`, `RoomChanged` a `Absence` (školní akce).
    `is_cancelled` pokrývá zrušené a vyjmuté hodiny, přidané hodiny a suplování ne.

!!! tip "Předmět"
    Reálný server nechává `ChangeSubject` prázdný a předmět posílá v podrobnostech hodiny (`ChangeLessonInfo`).
    Použijte vlastnost `subject`, která vrátí předmět z toho pole, které server vyplnil.

### SubstitutionList

| Metoda | Význam |
| --- | --- |
| `on_date(day)` | změny v daném dni |
| `between(from_date, to_date=None)` | změny v uzavřeném rozsahu dní, `ValueError` při obráceném rozsahu |
| `by_type(change_type)` | změny daného typu, bez ohledu na velikost písmen |
| `cancelled()` | jen zrušené hodiny |
| `json()` | seznam změn jako JSON |

---

## Příklad

```py linenums="1" title="Co se mění zítra"
from datetime import date, timedelta

from async_bakalari_api import Bakalari, Substitutions

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Substitutions(bakalari) as subst:
    report = await subst.fetch()

tomorrow = date.today() + timedelta(days=1)
for change in report.changes.on_date(tomorrow):
    stav = "odpadá" if change.is_cancelled else change.change_type
    print(f"{change.hours} {change.subject or ''}: {stav}, {change.description}")
```
