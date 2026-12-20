# Stažení seznamu škol

```shell
usage: bakalari schools [-h] (-l | -s Jméno souboru (formát JSON))

options:
  -h, --help            show this help message and exit
  -l, --list            Vypíše seznam všech škol. S parameter -t vypíše školy ze zvoleného města.
  -s Jméno souboru (formát JSON), --save Jméno souboru (formát JSON)
                        Uloží seznam škol do souboru.
```

!!! note ""
    K pouhému stažení seznamu škol nepotřebujeme přihlášení. Můžeme proto využít parametr `-N` pro neautorizované dotazy.

=== "Zobrazení kompletního seznamu"

    ```shell
    bakalari -N schools --list
    ```
=== "Stažení kompletního seznamu do souboru"

    ```shell
    bakalari -N schools -s seznam_skol.json
    ```

!!! note "Omezení na město"
    Pokud chcete výsledky hledání omezit pouze na určité město, pak lze použít parametr `-t`

```shell
bakalari -N -t Ostrava schools -l
```

!!! danger ""
    Hledání v seznamu škol je ve výchozím stavu podřetězcové. Znamená to tedy, že při zadání `-t Ostrava` se vyhledají všechna města, která obsahují `Ostrava`. Tedy i `Moravská Ostrava` nebo `Slezská Ostrava`.

    Stejně tak část názvu města, např. `Prostěj`, vyhledá `Prostějov`, ale i `Brodek u Prostějova`.
    Přepínač `-nr` omezí hledání jen na města, která zadaným textem začínají.

