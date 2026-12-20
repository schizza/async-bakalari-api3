# Rozvrh (timetable)

```text
usage: bakalari timetable [-h] [-p] [-d YYYY-MM-DD]
                          [--class ID | --group ID | --teacher ID | --room ID | --student ID]

options:
  -p, --permanent       Načte pevný (permanentní) rozvrh místo aktuálního.
  -d, --date YYYY-MM-DD
                        Datum týdne pro aktuální rozvrh ve formátu YYYY-MM-DD.
                        Pokud není zadáno, použije se dnešní datum.
  --class ID            ID třídy (classId) pro zobrazení rozvrhu.
  --group ID            ID skupiny (groupId) pro zobrazení rozvrhu.
  --teacher ID          ID učitele (teacherId) pro zobrazení rozvrhu.
  --room ID             ID místnosti (roomId) pro zobrazení rozvrhu.
  --student ID          ID studenta (studentId) pro zobrazení rozvrhu.
```

Bez přepínačů vypíše aktuální rozvrh na tento týden, včetně změn a suplování.

=== "Tento týden"
    ```shell
    bakalari -a timetable
    ```

=== "Příští týden"
    ```shell
    bakalari -a timetable -d 2026-12-28
    ```

=== "Stálý rozvrh"
    ```shell
    bakalari -a timetable -p
    ```

=== "Rozvrh třídy"
    ```shell
    bakalari -a timetable --class "ID třídy"
    ```

!!! note ""
    ID tříd, učitelů a místností vrací server v odpovědi rozvrhu, viz [modul Timetable](../timetable/index.md).
    Zda je filtr na jiné rozvrhy dostupný, záleží na právech účtu.
