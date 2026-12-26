# Karmnikowe perypetie

Archiwum nagrań z przydomowej kamery. [Otwórz galerię](https://strzelcu.github.io/lovely-birds/)

GitHub Pages publikuje katalog `docs/` z gałęzi `main` pod ścieżką `/lovely-birds/`. Galeria odtwarza MP4 z `docs/media/` oraz z katalogu `videos/` tego samego repozytorium przez `raw.githubusercontent.com`.

## Jak dodać nagranie

1. Umieść film MP4 (H.264, dźwięk AAC) w `videos/`, a miniaturę w `docs/media/`. Użyj nazwy zawierającej datę i krótki opis, np. `2026-02-24-sikora-bogatka.mp4`. W odsyłaczu miniatury użyj adresu pliku z `https://raw.githubusercontent.com/strzelcu/lovely-birds/main/videos/`.
2. Skopiuj blok `<article>` w `docs/index.html` i dodaj go na początku galerii. Zaktualizuj identyfikatory, ścieżki, etykietę miniatury, datę, tytuł i czas trwania.
3. Wpisz w tytule nazwy rozpoznanych gatunków w liczbie pojedynczej, oddzielone przecinkami. W `.recording-tags` dodaj przycisk `.species-tag` dla każdego gatunku. Użyj tego samego `data-species` i tej samej etykiety, co w innych nagraniach tego gatunku. W akapicie `.species-links` dodaj link do polskiej Wikipedii dla każdego rozpoznanego gatunku. Gdy nie rozpoznano żadnego gatunku, pomiń akapit i użyj tagu „Ptak nierozpoznany”.
4. Nadaj filmowi numer o jeden wyższy od największego dotychczasowego. Wpisz go w `id` miniatury oraz w adresie, tekście i etykiecie linku `.recording-number`. Przykładowy link `#3` otwiera film numer 3 w odtwarzaczu. Zachowaj numery opublikowanych filmów, żeby ich adresy nadal działały.
5. Uruchom testy galerii po zmianie. Wypchnij zmianę na `main`, żeby opublikować film.

Pole **Kolejność** sortuje nagrania według daty, domyślnie od najnowszych. Filmy z tego samego dnia są uporządkowane według numeru. Pole **Miesiąc** pokazuje miesiące i lata nagrań. Ten filtr można łączyć z tagami gatunków.

Galeria pokazuje 10 nagrań na stronę. Przyciski **Poprzednia** i **Następna** zmieniają stronę. Przycisk **Wszystkie gatunki** usuwa filtr gatunku. Odtwarzacz przechodzi przez wszystkie pasujące nagrania w wybranej kolejności, również te na kolejnych stronach.

Tytuł prowadzi do karty nagrania, a miniatura otwiera odtwarzacz. Kliknięcie lub dotknięcie obrazu przełącza widoczność sterowania. Przy co najmniej dwóch klipach gest przesunięcia w bok, przyciski i strzałki na klawiaturze przełączają nagrania.

Do podglądu lokalnego uruchom `python3 -m http.server 3000 --directory docs` i otwórz `http://localhost:3000`.

## Testy galerii

GitHub Actions uruchamia testy po każdym wypchnięciu zmian i w pull requestach. Testy w Chromium sprawdzają filmy i miniatury, filtrowanie po tagach, linki z numerami, kopiowanie do schowka, sterowanie, gesty i automatyczne odtwarzanie.

Aby uruchomić testy lokalnie, przygotuj środowisko Pythona 3.12 i przeglądarkę.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m playwright install --only-shell chromium
```

Po każdej zmianie uruchom `python -m unittest discover -s tests -v`. Testy uruchamiają własny serwer lokalny, który udostępnia galerię pod ścieżką `/lovely-birds/`.

## Wygląd

Paleta oraz [logo Birdfy](https://www.birdfy.com/cdn/shop/files/birdfy-logo-index.png?v=1783932655&width=190) pochodzą z motywu [strony producenta](https://www.birdfy.com/). Galeria korzysta z kroju [Poppins](https://fonts.google.com/specimen/Poppins) na [licencji SIL Open Font License](docs/assets/Poppins-OFL.txt).
