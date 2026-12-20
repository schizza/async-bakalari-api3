# Stažení přílohy

Zprávy mohou obsahovat přílohy, každá má své `id` a `name`.
Přílohu stáhne metoda `get_attachment()`.

```py
async def get_attachment(self, id: str) -> tuple[str, bytes] | bool
```

!!! notice ""
    Vrací dvojici `(filename, filedata)`.

!!! danger ""
    Při chybě (neplatné ID, síťová chyba) vrací `False` a chybu zaloguje.
    Při expirovaném access tokenu se nejprve provede automatická obnova a požadavek se zopakuje.

=== "Python"
    ```py linenums="1" title="Uložení všech příloh nepřečtených zpráv"
    from async_bakalari_api import Bakalari, Komens

    bakalari = Bakalari("https://server_skoly")
    bakalari.load_credentials("credentials.json")
    komens = Komens(bakalari)

    for msg in await komens.get_unread_messages():
        for att in msg.attachments:
            result = await komens.get_attachment(att.id)
            if not result:
                continue
            filename, filedata = result
            with open(filename, "wb") as fi:
                fi.write(filedata)
    ```

=== "CLI"
    ```shell
    # jedna příloha podle ID
    bakalari -a komens --attachment "ID přílohy"

    # při výpisu zpráv rovnou uložit všechny přílohy
    bakalari -a komens -l -sa
    ```

!!! tip "Přílohy úkolů"
    Stejný endpoint vrací i přílohy domácích úkolů, viz [Homeworks](../homeworks/index.md#get_attachment).
