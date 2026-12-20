# Modul Measures

Modul `Measures` načítá výchovná opatření, tedy pochvaly a důtky, z endpointu `GET /api/3/marks/measures`.
Server vrací opatření za celou dobu studia.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída Measures

```py linenums="1" title="class Measures"
from async_bakalari_api import Bakalari, Measures

class Measures:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

### fetch

```py
async def fetch(self) -> MeasureList
```

Stáhne opatření a vrátí `MeasureList` seřazený od nejnovějšího, položky bez data na konci.
Poslední výsledek je v `get_last()`.
Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

### parse

```py
@staticmethod
def parse(data: dict[str, Any]) -> MeasureList
```

Texty server posílá s HTML entitami (`&#237;`), knihovna je dekóduje.

---

## Datové struktury

### Measure

```py linenums="1"
class Measure:
    school_year: str        # např. "2018/19"
    semester: str           # "1" nebo "2"
    type_label: str         # např. "důtka třídního učitele"
    date: date | None
    type_id: str            # např. "dTU", "pTU", "pŘŠ"
    text: str

    is_praise: bool
    def as_dict(self) -> dict[str, Any]: ...
```

!!! note "Jak se pozná pochvala"
    Dokumentace API typy nepopisuje.
    `is_praise` je `True`, když `type_id` začíná na `p` (pochvala třídního učitele `pTU`, ředitele školy `pŘŠ`).
    Pokud `type_id` chybí, rozhoduje slovo „pochval" v `type_label`.

### MeasureList

| Metoda | Význam |
| --- | --- |
| `by_school_year(year)` | opatření v daném školním roce |
| `praises()` | jen pochvaly |
| `reprimands()` | jen důtky a napomenutí |
| `latest(n=1)` | n nejnovějších opatření |
| `json()` | seznam opatření jako JSON |

---

## Příklad

```py linenums="1"
from async_bakalari_api import Bakalari, Measures

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Measures(bakalari) as measures:
    items = await measures.fetch()

print(f"pochval: {len(items.praises())}, důtek: {len(items.reprimands())}")
for measure in items.latest(3):
    print(measure.date, measure.type_label, measure.text)
```
