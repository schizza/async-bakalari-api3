# Vlastní požadavek (request)

Příkaz `request` pošle autorizovaný požadavek na libovolný endpoint a vypíše odpověď.
Hodí se pro endpointy, které knihovna zatím nemá v modulech.

```text
usage: bakalari request [-h] [-X {GET,POST,PUT,get,post,put}] [-d REQ_DATA | --json REQ_JSON]
                        ENDPOINT

positional arguments:
  ENDPOINT              Absolutní URL nebo relativní cesta (doplní se server).

options:
  -X, --method {GET,POST,PUT,get,post,put}
                        HTTP metoda (GET, POST, PUT).
  -d, --data REQ_DATA   Tělo požadavku jako prostý řetězec (odesláno jako data).
  --json REQ_JSON       Tělo požadavku jako JSON řetězec.
```

=== "Informace o uživateli"
    ```shell
    bakalari -a request /api/3/user
    ```

=== "Změny v rozvrhu"
    ```shell
    bakalari -a request "/api/3/substitutions?from=2026-12-15"
    ```

=== "POST s JSON tělem"
    ```shell
    bakalari -a request -X POST --json '["ID předmětu"]' /api/3/marks/SetClassificationConfirmation
    ```

!!! danger ""
    Požadavky POST a PUT mění data na serveru školy.
    Přehled endpointů je v [dokumentaci Bakaláři API v3](https://github.com/bakalari-api/bakalari-api-v3/tree/master/moduly).
