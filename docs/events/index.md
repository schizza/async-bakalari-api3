# Modul Events

Modul `Events` načítá akce školy (události) z endpointů `GET /api/3/events`, `/api/3/events/my` a `/api/3/events/public`.
Umí:

- stáhnout všechny akce, jen akce uživatele nebo veřejné akce školy,
- omezit výpis od zadaného data,
- vyhledat akce podle dne, rozsahu dní nebo typu,
- vrátit jen nadcházející akce,
- vrátit data jako JSON nebo čitelný text.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída Events

```py linenums="1" title="class Events"
from async_bakalari_api import Bakalari, Events

class Events:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

!!! notice ""
    - Konstruktor přijímá pouze instanci `Bakalari`.
    - Třídu lze použít jako asynchronní context manager, který otevře a zavře HTTP session přes `Bakalari`.

```py linenums="1" title="Context manager"
from async_bakalari_api import Bakalari, Events

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Events(bakalari) as events:
    mine = await events.fetch_my()
    print(mine)
```

---

## Hlavní metody

### fetch

```py
async def fetch(
    self,
    scope: EventScope | str = EventScope.MY,
    from_date: datetime | date | None = None,
) -> EventList
```

- `scope`: `EventScope.ALL` (`"all"`), `EventScope.MY` (`"my"`) nebo `EventScope.PUBLIC` (`"public"`).
- `from_date`: první den, od kterého server akce vrátí. Bez něj vrátí celý školní rok.
- Vrací `EventList` seřazený podle začátku, akce bez času jsou na konci.
- Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

Zkratky pro jednotlivé seznamy:

```py
async def fetch_all(self, from_date=None) -> EventList
async def fetch_my(self, from_date=None) -> EventList
async def fetch_public(self, from_date=None) -> EventList
```

### get_last

```py
def get_last(self, scope: EventScope | str = EventScope.MY) -> EventList | None
```

Vrátí poslední načtený seznam daného rozsahu nebo `None`.

### parse

```py
@staticmethod
def parse(data: dict[str, Any]) -> EventList
```

Převede surovou odpověď endpointu na `EventList`.
Záznamy bez `Id` a časy bez platného začátku nebo konce se přeskočí s varováním v logu.

!!! warning "Konec školního roku"
    Zhruba v polovině letních prázdnin servery přestanou posílat akce minulého školního roku a vrací prázdný seznam.
    S parametrem `from_date` nastaveným na začátek minulého roku vrací `public` akce dál, `my` zůstává prázdné.

---

## Datové struktury

### Event

```py linenums="1"
class Event:
    id: str
    title: str
    description: str
    note: str
    times: list[EventTime]          # jednotlivé termíny, seřazené podle začátku
    event_type: EventEntity | None  # typ akce (např. exkurze, školní akce)
    classes: list[EventEntity]
    class_sets: list[EventEntity]
    teachers: list[EventEntity]
    teacher_sets: list[EventEntity]
    rooms: list[EventEntity]
    room_sets: list[EventEntity]
    students: list[EventEntity]
    date_changed: datetime | None

    start: datetime | None          # začátek prvního termínu
    end: datetime | None            # konec posledního termínu
    whole_day: bool                 # všechny termíny jsou celodenní
    type_name: str                  # název typu nebo prázdný řetězec

    def occurs_on(self, day: date | datetime) -> bool: ...
    def is_upcoming(self, now: datetime | None = None) -> bool: ...
    def as_dict(self) -> dict[str, Any]: ...
```

- `is_upcoming()` vrací `True`, dokud akce neskončila. Naivní `now` se porovnává v časové zóně akce.
- `as_dict()` vrací JSON-serializovatelný slovník, časy jako ISO řetězce a navíc odvozené `start`, `end` a `whole_day`.

### EventTime

Jeden termín akce.

```py linenums="1"
class EventTime:
    start: datetime
    end: datetime
    whole_day: bool

    days: list[date]                # kalendářní dny, které termín pokrývá
    def occurs_on(self, day: date | datetime) -> bool: ...
```

Celodenní akce mají časy tak, jak je poslal server, zpravidla od půlnoci do 23:59.

### EventEntity

Třída, učitel, místnost, žák nebo typ akce.

```py linenums="1"
class EventEntity:
    id: str
    abbrev: str
    name: str

    label: str                      # name, jinak abbrev, jinak id
```

### EventList

Seznam akcí s pomocnými metodami.

| Metoda | Význam |
| --- | --- |
| `get_by_id(id)` | akce podle ID nebo `None` |
| `on_date(day)` | akce, které zasahují do daného dne |
| `between(from_date, to_date=None)` | akce s termínem v uzavřeném rozsahu dní, `ValueError` při obráceném rozsahu |
| `upcoming(now=None)` | akce, které ještě neskončily |
| `by_type(event_type)` | akce podle ID, zkratky nebo názvu typu |
| `json()` | seznam akcí jako JSON |

---

## Příklad

```py linenums="1" title="Nadcházející akce dítěte"
from datetime import date, timedelta

from async_bakalari_api import Bakalari, Events

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Events(bakalari) as events:
    mine = await events.fetch_my(from_date=date.today())

for event in mine.upcoming():
    when = event.start.date() if event.whole_day else event.start
    print(f"{when}  {event.title} ({event.type_name})")
    for room in event.rooms:
        print(f"      místnost: {room.label}")

print("Tento týden:", [e.title for e in mine.between(date.today(), date.today() + timedelta(days=7))])
print("Exkurze:", [e.title for e in mine.by_type("exkurze")])
```

Výstup `print(event)`:

```text
Akce id: EXK
název: Exkurze Praha
typ: exkurze
kdy: 2026-09-10 08:00 - 2026-09-10 15:30
třídy: 7. A (celá třída)
učitelé: Hanáková Eva
popis: Sraz před školou.
poznámka: Vezměte si svačinu.
```
