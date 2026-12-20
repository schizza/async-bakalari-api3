# Podrobná instalace

Knihovna je napsána v Pythonu a vyžaduje verzi 3.13 nebo novější.

Jak nainstalovat Python přesahuje tuto dokumentaci, jednoduchý postup je [například zde](https://naucse.python.cz/lessons/beginners/install/).

## Nové virtuální prostředí

Ve složce, kde chcete s knihovnou pracovat, vytvořte nové virtuální prostředí.

=== "Mac/Linux"

    ```zsh
    mkdir ~/bakalari_test
    cd ~/bakalari_test

    python3 -m venv .venv
    ```

=== "Windows"

    ```powershell
    mkdir bakalari_test
    cd bakalari_test

    py -3 -m venv .venv
    ```

Virtuální prostředí se musí před použitím vždy aktivovat.

=== "Mac/Linux"

    ```zsh
    source .venv/bin/activate
    ```

=== "Windows"

    ```powershell
    .venv\Scripts\activate
    ```

!!! note ""
    Po aktivaci virtuálního prostředí jsou další příkazy stejné na všech systémech.

```shell title="Instalace balíčku"
python3 -m pip install async-bakalari-api
```

Po instalaci je dostupný příkaz [`bakalari`](cli/index.md).

```shell
bakalari -h
```
