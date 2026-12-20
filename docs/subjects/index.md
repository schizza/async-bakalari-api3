# Modul Subjects

Modul `Subjects` načítá předměty žáka s kontakty na učitele (`GET /api/3/subjects`) a probraná témata v předmětu (`GET /api/3/subjects/themes/{id}`).

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída Subjects

```py linenums="1" title="class Subjects"
from async_bakalari_api import Bakalari, Subjects

class Subjects:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

### fetch

```py
async def fetch(self) -> SubjectList
```

Stáhne předměty a vrátí `SubjectList`.
Poslední výsledek je v `get_last()`.
Předměty bez `SubjectID` se přeskočí s varováním v logu, učitel se připojí jen tehdy, když má ID.

### fetch_themes

```py
async def fetch_themes(self, subject_id: str) -> SubjectThemes
```

Stáhne probraná témata v předmětu za celý školní rok.
ID předmětu se v URL kóduje, takže je v pořádku i ID s mezerou.
Poslední výsledek pro dané ID je v `get_last_themes(subject_id)`.

Obě metody vyhodí `Ex.InvalidResponse`, pokud server nevrátí JSON objekt.

---

## Datové struktury

### Subject a Teacher

```py linenums="1"
class Subject:
    id: str
    name: str
    abbrev: str
    teacher: Teacher | None

class Teacher:
    id: str
    name: str
    abbrev: str
    email: str
    web: str
    school_phone: str
    home_phone: str
    mobile_phone: str

    label: str          # name, jinak abbrev, jinak id
    phones: list[str]   # neprázdná čísla v pořadí škola, mobil, domů
```

Chybějící hodnoty jsou prázdné řetězce.

### SubjectList

| Metoda | Význam |
| --- | --- |
| `get_by_id(id)` | předmět podle ID |
| `get_by_abbrev(abbrev)` | předmět podle zkratky, bez ohledu na velikost písmen |
| `json()` | seznam předmětů jako JSON |

### SubjectThemes a Theme

```py linenums="1"
class SubjectThemes:
    subject: SubjectEntity | None   # id, abbrev, name
    themes: ThemeList

class Theme:
    date: date
    theme: str
    note: str
    hour_caption: str               # např. "1. hod"
    lesson_label: str               # pořadové číslo hodiny v roce
```

`ThemeList` má `on_date(day)`, `between(from_date, to_date=None)` a `json()`, témata jsou seřazená od nejstaršího.

---

## Příklad

```py linenums="1" title="Kontakt na učitele a poslední probraná témata"
from async_bakalari_api import Bakalari, Subjects

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with Subjects(bakalari) as subjects:
    subject_list = await subjects.fetch()
    math = subject_list.get_by_abbrev("M")
    if math and math.teacher:
        print(math.teacher.name, math.teacher.email, ", ".join(math.teacher.phones))

    if math:
        themes = await subjects.fetch_themes(math.id)
        for theme in themes.themes[-5:]:
            print(theme.date, theme.hour_caption, theme.theme)
```
