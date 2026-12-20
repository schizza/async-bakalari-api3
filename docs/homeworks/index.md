# Modul Homeworks

Modul `Homeworks` načítá domácí úkoly z endpointu `GET /api/3/homeworks`.
Umí:

- stáhnout úkoly zadané nebo s termínem v zadaném období,
- vrátit úkoly, které žák ještě neoznačil jako hotové,
- filtrovat podle předmětu nebo termínu odevzdání,
- označit úkol jako hotový nebo nehotový,
- zjistit počet úkolů k udělání podle serveru,
- stáhnout přílohu úkolu.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.12.0`.

---

## Třída Homeworks

```py linenums="1" title="class Homeworks"
from async_bakalari_api import Bakalari, Homeworks

class Homeworks:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

!!! notice ""
    - Konstruktor přijímá pouze instanci `Bakalari`.
    - Poslední načtený seznam je v `homeworks.homeworks`.
    - Třídu lze použít jako asynchronní context manager, který otevře a zavře HTTP session přes `Bakalari`.

```py linenums="1" title="Context manager"
from async_bakalari_api import Bakalari, Homeworks

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Homeworks(bakalari) as hw:
    homeworks = await hw.fetch_homeworks()
    print(homeworks)
```

---

## Hlavní metody

### fetch_homeworks

```py
async def fetch_homeworks(
    self,
    from_date: datetime | date | None = None,
    to_date: datetime | date | None = None,
) -> HomeworkList
```

- Server vrací úkoly zadané nebo s termínem mezi `from_date` a `to_date`.
- Bez parametrů server použije 14 dní zpět a 1 den dopředu.
- Vrací `HomeworkList` a uloží ho do `homeworks.homeworks`.
- Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

```py linenums="1"
from datetime import date, timedelta

homeworks = await hw.fetch_homeworks(
    from_date=date.today() - timedelta(days=30),
    to_date=date.today() + timedelta(days=14),
)
```

### count_actual

```py
async def count_actual(self) -> int
```

Vrátí počet úkolů k udělání tak, jak ho počítá server (endpoint `homeworks/count-actual`).
Na reálných datech odpovídá úkolům, které nemají `done` ani `finished`.
Pokud server nevrátí číslo, vyhodí `Ex.InvalidResponse`.

### set_finished

```py
async def set_finished(self, id: str, finished: bool = True) -> bool
```

Označí úkol jako hotový (`True`) nebo nehotový (`False`) z pohledu žáka.
Vrací `True`, pokud server změnu přijal.

### get_attachment

```py
async def get_attachment(self, id: str) -> tuple[str, bytes] | bool
```

Stáhne přílohu úkolu, vrací dvojici `(filename, filedata)`, při chybě `False`.
Používá stejný endpoint jako přílohy zpráv v Komens.

---

## Datové struktury

### Homework

```py linenums="1"
class Homework:
    id: str
    date_start: datetime | None   # zadáno
    date_end: datetime | None     # termín odevzdání
    content: str                  # text úkolu
    notice: str                   # poznámka
    finished: bool                # žák označil jako hotové
    done: bool                    # učitel označil jako splněné
    closed: bool                  # učitel úkol uzavřel
    electronic: bool              # elektronické odevzdání
    hour: int | None
    school_class: HomeworkEntity | None
    group: HomeworkEntity | None
    subject: HomeworkEntity | None
    teacher: HomeworkEntity | None
    attachments: list[HomeworkAttachment]

    def as_dict(self) -> dict[str, Any]: ...
```

!!! note "Tři příznaky stavu"
    `finished` je značka žáka, `done` a `closed` nastavuje učitel.
    Úkol, který učitel označil jako splněný, může mít stále `finished=False`.

`HomeworkEntity` má `id`, `abbrev` a `name` (třída, skupina, předmět, učitel).
`HomeworkAttachment` má `id`, `name`, `type` a `size`.

### HomeworkList

Seznam úkolů s pomocnými metodami.

| Metoda | Význam |
| --- | --- |
| `get_homework_by_id(id)` | úkol podle ID nebo `None` |
| `get_unfinished()` | úkoly bez `finished`, včetně těch, které učitel už označil jako splněné |
| `get_homeworks_by_subject(subject)` | úkoly podle ID nebo zkratky předmětu |
| `get_homeworks_by_date(from_date, to_date=None)` | úkoly s termínem v jednom dni nebo uzavřeném rozsahu |
| `json()` | seznam úkolů jako JSON (`as_dict()` každého úkolu) |

---

## Příklad

```py linenums="1" title="Nesplněné úkoly na příští týden"
from datetime import date, timedelta

from async_bakalari_api import Bakalari, Homeworks

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Homeworks(bakalari) as hw:
    homeworks = await hw.fetch_homeworks(to_date=date.today() + timedelta(days=7))
    print(f"K udělání podle serveru: {await hw.count_actual()}")

    for task in homeworks.get_unfinished():
        subject = task.subject.abbrev if task.subject else "?"
        due = task.date_end.date() if task.date_end else "bez termínu"
        print(f"{due}  {subject:<5} {task.content}")
        for att in task.attachments:
            print(f"      příloha: {att.name}")
```

Výstup `print(task)`:

```text
Úkol id: ABC123
předmět: Matematika
učitel: Nováková Jana
zadáno: 2026-12-10
odevzdat: 2026-12-17
text: Sbírka str. 42, cv. 1 až 5
hotovo: False
```
