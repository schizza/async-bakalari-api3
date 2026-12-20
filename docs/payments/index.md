# Modul Payments

Modul `Payments` pracuje s třídním fondem z endpointů `GET /api/3/payments/classfund/*`.
Umí:

- vrátit zůstatek a útratu (`classfund/summary`),
- vrátit pohyby fondu seskupené po měsících, volitelně řazené nebo filtrované textem (`classfund`),
- vrátit platební údaje pro zaslání peněz do fondu (`classfund/paymentsinfo`).

!!! warning "Závisí na škole"
    Endpointy existují jen na školách, které používají modul Platby.
    Jinde vrací server chybu a knihovna vyhodí `Ex.BadRequestException`.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída Payments

```py linenums="1" title="class Payments"
from async_bakalari_api import Bakalari, Payments

class Payments:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

### fetch_summary

```py
async def fetch_summary(self) -> ClassFundSummary
```

Vrátí `ClassFundSummary` s poli `student_name_with_class`, `balance` a `spent`.
Poslední výsledek je v `get_last_summary()`.

### fetch_classfund

```py
async def fetch_classfund(
    self,
    sort: Literal["asc", "desc"] | None = None,
    search: str | None = None,
) -> ClassFund
```

- `sort`: `asc` od nejstarší platby, `desc` od nejnovější, jiná hodnota vyvolá `ValueError`.
- `search`: text pro vyhledání, prázdný řetězec vyvolá `ValueError` (server na něj odpovídá chybou 400).
- Poslední výsledek je v `get_last_classfund()`.

### fetch_payment_info

```py
async def fetch_payment_info(self) -> PaymentInfo
```

Vrátí bankovní účet, variabilní a specifický symbol, částku a zprávu pro příjemce.
Symboly jsou řetězce, aby se neztratily případné nuly na začátku.
Poslední výsledek je v `get_last_payment_info()`.

Všechny metody vyhodí `Ex.InvalidResponse`, pokud server nevrátí JSON objekt.

---

## Datové struktury

```py linenums="1"
class ClassFund:
    months: list[ClassFundMonth]

    total_income: float
    total_expense: float
    def items(self) -> list[ClassFundItem]: ...        # vše, od nejnovější
    def incomes(self) -> list[ClassFundItem]: ...
    def expenses(self) -> list[ClassFundItem]: ...
    def between(self, date_from, date_to=None) -> list[ClassFundItem]: ...
    def as_dict(self) -> dict[str, Any]: ...
    def format(self) -> str: ...

class ClassFundMonth:
    date: date | None            # první den měsíce
    monthly_balance: float
    items: list[ClassFundItem]
    label: str                   # "YYYY-MM"

class ClassFundItem:
    description: str
    amount: float                # příjem kladný, výdaj záporný
    date: date | None
    is_income: bool
    is_expense: bool
```

---

## Příklad

```py linenums="1"
from async_bakalari_api import Bakalari, Payments

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Payments(bakalari) as payments:
    summary = await payments.fetch_summary()
    fund = await payments.fetch_classfund(sort="desc")
    info = await payments.fetch_payment_info()

print(summary.format())
for item in fund.expenses()[:5]:
    print(item.date, item.description, item.amount)
print(info.format())
```
