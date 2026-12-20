# Známky (marks)

```text
usage: bakalari marks [-h] (-l | -s SOUBOR.json | --summary)
                      [--from YYYY-MM-DD] [--to YYYY-MM-DD]
                      [--subject SUBJECT_ID] [--subjects] [-n] [-u]

options:
  -l, --list            Vypíše známky (volitelně filtrování dle data/předmětu).
  -s, --save SOUBOR.json
                        Uloží snapshot známek do souboru (JSON).
  --summary             Vypíše souhrn známek (průměry, počty).
  --from YYYY-MM-DD     Začátek intervalu (včetně) ve formátu YYYY-MM-DD.
  --to YYYY-MM-DD       Konec intervalu (včetně) ve formátu YYYY-MM-DD.
  --subject SUBJECT_ID  Filtrování podle ID předmětu.
  --subjects            Vypíše seznam předmětů (ID, zkratka, název) pro filtrování.
  -n, --new             Pouze nové známky.
  -u, --unconfirmed     Pouze nepotvrzené známky.
```

Jedna z voleb `-l`, `-s` nebo `--summary` je povinná.

=== "Všechny známky"
    ```shell
    bakalari -a marks -l
    ```

=== "Souhrn"
    ```shell
    bakalari -a marks --summary
    ```

=== "Známky od data"
    ```shell
    bakalari -a marks -l --from 2026-09-01 --to 2026-12-31
    ```

=== "Jen nové známky"
    ```shell
    bakalari -a marks -l -n
    ```

=== "Nepodepsané známky"
    ```shell
    bakalari -a marks -l -u
    ```

=== "Snapshot do JSON"
    ```shell
    bakalari -a marks -s znamky.json
    ```

## Filtr podle předmětu

Nejprve zjistěte ID předmětu, potom filtrujte.

```shell
bakalari -a marks -l --subjects
bakalari -a marks -l --subject "ID předmětu"
```

!!! note "Podepsání známek"
    CLI známky nepodepisuje.
    Podpis je nevratná akce, v knihovně ji provádí `Marks.async_sign_marks()`, viz [modul Marks](../marks/index.md#nepodepsane-znamky-a-podepsani).
