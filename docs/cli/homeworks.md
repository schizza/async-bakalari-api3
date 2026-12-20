# Domácí úkoly (homeworks)

```text
usage: bakalari homeworks [-h] [-c | -s SOUBOR.json | --mark-done ID_úkolu |
                          --mark-undone ID_úkolu | --attachment ID_přílohy]
                          [--from YYYY-MM-DD] [--to YYYY-MM-DD] [-u]

options:
  -c, --count           Vypíše počet úkolů, které jsou podle serveru ještě k udělání.
  -s, --save SOUBOR.json
                        Uloží úkoly do souboru (JSON).
  --mark-done ID_úkolu  Označí úkol jako hotový.
  --mark-undone ID_úkolu
                        Označí úkol jako nehotový.
  --attachment ID_přílohy
                        Stáhne přílohu úkolu.
  --from YYYY-MM-DD     Pouze úkoly zadané nebo s termínem odevzdání od tohoto data.
  --to YYYY-MM-DD       Pouze úkoly zadané nebo s termínem odevzdání do tohoto data.
  -u, --unfinished      Pouze úkoly, které nejsou označené jako hotové.
```

Bez přepínačů vypíše úkoly z období, které server používá jako výchozí (14 dní zpět a 1 den dopředu).

=== "Nesplněné úkoly"
    ```shell
    bakalari -a homeworks -u
    ```

=== "Úkoly v období"
    ```shell
    bakalari -a homeworks --from 2026-09-01 --to 2026-12-31
    ```

=== "Počet k udělání"
    ```shell
    bakalari -a homeworks -c
    ```

=== "Uložení do JSON"
    ```shell
    bakalari -a homeworks -s ukoly.json
    ```

## Označení úkolu

```shell
bakalari -a homeworks --mark-done "ID úkolu"
bakalari -a homeworks --mark-undone "ID úkolu"
```

## Příloha

```shell
bakalari -a homeworks --attachment "ID přílohy"
```

ID úkolů a příloh jsou ve výpisu úkolů.
