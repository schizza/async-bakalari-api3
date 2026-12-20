# Modul Bakalari

Základní třída `Bakalari` se stará o komunikaci se serverem školy.
Drží [`Credentials`](credentials.md), provádí [první přihlášení](first_login.md), obnovuje tokeny a umí stáhnout [seznam škol](seznam_skol.md), ke kterým se lze připojit.
Všechny ostatní moduly (Komens, Marks, Timetable, Homeworks, Absence, Events) dostávají její instanci v konstruktoru.

## Třída Bakalari

```py linenums="1" title="class Bakalari"
class Bakalari(
    server: str | None = None,
    credentials: Credentials | None = None,
    auto_cache_credentials: bool = False,
    cache_filename: str | None = None,
    session: aiohttp.ClientSession | None = None,
    school_concurrency: int = 10,
)
```

!!! notice "Argumenty"
    * `server`: adresa serveru školy, se kterou chceme komunikovat
    * `credentials`: volitelné předání hotových přihlašovacích údajů, jinak se vytvoří prázdné `Credentials`
    * `auto_cache_credentials`: zapne automatické ukládání `access_token` a `refresh_token` do souboru a jejich načtení při dalším běhu
    * `cache_filename`: název souboru pro ukládání tokenů, povinný při zapnutém `auto_cache_credentials`
    * `session`: volitelná existující `aiohttp.ClientSession`, jinak si klient spravuje vlastní
    * `school_concurrency`: maximální počet souběžných dotazů na města při sestavování seznamu škol

!!! danger "Výjimka"
    Konstruktor vyvolá `Ex.CacheError`, pokud je zapnuté `auto_cache_credentials` a chybí `cache_filename`.

!!! note "Credentials jsou jen pro čtení"
    Vlastnost `Bakalari.credentials` nelze přiřadit přímo (vyvolá `AttributeError`).
    Tokeny se mění metodami `first_login()`, `refresh_access_token()` a `load_credentials()`.
    Se zapnutým `auto_cache_credentials` se `Credentials` při inicializaci načtou ze souboru a po každé obnově tokenů se do něj uloží.

### Inicializace

Bez `server` lze jen stahovat seznam škol nebo posílat neautorizované požadavky.

!!! example "Inicializace třídy Bakalari"
    === "s ukládáním tokenů"
        ```py linenums="1"
        from async_bakalari_api import Bakalari

        bakalari = Bakalari(
            "https://server_skoly",
            auto_cache_credentials=True,
            cache_filename="credentials.json",
        )
        ```

    === "bez ukládání"
        ```py linenums="1"
        from async_bakalari_api import Bakalari

        bakalari = Bakalari("https://server_skoly")
        bakalari.load_credentials("credentials.json")
        ```

    === "s hotovými Credentials"
        ```py linenums="1"
        from async_bakalari_api import Bakalari, Credentials

        creds = Credentials(access_token="...", refresh_token="...", user_id="...", username="...")
        bakalari = Bakalari("https://server_skoly", credentials=creds)
        ```

### Context manager a zavření session

`Bakalari` je asynchronní context manager.
Při vstupu otevře HTTP session a při výstupu ji zavře.

```py linenums="1"
async with Bakalari("https://server_skoly") as bakalari:
    ...
```

Pokud context manager nepoužijete, zavolejte na konci `await bakalari.close()`.

### Vlastnosti

| Vlastnost | Význam |
| --- | --- |
| `server` | adresa serveru školy |
| `credentials` | aktuální [`Credentials`](credentials.md), jen pro čtení |
| `auto_cache_credentials` | zda je zapnuté ukládání tokenů |
| `cache_filename` | soubor pro ukládání tokenů |
| `schools` | poslední stažený [seznam škol](schools.md) |

---

## Autorizované požadavky

```py
async def send_auth_request(self, request_endpoint: EndPoint, extend: str | None = None, **kwargs) -> Any
```

- `request_endpoint`: cílový endpoint z `async_bakalari_api.const.EndPoint`, HTTP metoda se odvozuje z jeho definice (`get`, `post`, `put`).
- `extend`: volitelný přílepek na konec URL, například `"/{id}"` pro stažení přílohy.
- `**kwargs`: argumenty pro HTTP požadavek (`params=...`, `data=...`, `json=...`).

Chování:

- Hlavička `Authorization: Bearer <access_token>` se nastaví automaticky.
- Při neplatném nebo expirovaném access tokenu proběhne obnova přes `refresh_access_token()` a požadavek se jednou zopakuje.
- Návratová hodnota je surová odpověď serveru, běžně JSON (`dict` nebo `list`), u binárních souborů dvojice `(filename, filedata)`.

Výjimky: `Ex.TokenMissing`, `Ex.AccessTokenExpired`, `Ex.InvalidToken`, `Ex.RefreshTokenExpired`, `Ex.BadRequestException`.

```py linenums="1" title="Volání endpointu, který knihovna zatím nemá v modulu"
from async_bakalari_api.const import EndPoint

data = await bakalari.send_auth_request(EndPoint.MARKS)
```

## Neautorizované požadavky

```py
async def send_unauth_request(self, request: EndPoint, headers: dict[str, str] | None = None, **kwargs) -> Any
```

- Nepřidává hlavičku `Authorization`.
- Používá se pro přihlášení a veřejné služby Bakalářů.
- Výjimky: `Ex.InvalidLogin` při špatných přihlašovacích údajích, `Ex.BadRequestException` u ostatních chyb HTTP.

## Přihlášení a tokeny

```py
async def first_login(self, username: str, password: str) -> Credentials
async def refresh_access_token(self) -> Credentials
def save_credentials(self, filename: str | None = None) -> bool
def load_credentials(self, filename: str) -> Credentials | bool
```

Podrobnosti jsou na stránkách [první přihlášení](first_login.md) a [Credentials](credentials.md).

## Seznam škol

```py
async def schools_list(self, town: str | None = None, recursive: bool = True) -> Schools | None
```

- `town`: volitelný filtr na název města.
- `recursive`: `True` vybere města, která řetězec `town` obsahují kdekoliv v názvu, `False` jen města, která na něj začínají.
- Při úspěchu vrací `Schools` a zároveň ho uloží do `bakalari.schools`, při chybě vrací `None`.

Seznam je dlouhý (tisíce škol ve více než tisíci městech), proto ho omezte na město a výsledek si uložte.
Podrobnosti jsou na stránce [seznam škol](seznam_skol.md) a [třída Schools](schools.md).

```py linenums="1"
from async_bakalari_api import Bakalari

bakalari = Bakalari()

schools = await bakalari.schools_list(town="Praha", recursive=False)   # města začínající na Praha
schools = await bakalari.schools_list(town="Brno")                     # Brno kdekoliv v názvu města
if schools:
    await schools.save_to_file("skoly.json")
```
