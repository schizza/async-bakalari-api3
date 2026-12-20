# Další příkazy

Příkazy přidané ve verzi 0.13.0.
Všechny vyžadují přihlášení, příklady používají uloženou konfiguraci `-a`.

## Uživatel (user)

```text
usage: bakalari user [-h] [--at-school | --login-token | --web-modules | -s SOUBOR.json]

options:
  --at-school           Vypíše, zda je žák právě ve škole (vyžaduje modul Přístupový systém).
  --login-token         Vypíše jednorázový token pro přihlášení do webu Bakalářů.
  --web-modules         Vypíše moduly webu školy.
  -s, --save SOUBOR.json
                        Uloží informace o uživateli do souboru (JSON).
```

Bez přepínače vypíše jméno, typ účtu, třídu, školu a povolené moduly s právy.

```shell
bakalari -a user
bakalari -a user --at-school
```

## Změny v rozvrhu (substitutions)

```text
usage: bakalari substitutions [-h] [--from YYYY-MM-DD] [-s SOUBOR.json]

options:
  --from YYYY-MM-DD     Změny na 14 dní od tohoto data, jinak od pondělí tohoto týdne.
  -s, --save SOUBOR.json
                        Uloží změny do souboru (JSON).
```

```shell
bakalari -a substitutions
bakalari -a substitutions --from 2026-12-22
```

## Předměty (subjects)

```text
usage: bakalari subjects [-h] [--themes ID_předmětu] [-s SOUBOR.json]

options:
  --themes ID_předmětu  Vypíše probraná témata v předmětu místo seznamu předmětů.
  -s, --save SOUBOR.json
                        Uloží předměty (nebo témata) do souboru (JSON).
```

```shell
bakalari -a subjects
bakalari -a subjects --themes "ID předmětu"
```

## Výchovná opatření (measures)

```text
usage: bakalari measures [-h] [-s SOUBOR.json]
```

```shell
bakalari -a measures
```

## Vysvědčení (final)

```text
usage: bakalari final [-h] [-l | -s SOUBOR.json]

options:
  -l, --latest          Vypíše jen poslední vysvědčení.
  -s, --save SOUBOR.json
                        Uloží vysvědčení do souboru (JSON).
```

```shell
bakalari -a final -l
```

## Třídní fond (payments)

```text
usage: bakalari payments [-h] [--summary | --info | -s SOUBOR.json]
                         [--sort {asc,desc}] [--search TEXT]

options:
  --summary             Vypíše zůstatek třídního fondu.
  --info                Vypíše platební údaje pro zaslání peněz do fondu.
  -s, --save SOUBOR.json
                        Uloží seznam plateb do souboru (JSON).
  --sort {asc,desc}     Řazení plateb podle data.
  --search TEXT         Vyhledá platby podle textu.
```

Bez přepínače vypíše pohyby fondu po měsících.

```shell
bakalari -a payments --summary
bakalari -a payments --sort desc --search kino
bakalari -a payments --info
```

!!! note ""
    Třídní fond funguje jen na školách s modulem Platby.
