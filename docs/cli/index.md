# CLI (příkazová řádka)

Balíček `async_bakalari_api` obsahuje i rozhraní pro příkazovou řádku.
Po [instalaci](../index.md#instalace) je dostupný příkaz `bakalari`.

Nápověda se vyvolá příkazem `bakalari -h`, nápověda k příkazu například `bakalari komens -h`.

```text
usage: bakalari [-h] [-N | -F jméno heslo | -Ff SOUBOR | -C]
                [-cf soubor s tokeny] [-a] [--auto_cache soubor s tokeny]
                [-r] [-nr] [-t Město] [-s ŠKOLA] [-sf SOUBOR.json]
                [-v]
                {schools,komens,marks,request,timetable,absence,events,user,substitutions,subjects,measures,final,payments,homeworks} ...

options:
  -h, --help            show this help message and exit
  -r, --recursive       Povolí rekurzivní (podřetězcové) vyhledávání (výchozí).
  -nr, --no-recursive   Zakáže rekurzivní vyhledávání (použije se pouze prefix).
  -t, --town Město      Omezí stahování a dotazy pouze na jedno město
  -s, --school ŠKOLA    Název školy nebo část názvu školy
  -sf, --schools_file SOUBOR.json
                        Načte seznam škol ze zadaného souboru (formát JSON)
  -v, --verbose         Zapne podrobné logování

Přihlášení (požadováno):
  -N, --no_login        Provede neautorizovaný přístup
  -F, --first_login jméno heslo
                        Provede přihlášení jménem a heslem.
  -Ff, --first_login_file SOUBOR
                        Přihlášení se jménem a heslem načtenými ze souboru JSON.
  -C, --credentials     Přihlášení pomocí tokenu. Vyžaduje parametr -cf
  -cf, --credentials_file soubor s tokeny
                        Jméno souboru, odkud se mají načíst tokeny.
  -a, --auto            Při úspěšném přihlášení jménem a heslem uloží tokeny a
                        název školy do konfiguračních souborů a později je
                        použije k automatickému přihlášení.
  --auto_cache soubor s tokeny
                        Použít automatické kešování tokenů do zadaného souboru.

Seznam příkazů:
    schools             Seznam škol
    komens              Komens
    marks               Známky (marks)
    request             Vlastní request
    timetable           Rozvrh (timetable)
    absence             Absence (absence)
    events              Akce (události školy)
    user                Informace o uživateli
    substitutions       Změny v rozvrhu
    subjects            Předměty a učitelé
    measures            Výchovná opatření
    final               Vysvědčení
    payments            Třídní fond
    homeworks           Domácí úkoly
```

## Jak začít

1. [Najděte školu](seznam_skol.md), případně si seznam škol uložte do souboru.
2. [Přihlaste se](tokeny.md) a nechte si uložit tokeny, nejjednodušší je přepínač `-a`.
3. Používejte příkazy, při přihlášení přes `-a` už stačí jen `bakalari -a <příkaz>`.

```shell
# první přihlášení, vytvoří config.json a credentials.json v aktuální složce
bakalari -a -F jmeno heslo -t Chomutov -s "Základní škola"

# další běhy
bakalari -a komens -u
bakalari -a marks --summary
bakalari -a timetable
bakalari -a homeworks -u
bakalari -a absence
bakalari -a events -u
```

!!! note ""
    Globální přepínače `-r` a `-nr` určují, zda se škola a město hledají podřetězcem (výchozí) nebo jen prefixem.

## Příkazy

| Příkaz | Popis | Stránka |
| --- | --- | --- |
| `schools` | seznam škol, bez přihlášení | [Seznam škol](seznam_skol.md) |
| `komens` | přijaté zprávy, nástěnka, přílohy | [Zprávy](komens.md) |
| `marks` | známky, souhrn, snapshot do JSON | [Známky](marks.md) |
| `timetable` | aktuální a stálý rozvrh | [Rozvrh](timetable.md) |
| `homeworks` | domácí úkoly, označení jako hotové, přílohy | [Úkoly](homeworks.md) |
| `absence` | souhrn absence a dny s absencí | [Absence](absence.md) |
| `events` | akce školy | [Akce](events.md) |
| `user` | informace o uživateli, přítomnost ve škole, token pro web | [Další příkazy](dalsi.md) |
| `substitutions` | změny v rozvrhu na 14 dní | [Další příkazy](dalsi.md) |
| `subjects` | předměty, kontakty na učitele, témata | [Další příkazy](dalsi.md) |
| `measures` | pochvaly a důtky | [Další příkazy](dalsi.md) |
| `final` | vysvědčení | [Další příkazy](dalsi.md) |
| `payments` | třídní fond | [Další příkazy](dalsi.md) |
| `request` | vlastní požadavek na libovolný endpoint | [Vlastní požadavek](request.md) |
