# Čtení přijatých zpráv

Po stažení jsou zprávy v `komens.messages` (nástěnka v `komens.noticeboard`) jako `Messages`, tedy seznam `MessageContainer`.

## Počet zpráv

```py
komens.messages.count_messages()
```

!!! notice ""
    Vrací `int`, celkový počet načtených zpráv.

## Zprávy podle data nebo rozsahu dat

```py
def get_messages_by_date(self, date: datetime | date, to_date: datetime | date | None = None) -> list[MessageContainer]
```

Bez `to_date` vrátí zprávy z jednoho dne, s `to_date` z uzavřeného rozsahu.
Pokud je `to_date` před `date`, vyvolá `ValueError`.

=== "Den"
    ```py linenums="1" hl_lines="9"
    from datetime import date

    from async_bakalari_api import Bakalari, Komens

    bakalari = Bakalari("https://server_skoly")
    bakalari.load_credentials("credentials.json")

    komens = Komens(bakalari)
    await komens.fetch_messages()
    dnes = komens.messages.get_messages_by_date(date.today())
    for msg in dnes:
        print(msg, end="\n --- \n")
    ```

=== "Rozsah dní"
    ```py linenums="1" title="Zprávy za posledních 30 dní" hl_lines="9-12"
    from datetime import date, timedelta

    from async_bakalari_api import Bakalari, Komens

    bakalari = Bakalari("https://server_skoly")
    bakalari.load_credentials("credentials.json")

    komens = Komens(bakalari)
    await komens.fetch_messages()
    mesic = komens.messages.get_messages_by_date(
        date.today() - timedelta(days=30),
        to_date=date.today(),
    )
    for msg in mesic:
        print(msg.sent, msg.sender, msg.title)
    ```

## Zpráva podle ID

```py
def get_message_by_id(self, id: str) -> MessageContainer
```

=== "Python"
    ```py linenums="1"
    from async_bakalari_api import Bakalari, Komens

    bakalari = Bakalari("https://server_skoly")
    bakalari.load_credentials("credentials.json")

    komens = Komens(bakalari)
    await komens.fetch_messages()

    zprava = komens.messages.get_message_by_id("ID zprávy")
    print(zprava)
    ```

=== "CLI"
    ```shell
    # přihlášení tokeny ze souboru credentials.json, škola ze souboru skoly.json,
    # podrobný výpis zprávy s daným ID
    bakalari -C -cf credentials.json -sf skoly.json -s "škola" komens -e "ID zprávy"
    ```

## Uložení do JSON

```py
komens.messages.json()
```

Vrací seznam zpráv připravený pro serializaci, přílohy včetně `id` a `name`.
