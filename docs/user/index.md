# Modul User

Modul `User` načítá informace o přihlášeném uživateli z endpointu `GET /api/3/user` a několik drobných služeb kolem účtu.
Umí:

- vrátit jméno, typ účtu, třídu, školu a ročník,
- vrátit seznam povolených modulů a práv, podle kterého poznáte, co škola zpřístupňuje,
- zjistit, zda je žák právě ve škole (`GET /api/3/user/student-at-school`),
- získat jednorázový token pro přihlášení do webu Bakalářů (`GET /api/3/logintoken`),
- vypsat moduly webu školy (`GET /api/3/webmodule`).

Modul provádí autorizované dotazy, takže potřebuje platné [tokeny](../bakalari/credentials.md), případně [první přihlášení](../bakalari/first_login.md).

Modul je dostupný od verze `0.13.0`.

---

## Třída User

```py linenums="1" title="class User"
from async_bakalari_api import Bakalari, User

class User:
    def __init__(self, bakalari: Bakalari) -> None: ...
```

!!! notice ""
    - Konstruktor přijímá pouze instanci `Bakalari`.
    - Třídu lze použít jako asynchronní context manager, který otevře a zavře HTTP session přes `Bakalari`.

## Hlavní metody

### fetch

```py
async def fetch(self) -> UserInfo
```

Stáhne informace o uživateli a vrátí `UserInfo`.
Poslední výsledek je v `get_last()`.
Pokud server nevrátí JSON objekt, vyhodí `Ex.InvalidResponse`.

### student_at_school

```py
async def student_at_school(self) -> bool
```

Vrátí `True`, pokud je žák podle přístupového systému školy právě ve škole.

!!! warning "Vyžaduje modul Přístupový systém"
    Endpoint funguje jen na školách s modulem `AccessSystem` a právem `CanShowStudentPresentAtSchool`.
    Dostupnost ověříte přes `info.has_right("AccessSystem", "CanShowStudentPresentAtSchool")`.
    Server musí vrátit `true` nebo `false`, jiná odpověď vyvolá `Ex.InvalidResponse`.

### login_token

```py
async def login_token(self) -> str
```

Vrátí jednorázový token, kterým lze uživatele přihlásit do webového rozhraní Bakalářů bez hesla.
Hodí se pro odkaz „otevřít v Bakalářích" z vlastní aplikace.

### web_modules

```py
async def web_modules(self) -> WebModules
```

Vrátí moduly webu školy (`WebModules.modules`, každý má `icon_id`, `url`, `name`, `submenu`) a odkaz na nástěnku (`WebModules.dashboard`).

### parse

```py
@staticmethod
def parse(data: dict[str, Any]) -> UserInfo
@staticmethod
def parse_web_modules(data: dict[str, Any]) -> WebModules
```

Statické metody pro převod surové odpovědi.

---

## Datové struktury

### UserInfo

```py linenums="1"
class UserInfo:
    user_uid: str
    campaign_category_code: str
    school_class: UserClass | None      # id, abbrev, name, label
    full_name: str
    school_organization_name: str
    school_type: str | None
    user_type: str                      # např. "parents", "student"
    user_type_text: str                 # např. "rodič"
    study_year: int | None
    enabled_modules: list[EnabledModule]

    modules: dict[str, list[str]]       # modul -> práva
    def has_module(self, name: str) -> bool: ...
    def has_right(self, module: str, right: str) -> bool: ...
    def as_dict(self) -> dict[str, Any]: ...
```

`EnabledModule` má `module` (název, například `Komens`, `Absence`, `Events`, `Marks`, `Timetable`, `Homeworks`, `AccessSystem`) a `rights` (seznam práv, například `ShowAbsencePercentage`).
Porovnání v `has_module()` a `has_right()` nerozlišuje velikost písmen.

---

## Příklad

```py linenums="1" title="Co škola zpřístupňuje"
from async_bakalari_api import Bakalari, User

bakalari = Bakalari("https://server_skoly")
bakalari.load_credentials("credentials.json")

async with User(bakalari) as user:
    info = await user.fetch()
    print(info.full_name, info.user_type_text)
    for module in info.enabled_modules:
        print(f"{module.module}: {', '.join(module.rights)}")

    if info.has_right("AccessSystem", "CanShowStudentPresentAtSchool"):
        print("Ve škole:", await user.student_at_school())
```
