# Credentials

Tokeny spolu s `username` a `user_id` drží neměnná datová třída `Credentials` z `async_bakalari_api.datastructure`.
Je dostupná i přímo z balíčku: `from async_bakalari_api import Credentials`.

!!! warning ""
    Heslo se do souboru s tokeny neukládá a není dostupné ani v `credentials`.

```py linenums="1"
@dataclass(frozen=True)
class Credentials:
    username: str | None = None
    access_token: str | None = None
    refresh_token: str | None = None
    user_id: str | None = None

    @classmethod
    def create(cls, data: dict[str, Any]) -> Credentials: ...
    @classmethod
    def create_from_json(cls, data: dict[str, Any]) -> Credentials: ...
```

Aktuální hodnoty čtete z instance `Bakalari`.

```py linenums="1"
username = bakalari.credentials.username
access_token = bakalari.credentials.access_token
refresh_token = bakalari.credentials.refresh_token
user_id = bakalari.credentials.user_id
```

Hodnoty jsou jen pro čtení.
Nové údaje předáte při vytvoření instance `Bakalari` parametrem `credentials`, nebo je získáte metodami `first_login()` a `load_credentials()`.

## Vytvoření z dat

`create()` očekává tvar odpovědi serveru (klíč `bak:UserId`), `create_from_json()` tvar, ve kterém knihovna tokeny ukládá do souboru.

=== "create()"
    ```py linenums="1"
    from async_bakalari_api import Bakalari, Credentials

    payload = {
        "bak:UserId": "user_id",
        "access_token": "access_token",
        "refresh_token": "refresh_token",
        "username": "username",
    }

    creds = Credentials.create(payload)
    bakalari = Bakalari(server="https://server_skoly", credentials=creds)
    ```

=== "create_from_json()"
    ```py linenums="1"
    from async_bakalari_api import Bakalari, Credentials

    data = {
        "user_id": "user_id",
        "access_token": "access_token",
        "refresh_token": "refresh_token",
        "username": "username",
    }

    creds = Credentials.create_from_json(data)
    bakalari = Bakalari(server="https://server_skoly", credentials=creds)
    ```

## Uložení a načtení ze souboru

```py
def save_credentials(self, filename: str | None = None) -> bool
def load_credentials(self, filename: str) -> Credentials | bool
```

- `save_credentials()` uloží aktuální tokeny jako JSON, bez argumentu do `cache_filename`.
- `load_credentials()` načte tokeny ze souboru, uloží je do `Bakalari.credentials` a vrátí je.

!!! danger ""
    Při neúspěchu obě metody vrací `False` a zalogují chybu.
    `load_credentials()` navíc nastaví prázdné `Credentials`.

```py linenums="1"
from async_bakalari_api import Bakalari, Schools

schools = await Schools().load_from_file("skoly.json")
bakalari = Bakalari(
    server=schools.get_url("část názvu školy"),
    auto_cache_credentials=True,
    cache_filename="credentials.json",
)
# se zapnutým auto_cache_credentials se tokeny načetly už v konstruktoru,
# jinak je načtěte ručně:
bakalari.load_credentials("credentials.json")

# teď už lze posílat autorizované požadavky
```
