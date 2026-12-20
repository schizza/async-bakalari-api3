# Modul FinalMarks

Modul `FinalMarks` načítá vysvědčení za celou dobu studia z endpointu `GET /api/3/marks/final`.
Každé pololetí je jeden `CertificateTerm` se známkami, seznamem předmětů, průměrem a absencí.

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída FinalMarks

```py linenums="1" title="class FinalMarks"
from async_bakalari_api import Bakalari, FinalMarks

class FinalMarks:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

### fetch

```py
async def fetch(self) -> CertificateTerms
```

Stáhne vysvědčení a vrátí `CertificateTerms` v pořadí, v jakém je server posílá (od nejstaršího).
Poslední výsledek je v `get_last()`.
Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

---

## Datové struktury

### CertificateTerm

```py linenums="1"
class CertificateTerm:
    school_year: str            # např. "2018/19"
    semester: str               # "1" nebo "2"
    semester_name: str
    grade: int | None
    grade_name: str
    year_in_school: int | None
    repeated: bool
    closed: bool
    achievement_text: str       # prospěl s vyznamenáním apod.
    marks_average: float | None
    absent_hours: int | None
    not_excused_hours: int | None
    certificate_date: datetime | None
    final_marks: list[FinalMark]
    subjects: list[FinalSubject]

    label: str                  # např. "2018/19, 1. pololetí"
    def subject(self, subject_id: str) -> FinalSubject | None: ...
    def subject_name(self, subject_id: str) -> str: ...
    def mark_for_subject(self, subject_id: str) -> FinalMark | None: ...
    def marks_with_subjects(self) -> list[tuple[FinalSubject | None, FinalMark]]: ...
    def as_dict(self) -> dict[str, Any]: ...
    def format(self) -> str: ...
```

`FinalMark` má `id`, `subject_id`, `mark_text`, `mark_date` a `edit_date`.
`FinalSubject` má `id`, `abbrev`, `name` a `label`.
Číselné hodnoty, které server neposlal, jsou `None`, ne nula.

### CertificateTerms

| Metoda | Význam |
| --- | --- |
| `latest()` | poslední vysvědčení nebo `None` |
| `by_school_year(year)` | vysvědčení daného školního roku |
| `school_years()` | seznam školních roků |
| `json()` | seznam vysvědčení jako JSON |

---

## Příklad

```py linenums="1" title="Poslední vysvědčení"
from async_bakalari_api import Bakalari, FinalMarks

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with FinalMarks(bakalari) as final:
    terms = await final.fetch()

latest = terms.latest()
if latest:
    print(latest.label, latest.achievement_text, latest.marks_average)
    for subject, mark in latest.marks_with_subjects():
        print(f"  {subject.name if subject else mark.subject_id:<30} {mark.mark_text}")
```
