import re
import unittest
from contextlib import suppress
from decimal import Decimal
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


SITE_DIRECTORY = Path(__file__).resolve().parents[1] / "docs"
GALLERY_PATH = "/karmnik/"
REPOSITORY_VIDEO_URL = "https://raw.githubusercontent.com/strzelcu/karmnik/main/videos/"
LOCAL_VIDEO_PATH = f"{GALLERY_PATH}repository-videos/"


class GalleryRequestHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        byte_range = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if not byte_range or not self.path.startswith((f"{GALLERY_PATH}media/", LOCAL_VIDEO_PATH)):
            return super().do_GET()

        video = Path(self.translate_path(self.path))
        if video.suffix != ".mp4" or not video.is_file():
            return super().do_GET()

        # GitHub Pages serves byte ranges for MP4s, including when a viewer seeks.
        size = video.stat().st_size
        start = int(byte_range[1])
        end = min(int(byte_range[2]) if byte_range[2] else size - 1, size - 1)
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        length = end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.end_headers()
        with video.open("rb") as media, suppress(BrokenPipeError, ConnectionResetError):
            media.seek(start)
            self.wfile.write(media.read(length))

    def send_head(self):
        if not self.path.startswith(GALLERY_PATH):
            self.send_error(404)
            return None
        return super().send_head()

    def translate_path(self, path):
        if path.startswith(LOCAL_VIDEO_PATH):
            return str(SITE_DIRECTORY.parent / "videos" / Path(urlsplit(path).path).name)
        return super().translate_path(path.removeprefix(GALLERY_PATH))

    def log_message(self, *_):
        pass


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = partial(GalleryRequestHandler, directory=SITE_DIRECTORY)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.addClassCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.gallery_url = f"http://127.0.0.1:{server.server_port}{GALLERY_PATH}"

        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def new_page(self, **context_options):
        context = self.browser.new_context(**context_options)
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(10_000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        self.addCleanup(self.assertEqual, errors, [], "Uncaught JavaScript errors")
        page.route(REPOSITORY_VIDEO_URL + "*", self.serve_repository_video)
        self.addCleanup(page.unroute_all, behavior="wait")
        return page

    def serve_repository_video(self, route):
        filename = Path(urlsplit(route.request.url).path).name
        url = self.gallery_url + "repository-videos/" + filename
        # Serve the checked-out MP4 with the headers used by GitHub's raw file endpoint.
        response = route.fetch(url=url)
        try:
            headers = dict(response.headers)
            headers["content-type"] = "application/octet-stream"
            headers["x-content-type-options"] = "nosniff"
            route.fulfill(response=response, headers=headers)
        finally:
            response.dispose()

    def recordings(self, page):
        return page.locator(".recording").evaluate_all(
            """cards => cards.map(card => ({
                id: card.id,
                title: card.querySelector('h2').textContent.trim(),
                number: card.querySelector('.recording-number').hash,
                source: card.querySelector('.recording-open').href,
                month: card.querySelector('time').dateTime.slice(0, 7),
                tags: Array.from(card.querySelectorAll('.recording-tags .species-tag'),
                    tag => tag.textContent.trim())
            }))"""
        )

    def expect_recording(self, page, recording):
        expect(page.get_by_role("dialog")).to_be_visible()
        expect(page.locator("#viewer-title")).to_have_text(
            f"{recording['number']} {recording['title']}"
        )
        expect(page.locator(".viewer-video")).to_have_attribute("src", recording["source"])

    def wait_for_playback(self, page):
        page.wait_for_function(
            """() => {
                const video = document.querySelector('.viewer-video')
                return !video.paused && video.currentTime > 0
            }"""
        )

    def test_gallery_serves_numbered_cards_and_thumbnails(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        cards = page.locator(".recording")
        self.assertGreaterEqual(cards.count(), 2)
        expect(page.get_by_role("heading", level=1)).to_be_visible()
        expect(page.locator(".brand")).to_have_js_property("href", self.gallery_url)
        expect(page.locator('.site-footer a[href="https://strzelcu.github.io/"]')).to_be_visible()
        expect(page.locator('.site-footer a[href="https://www.birdfy.com/"]')).to_be_visible()

        ids = page.locator("[id]").evaluate_all("elements => elements.map(element => element.id)")
        self.assertEqual(len(ids), len(set(ids)), "Duplicate IDs in the gallery")
        for card, recording in zip(cards.all(), self.recordings(page), strict=True):
            number = card.locator(".recording-number")
            fragment = number.get_attribute("href")
            with self.subTest(number=fragment):
                self.assertRegex(fragment, r"^#[1-9]\d*$")
                expect(number).to_have_text(fragment)
                expect(card.locator(".recording-open")).to_have_attribute("id", fragment[1:])
                expect(card.locator("h2 a")).to_have_attribute("href", f"#{card.get_attribute('id')}")
                expect(card.locator(".description")).to_have_text(re.compile(r"\S"))
                copy = card.get_by_role(
                    "button", name=f"Kopiuj link do filmu {fragment}", include_hidden=True
                )
                expect(copy).to_have_count(1)
                self.assertTrue(recording["tags"])
                self.assertEqual(len(recording["tags"]), len(set(recording["tags"])))
                self.assertEqual(recording["title"], ", ".join(recording["tags"]))
                expect(card.locator(".recording-tags")).not_to_have_attribute("hidden", "")

        page.locator(".brand img, .recording-open img").evaluate_all(
            """images => Promise.all(images.map(image => {
                image.loading = 'eager'
                return image.decode()
            }))"""
        )

    def test_gallery_and_player_sort_by_film_number(self):
        page = self.new_page()
        page.add_init_script(
            """document.addEventListener('readystatechange', () => {
                if (document.readyState === 'interactive') {
                    const archive = document.querySelector('.archive')
                    archive.prepend(archive.lastElementChild)
                }
            })"""
        )
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        numbers = [int(recording["number"].removeprefix("#")) for recording in recordings]
        self.assertEqual(numbers, sorted(numbers, reverse=True))

        first, second = recordings[:2]
        page.locator(".recording-open").first.click()
        self.expect_recording(page, first)
        page.get_by_role("button", name="Następne nagranie").click()
        self.expect_recording(page, second)

    def test_species_tags_filter_and_restore_gallery(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        filters = page.get_by_role("group", name="Filtruj filmy według tagu")
        visible_numbers = page.locator(".recording:visible .recording-number")
        mixed_recording = next(recording for recording in recordings if recording["number"] == "#95")
        page.goto(f"{self.gallery_url}#{mixed_recording['id']}")
        mixed = page.locator(f"article[id='{mixed_recording['id']}']")
        expect(mixed).to_be_visible()
        expect(mixed.get_by_role("heading")).to_have_text("Sikora bogatka, Mazurek")
        mixed.get_by_role("button", name="Sikora bogatka", exact=True).press("Enter")
        active = filters.get_by_role("button", name="Sikora bogatka", pressed=True)
        expect(active).to_be_focused()
        tits = [recording["number"] for recording in recordings if "Sikora bogatka" in recording["tags"]]
        expect(visible_numbers).to_have_text(tits[:24])
        expect(page.locator(".species-filter-status")).to_have_text(
            f"Filmy 1–{min(24, len(tits))} z {len(tits)}"
        )

        filters.get_by_role("button", name="Mazurek", exact=True).click()
        sparrows = [recording["number"] for recording in recordings if "Mazurek" in recording["tags"]]
        expect(visible_numbers).to_have_text(sparrows[:24])

        filters.get_by_role("button", name="Wszystkie gatunki").click()
        expect(visible_numbers).to_have_text([recording["number"] for recording in recordings[:24]])
        expect(filters.get_by_role("button", name="Wszystkie gatunki", pressed=True)).to_be_visible()

    def test_filtered_player_skips_other_species_and_honors_numbered_links(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        filtered = [recording for recording in recordings if "Sójka" in recording["tags"]]
        first, second, third = filtered[:3]
        filters = page.get_by_role("group", name="Filtruj filmy według tagu")
        filters.get_by_role("button", name="Sójka", exact=True).click()
        page.locator(".recording:visible .recording-open").first.click()
        self.expect_recording(page, first)
        expect(page.locator(".viewer-position")).to_have_text(f"1 / {len(filtered)}")

        page.get_by_role("button", name="Następne nagranie").click()
        self.expect_recording(page, second)
        self.wait_for_playback(page)
        page.locator(".viewer-video").evaluate("video => { video.currentTime = video.duration - 0.15 }")
        self.expect_recording(page, third)

        page.get_by_role("button", name="Zamknij nagranie").click()
        outside = next(recording for recording in recordings if "Sójka" not in recording["tags"])
        page.goto(self.gallery_url + outside["number"])
        self.expect_recording(page, outside)
        expect(page.locator(".recording:visible")).to_have_count(24)

    def test_pagination_keeps_the_player_queue_and_returns_to_the_same_page(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        visible = page.locator(".recording:visible")
        numbers = visible.locator(".recording-number")
        newer = page.get_by_role("button", name="Nowsze")
        older = page.get_by_role("button", name="Starsze")

        expect(numbers).to_have_text([recording["number"] for recording in recordings[:24]])
        expect(newer).to_be_disabled()
        older.click()
        expect(numbers).to_have_text([recording["number"] for recording in recordings[24:48]])
        visible.locator(".recording-open").last.click()
        self.expect_recording(page, recordings[47])
        page.get_by_role("button", name="Następne nagranie").click()
        self.expect_recording(page, recordings[48])
        page.get_by_role("button", name="Zamknij nagranie").click()
        expect(numbers).to_have_text([recording["number"] for recording in recordings[24:48]])
        newer.click()
        expect(numbers).to_have_text([recording["number"] for recording in recordings[:24]])

        page.goto(self.gallery_url + recordings[48]["number"])
        self.expect_recording(page, recordings[48])
        page.get_by_role("button", name="Zamknij nagranie").click()
        expect(numbers.first).to_have_text(recordings[48]["number"])

    def test_month_and_species_filter_the_whole_archive(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        month = recordings[-1]["month"]
        monthly = [recording for recording in recordings if recording["month"] == month]
        species = monthly[0]["tags"][0]
        matching = [recording for recording in monthly if species in recording["tags"]]
        visible = page.locator(".recording:visible")
        numbers = visible.locator(".recording-number")

        page.get_by_label("Miesiąc", exact=True).select_option(month)
        expect(numbers).to_have_text([recording["number"] for recording in monthly[:24]])
        filters = page.get_by_role("group", name="Filtruj filmy według tagu")
        filters.get_by_role("button", name=species, exact=True).click()
        expect(numbers).to_have_text([recording["number"] for recording in matching[:24]])
        visible.locator(".recording-open").first.click()
        expect(page.locator(".viewer-position")).to_have_text(f"1 / {len(matching)}")
        page.get_by_role("button", name="Zamknij nagranie").click()
        expect(page.get_by_label("Miesiąc", exact=True)).to_have_value(month)
        expect(numbers).to_have_text([recording["number"] for recording in matching[:24]])

    def test_single_filter_result_has_no_navigation(self):
        page = self.new_page()
        page.add_init_script(
            """document.addEventListener('readystatechange', () => {
                if (document.readyState === 'interactive') {
                    const matches = document.querySelectorAll(
                        '.recording .species-tag[data-species="rudzik"]'
                    )
                    Array.from(matches).slice(1).forEach(tag => tag.closest('.recording').remove())
                }
            })"""
        )
        page.goto(self.gallery_url)
        filters = page.get_by_role("group", name="Filtruj filmy według tagu")
        filters.get_by_role("button", name="Rudzik", exact=True).click()
        visible = page.locator(".recording:visible")
        expect(visible).to_have_count(1)
        visible.locator(".recording-open").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        expect(page.locator(".viewer-navigation")).to_be_hidden()
        expect(page.locator(".viewer-swipe-hint")).to_be_hidden()

    def test_numbered_links_play_their_recordings(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        self.assertTrue(recordings)
        for recording in recordings:
            with self.subTest(number=recording["number"]):
                self.assertTrue(recording["source"].startswith(
                    (self.gallery_url + "media/", REPOSITORY_VIDEO_URL)
                ))
                page.goto(self.gallery_url + recording["number"])
                self.expect_recording(page, recording)
                if page.locator(".viewer-video").evaluate("video => video.paused"):
                    page.get_by_role("button", name="Odtwórz", exact=True).click()
                self.wait_for_playback(page)

    def test_copy_link_and_navigate_browser_history(self):
        page = self.new_page(permissions=["clipboard-read", "clipboard-write"])
        page.goto(self.gallery_url)
        recording = self.recordings(page)[0]
        number = recording["number"]
        address = self.gallery_url + number
        card = page.locator(".recording").filter(
            has=page.get_by_role("link", name=f"Odtwórz film {number}", exact=True)
        )
        card.get_by_role("button", name=f"Kopiuj link do filmu {number}").click()
        expect(card.get_by_role("status")).to_have_text("Skopiowano link.")
        self.assertEqual(page.evaluate("navigator.clipboard.readText()"), address)

        card.get_by_role("link", name=f"Odtwórz film {number}", exact=True).press("Enter")
        expect(page).to_have_url(address)
        self.expect_recording(page, recording)
        page.go_back()
        expect(page.locator("#viewer")).to_be_hidden()
        page.go_forward()
        self.expect_recording(page, recording)
        page.goto(f"{self.gallery_url}#{recording['id']}")
        expect(page.locator("#viewer")).to_be_hidden()

    def test_copy_link_offers_manual_copy_when_clipboard_is_unavailable(self):
        page = self.new_page()
        page.add_init_script(
            """Object.defineProperty(navigator, 'clipboard', {
                value: { writeText: async () => { throw new Error('Clipboard unavailable') } }
            })"""
        )
        page.goto(self.gallery_url)
        number = self.recordings(page)[0]["number"]
        prompts = []

        def capture_prompt(dialog):
            prompts.append((dialog.type, dialog.default_value))
            dialog.dismiss()

        page.on("dialog", capture_prompt)
        page.get_by_role("button", name=f"Kopiuj link do filmu {number}", exact=True).click()
        self.assertEqual(prompts, [("prompt", self.gallery_url + number)])

    def test_custom_playback_controls(self):
        page = self.new_page()

        def delay_first_video_request(route):
            page.wait_for_timeout(3_000)
            route.fallback()

        # A slow download should leave the controls visible when playback starts.
        page.route(REPOSITORY_VIDEO_URL + "*", delay_first_video_request, times=1)
        page.goto(self.gallery_url)
        page.locator(f'.recording-open[href^="{REPOSITORY_VIDEO_URL}"]').first.click()
        self.wait_for_playback(page)
        video = page.locator(".viewer-video")
        expect(video).to_have_js_property("controls", False)
        page.get_by_role("button", name="Pauza", exact=True).click()
        expect(video).to_have_js_property("paused", True)

        seek = page.get_by_role("slider", name="Pozycja odtwarzania")
        expect(seek).to_be_enabled()
        duration = Decimal(seek.get_attribute("max"))
        step = Decimal(seek.get_attribute("step"))
        target = round(duration / 2 / step) * step
        seek.fill(format(target.normalize(), "f"))
        self.assertAlmostEqual(video.evaluate("video => video.currentTime"), float(target), delta=0.1)

        page.get_by_role("button", name="Wycisz", exact=True).click()
        expect(video).to_have_js_property("muted", True)
        page.get_by_role("button", name="Włącz dźwięk", exact=True).click()
        expect(video).to_have_js_property("muted", False)
        page.get_by_role("button", name="Odtwórz", exact=True).click()
        self.wait_for_playback(page)

    def test_navigation_buttons_keyboard_and_closing_player(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        first, second = self.recordings(page)[:2]
        page.locator(".recording-open").first.click()
        self.expect_recording(page, first)

        page.get_by_role("button", name="Następne nagranie").click()
        self.expect_recording(page, second)
        page.keyboard.press("ArrowLeft")
        self.expect_recording(page, first)
        page.keyboard.press("ArrowRight")
        self.expect_recording(page, second)
        page.get_by_role("button", name="Poprzednie nagranie").click()
        self.expect_recording(page, first)
        page.keyboard.press("Escape")
        expect(page.locator("#viewer")).to_be_hidden()
        page.wait_for_function("!document.querySelector('.viewer-video').hasAttribute('src')")

    def test_touch_swipes_controls_and_fullscreen(self):
        page = self.new_page(
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
        )
        page.goto(self.gallery_url)
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        first, second = self.recordings(page)[:2]
        page.locator(".recording-open").first.tap()
        self.wait_for_playback(page)
        page.locator(".viewer-stage").press("Space")
        self.expect_recording(page, first)

        video = page.locator(".viewer-video")
        expect(video).to_have_js_property("paused", True)
        bounds = video.bounding_box()
        self.assertIsNotNone(bounds)
        left = bounds["x"] + bounds["width"] * 0.2
        right = bounds["x"] + bounds["width"] * 0.8
        y = bounds["y"] + bounds["height"] * 0.3
        input_session = page.context.new_cdp_session(page)
        for start, end, recording in [(right, left, second), (left, right, first)]:
            input_session.send("Input.dispatchTouchEvent", {
                "type": "touchStart", "touchPoints": [{"x": start, "y": y}]
            })
            input_session.send("Input.dispatchTouchEvent", {
                "type": "touchMove", "touchPoints": [{"x": end, "y": y}]
            })
            input_session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            self.expect_recording(page, recording)
        input_session.detach()

        controls = page.locator(".viewer-controls")
        video.tap(position={"x": 30, "y": 30})
        expect(controls).to_be_hidden()
        video.tap(position={"x": 30, "y": 30})
        expect(controls).to_be_visible()
        fullscreen = page.get_by_role("button", name="Pełny ekran", exact=True)
        fullscreen.tap()
        exit_fullscreen = page.get_by_role("button", name="Wyjdź z pełnego ekranu")
        expect(exit_fullscreen).to_be_visible()
        self.assertTrue(page.evaluate(
            "Boolean(document.fullscreenElement || document.querySelector('.viewer-expanded'))"
        ))
        exit_fullscreen.tap()
        expect(fullscreen).to_be_visible()

    def test_autoplay_advances_after_end_and_stops_at_the_last_recording(self):
        page = self.new_page()
        page.goto(self.gallery_url)
        recordings = self.recordings(page)
        video = page.locator(".viewer-video")
        page.locator(".recording:visible .recording-open").last.click()
        self.wait_for_playback(page)
        video.evaluate("video => { video.currentTime = video.duration - 0.15 }")
        self.expect_recording(page, recordings[24])
        self.wait_for_playback(page)

        page.get_by_role("button", name="Zamknij nagranie").click()
        page.goto(self.gallery_url + recordings[-1]["number"])
        self.wait_for_playback(page)
        video.evaluate("video => { video.currentTime = video.duration - 0.15 }")
        expect(video).to_have_js_property("ended", True)
        self.expect_recording(page, recordings[-1])
