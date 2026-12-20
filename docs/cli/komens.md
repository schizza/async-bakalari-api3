# Zprávy (komens)

```text
usage: bakalari komens [-h] [-u] [-sa] [-nb] [-l | -e ID_zprávy | -s SOUBOR]
                       [--attachment ID_přílohy]

options:
  -u, --unread          Vypíše nepřečtené zprávy
  -sa, --save_attachment
                        Uloží automaticky přílohy zpráv do souboru
  -nb, --noticeboard    Pracovat s nástěnkou místo běžných komens zpráv
  -l, --list            Vypíše přijaté zprávy (nebo nástěnku s parametrem --noticeboard)
  -e, --extend ID_zprávy
                        Vypíše podrobně zprávu s ID zprávy (z nástěnky při použití --noticeboard).
  -s, --save SOUBOR     Uloží zprávy do souboru
  --attachment ID_přílohy
                        Stáhne přílohu zprávy.
```

!!! danger "Přihlášení"
    Komens vyžaduje přihlášení ke škole, viz [přihlášení a tokeny](tokeny.md).
    Příklady níže používají `-a`, tedy uloženou konfiguraci.

=== "Výpis všech zpráv"
    ```shell
    bakalari -a komens -l
    ```

=== "Uložení zpráv do souboru"
    ```shell
    bakalari -a komens -s zpravy.json
    ```

=== "Nepřečtené zprávy"
    ```shell
    bakalari -a komens -u -l
    ```

=== "Uložení nepřečtených zpráv"
    ```shell
    bakalari -a komens -u -s zpravy.json
    ```

## Nástěnka

Přepínač `-nb` přepne všechny akce z přijatých zpráv na nástěnku.

```shell
bakalari -a komens -nb -l
bakalari -a komens -nb -e "ID zprávy"
```

## Jedna zpráva

```shell
bakalari -a komens -e "ID zprávy"
```

## Přílohy

Přílohy lze stáhnout jednotlivě podle `ID` přílohy nebo automaticky u všech vypsaných zpráv.

=== "Stažení přílohy"
    ```shell
    bakalari -a komens --attachment "ID přílohy"
    ```

=== "Automatické stažení příloh"
    ```shell
    bakalari -a komens -l -sa
    ```
