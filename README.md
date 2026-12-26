# Lovely Birds

An archive of recordings from a backyard bird feeder camera. [Open Karmnikowe perypetie](https://strzelcu.github.io/lovely-birds/)

The gallery loads thumbnails and some MP4s from `src/media/`. It streams the other MP4s from `videos/` in this repository via `raw.githubusercontent.com`.

## Add a recording

1. Add an MP4 with H.264 video and AAC audio to `videos/` and its thumbnail to `src/media/`. Include the date and a short description in the filename, such as `2026-02-24-sikora-bogatka.mp4`. Point the thumbnail link to the MP4 at `https://raw.githubusercontent.com/strzelcu/lovely-birds/main/videos/`.
2. Copy an `<article>` in `src/index.html` and add it at the start of the gallery. Update its IDs, paths, thumbnail label, date, title, and duration. Use `YYYY-MM-DD` for the date in the `datetime` attribute.
3. Use the singular Polish names of the identified species in the title, separated by commas. Add a `.species-tag` button to `.recording-tags` for each species. Reuse the `data-species` value and label from other recordings of the same species. In `.species-links`, link to the Polish Wikipedia entry for each identified species. For an unidentified bird, use the `Ptak nierozpoznany` tag and omit the Wikipedia paragraph.
4. Number recordings consecutively from `#1`, from the oldest recording date to the newest. Keep the existing order among recordings from the same day. Set the thumbnail link's `id` and the URL, text, and accessible label of `.recording-number` to match. For example, `#3` opens recording 3 in the player. When importing older recordings, update any affected numbers to keep the sequence chronological.
5. Run the gallery tests after each change.

## Use the gallery

The **Kolejność** field sorts recordings by date, newest first by default. Recordings from the same day are sorted by number. The **Miesiąc** field filters by month and year and can be combined with a species tag.

Each page shows up to 10 recordings. Use **Poprzednia** and **Następna** to change pages, or **Wszystkie gatunki** to clear the species filter. The player follows the selected order across all matching recordings, including those on other pages.

The title links to the recording's card and the thumbnail opens the player. Click or tap the video to show or hide playback controls. When several recordings match, swipe sideways, use the navigation buttons, or press the arrow keys to switch recordings.

## Development and deployment

Write all commit messages in English.

To preview the gallery locally, run `python3 -m http.server 3000 --directory src` and open `http://localhost:3000`.

To run the tests locally, set up Python 3.12 and install Chromium.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m playwright install --only-shell chromium
```

Run `python -m unittest discover -s tests -v` after each change. The tests serve the gallery locally under `/lovely-birds/` and cover videos, thumbnails, filters, sorting, numbered links, clipboard copying, playback controls, gestures, and autoplay.

GitHub Actions runs the tests on pushes and pull requests. After the tests pass on `main`, the workflow publishes `src/` to GitHub Pages at `/lovely-birds/`. Set the repository's Pages source to **GitHub Actions**.

## Design and licenses

The palette and logo come from the manufacturer's website. [Birdfy](https://www.birdfy.com/) · [Birdfy logo](https://www.birdfy.com/cdn/shop/files/birdfy-logo-index.png?v=1783932655&width=190)

The gallery uses the Poppins typeface under the SIL Open Font License. [Poppins](https://fonts.google.com/specimen/Poppins) · [License](src/assets/Poppins-OFL.txt)
