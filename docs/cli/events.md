# Akce (events)

```text
usage: bakalari events [-h] [--my | --all | --public] [--from YYYY-MM-DD]
                       [-u | -s SOUBOR.json]

options:
  --my                  Akce, kterých se uživatel účastní (výchozí).
  --all                 Všechny akce, které uživatel vidí.
  --public              Veřejné akce školy.
  --from YYYY-MM-DD     Vrátí akce od tohoto data, jinak celý školní rok.
  -u, --upcoming        Vypíše jen akce, které ještě neskončily.
  -s, --save SOUBOR.json
                        Uloží akce do souboru (JSON).
```

Bez přepínačů vypíše akce uživatele za celý školní rok.

=== "Nadcházející akce"
    ```shell
    bakalari -a events -u
    ```

=== "Veřejné akce od data"
    ```shell
    bakalari -a events --public --from 2026-09-01
    ```

=== "Všechny akce"
    ```shell
    bakalari -a events --all
    ```

=== "Uložení do JSON"
    ```shell
    bakalari -a events -s akce.json
    ```

Ukázka výpisu jedné akce:

```text
Akce id: EXK
název: Exkurze Praha
typ: exkurze
kdy: 2026-09-10 08:00 - 2026-09-10 15:30
třídy: 7. A (celá třída)
učitelé: Hanáková Eva
popis: Sraz před školou.
```
