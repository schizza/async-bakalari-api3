# Přihlášení jménem a heslem

```py
async def first_login(self, username: str, password: str) -> Credentials
async def refresh_access_token(self) -> Credentials
```

!!! danger "Výjimky"
    - `first_login` vyvolá `Ex.InvalidLogin` při neplatných přihlašovacích údajích.
    - `refresh_access_token` vyvolá `Ex.RefreshTokenExpired`, pokud refresh token chybí, expiroval nebo je neplatný.

Metoda `first_login` získá nový `access_token` a `refresh_token` ze jména a hesla.
Volá se při prvním použití a potom vždy, když už refresh token nejde obnovit.

Výsledné `Credentials` se uloží do `Bakalari.credentials` a zároveň se vrátí, pokud si je chcete uložit například do databáze.
Heslo si knihovna nikde neukládá.

```py linenums="1"
from async_bakalari_api import Bakalari

bakalari = Bakalari("https://server_skoly", auto_cache_credentials=True, cache_filename="credentials.json")

async with bakalari:
    if not bakalari.credentials.access_token:
        creds = await bakalari.first_login("jmeno", "heslo")
        print(creds.user_id)
```

!!! notice "Automatická obnova tokenů"
    - Autorizovaný požadavek s expirovaným access tokenem spustí obnovu přes `refresh_access_token()` a požadavek se jednou zopakuje.
    - Obnova je chráněná zámkem, takže souběžné požadavky obnoví token jen jednou.
    - Pokud refresh token neplatí, obnova skončí výjimkou `Ex.RefreshTokenExpired` a je nutné znovu zavolat `first_login()`.
    - Se zapnutým `auto_cache_credentials` se nové tokeny po přihlášení i po každé obnově uloží do `cache_filename`.
