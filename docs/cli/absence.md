# Absence (absence)

```text
usage: bakalari absence [-h] [-d | -s SOUBOR.json]

options:
  -d, --days            Vypíše dny s absencí místo souhrnu.
  -s, --save SOUBOR.json
                        Uloží absenci do souboru (JSON).
```

Bez přepínače vypíše souhrn: počty hodin za školní rok, celkové procento zameškaných hodin s hranicí školy a tabulku po předmětech.
Rozpis po předmětech a procento jsou dostupné jen tehdy, když ho škola poskytuje (oprávnění `ShowAbsencePercentage`).

=== "Souhrn"
    ```shell
    bakalari -a absence
    ```

=== "Dny s absencí"
    ```shell
    bakalari -a absence -d
    ```

=== "Uložení do JSON"
    ```shell
    bakalari -a absence -s absence.json
    ```

Ukázka souhrnu:

```text
omluvené: 7  neomluvené: 1  nerozhodnuté: 1  pozdní příchody: 1  brzké odchody: 2  školní akce: 3  distanční: 4
zameškáno: 8/40 hodin, 20.0% (hranice 18%)

  Český jazyk a literatura    3/18     16.7%
  Matematika                  5/22     22.7%
```
