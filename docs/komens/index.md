# Modul Komens

Modul `Komens` načítá přijaté zprávy a nástěnku ze serveru školy.
Umí:

- stáhnout přijaté zprávy a zprávy z nástěnky,
- vrátit jen nepřečtené zprávy nebo jejich počet,
- vyhledat zprávu podle ID nebo data,
- označit zprávu jako přečtenou,
- stáhnout přílohu.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

## Třída Komens

```py linenums="1" title="class Komens"
from async_bakalari_api import Bakalari, Komens

class Komens:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

!!! notice ""
    Jediným parametrem je inicializovaná instance `Bakalari`.

    ```py linenums="1"
    from async_bakalari_api import Bakalari, Komens

    bakalari = Bakalari("https://server_skoly")
    bakalari.load_credentials("credentials.json")

    komens = Komens(bakalari)
    ```

## Načtení zpráv

```py
async def fetch_messages(self) -> Messages
async def fetch_noticeboard(self) -> Messages
```

- `fetch_messages()` smaže dosud uložené zprávy, stáhne přijaté zprávy a uloží je do `komens.messages`.
- `fetch_noticeboard()` udělá totéž pro nástěnku a uloží ji do `komens.noticeboard`.
- Obě metody vrací `Messages`, což je `list[MessageContainer]` s pomocnými metodami.

```py linenums="1" hl_lines="7 8" title="Načtení zpráv a nástěnky"
from async_bakalari_api import Bakalari, Komens

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

komens = Komens(bakalari)
messages = await komens.fetch_messages()
noticeboard = await komens.fetch_noticeboard()
```

## Nepřečtené zprávy

```py
async def get_unread_messages(self) -> list[MessageContainer]
async def count_unread_messages(self) -> int
```

- `get_unread_messages()` vrátí zprávy s `read=False`. Pokud zprávy ještě nejsou načtené, nejprve zavolá `fetch_messages()`.
- `count_unread_messages()` se ptá přímo serveru a nepotřebuje načtené zprávy.

## Jedna zpráva a označení jako přečtené

```py
async def message_get_single_message(self, id: str) -> MessageContainer | None
async def message_mark_read(self, id: str) -> None
```

- `message_get_single_message()` stáhne jednu zprávu podle ID, při chybě vrátí `None`.
- `message_mark_read()` označí zprávu na serveru jako přečtenou.

```py linenums="1"
for msg in await komens.get_unread_messages():
    print(msg.title)
    await komens.message_mark_read(msg.mid)
```

## MessageContainer

Každá zpráva je instance `MessageContainer`.

| Pole | Typ | Význam |
| --- | --- | --- |
| `mid` | `str` | ID zprávy |
| `title` | `str` | předmět zprávy |
| `text` | `str` | text zprávy, může obsahovat HTML |
| `sent` | `date` | datum odeslání |
| `sender` | `str` | jméno odesílatele |
| `read` | `bool` | zda je zpráva přečtená |
| `attachments` | `list[AttachmentsRegistry]` | přílohy, každá má `id` a `name` |

Metody: `isattachments()` vrací, zda má zpráva přílohy, `as_json()` vrací zprávu jako JSON (`bytes`), `str(msg)` čitelný výpis.

## Messages

`Messages` je seznam zpráv s pomocnými metodami, viz [čtení zpráv](cteni_zprav.md).

| Metoda | Význam |
| --- | --- |
| `count_messages()` | počet zpráv |
| `get_message_by_id(id)` | zpráva podle ID |
| `get_messages_by_date(date, to_date=None)` | zprávy z jednoho dne nebo uzavřeného rozsahu dní |
| `json()` | seznam zpráv jako JSON |
