# Přihlášení a získání tokenů

Přihlášení k serveru školy lze provést čtyřmi způsoby.

* automaticky s uložením konfigurace: `-a`
* jménem a heslem: `-F` (nebo `-Ff` se souborem s údaji)
* tokeny ze souboru bez ukládání: `-C -cf`
* tokeny ze souboru s automatickým ukládáním obnovených tokenů: `--auto_cache`

!!! danger "Škola je povinná"
    Při přihlášení je nutné zadat, ke které škole se přihlašujete: `-s ŠKOLA`, případně se seznamem škol ze souboru `-s ŠKOLA -sf skoly.json`.
    Výjimkou je `-a`, které si školu po prvním přihlášení pamatuje.

!!! notice "Automatická konfigurace (-a)"
    Při prvním přihlášení s `-a` se vytvoří `config.json` (server školy) a `credentials.json` (tokeny).
    Další běhy s `-a` už nepotřebují `-s`, `-sf`, `-cf` ani `--auto_cache` a obnovené tokeny se do souboru ukládají samy.

=== "Automatické uložení (-a)"
    ```shell
    bakalari -a -F JMENO HESLO -t MĚSTO -s ŠKOLA

    # dále
    bakalari -a komens -u
    ```

=== "Heslo a zápis tokenů do souboru"
    ```shell
    bakalari -F JMENO HESLO -cf tokeny.json -s ŠKOLA -t MĚSTO
    ```

=== "Heslo ze souboru"
    ```shell
    # prihlaseni.json: {"username": "JMENO", "password": "HESLO"}
    bakalari -Ff prihlaseni.json -cf tokeny.json -s ŠKOLA -t MĚSTO
    ```

=== "Tokeny bez ukládání"
    ```shell
    bakalari -C -cf tokeny.json -s ŠKOLA -sf skoly.json komens -l
    ```

=== "Tokeny s automatickým ukládáním"
    ```shell
    bakalari --auto_cache tokeny.json -s ŠKOLA -sf skoly.json komens -l
    ```

!!! warning "Soubory s tokeny"
    Tokeny umožňují plný přístup k účtu.
    Soubory `credentials.json` a `config.json` nikam nenahrávejte a nepřidávejte do gitu.
