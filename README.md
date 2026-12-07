# Ptaki z karmnika

Archiwum nagrań z przydomowej kamery. [Otwórz galerię](https://strzelcu.github.io/karmnik/)

GitHub Pages publikuje katalog `docs/` z gałęzi `main`. Strona, miniatury i filmy korzystają ze ścieżek względnych, więc działają pod `/karmnik/`.

## Jak dodać nagranie

1. Umieść film MP4 (H.264, dźwięk AAC) i miniaturę w `docs/media/`. Użyj nazwy zawierającej datę i krótki opis, np. `2026-02-24-sikora-bogatka.mp4`.
2. Skopiuj blok `<article>` w `docs/index.html` i dodaj go przed starszymi nagraniami. Zaktualizuj identyfikatory, ścieżki, datę, tytuł i czas trwania. Tytuł nagrania prowadzi do jego stałego adresu w galerii.
3. Wypchnij zmianę na `main`, żeby opublikować film.

Do podglądu lokalnego uruchom `python3 -m http.server 3000 --directory docs` i otwórz `http://localhost:3000`.
