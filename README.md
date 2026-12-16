# FM-1 Case 180

Parametryczna jednoczęściowa nakładka do M‑VAVE FM‑1, nasuwana od góry. Osłania cały panel i ma wycięcia na ekran, klawiaturę, poszczególne przyciski i pokrętła. Ściany sięgają dolnej krawędzi korpusu. Tylna ściana ma wycięcie na wtyki, a spód pozostaje otwarty.

## Uruchomienie

Zainstaluj Python 3 z modułem venv oraz OpenSCAD dostępny w PATH. Zmienna `OPENSCAD` może wskazywać inną ścieżkę do programu.

```sh
./setup
./start
```

Otwórz `http://127.0.0.1:18767/`. Konfigurator pokazuje nakładkę i próbkę od góry i od spodu. Przełącznik **Pokaż FM-1** włącza lub ukrywa model urządzenia. Można zmienić wymiary, dopasowanie i kolor 3MF oraz zapisywać warianty JSON.

## Eksport i dopasowanie

```sh
./start --samples --export probka.zip
./start --export nakladka.zip
./start --config wariant.json --export moj-wariant.zip
```

ZIP zawiera STL, uniwersalny 3MF, OpenSCAD z zastosowanymi ustawieniami, profil i wariant JSON. Nakładka leży zewnętrzną stroną panelu na stole. Próbka zawiera panel z wycięciami i 6,5 mm ścian z żebrami do sprawdzenia osadzenia i wcisku. Domyślna grubość panelu wynosi 1,2 mm, a nominalny wcisk 0,10 mm na stronę. Dopasowanie zależy od rzeczywistych wymiarów urządzenia i wydruku.

Profil zachowuje pomiary z Case 360. Pozycje wycięć i elementów podglądu pochodzą z tego samego profilu. Przy wczytywaniu starszego wariantu ustawienia `roof`, `headroom`, `skirt`, `floor_h` i `rim_overlap` są pomijane.

## Autorstwo

Na podstawie projektu [FM-1 Case 360 by ekiM](https://github.com/ekim-pl/fm1-case360). Obowiązują warunki z pliku [LICENSE](LICENSE).
