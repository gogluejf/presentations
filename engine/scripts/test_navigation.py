"""Run with: uv run --with playwright python engine/scripts/test_navigation.py
Requires a Playwright Chromium installation (or NAV_CHROME executable).
Starts an isolated server; never touches the live deck server.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]

def main():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    env = dict(os.environ, DECK_DIR=str(ROOT / 'talks/mcgill'))
    server = subprocess.Popen([sys.executable, str(ROOT / 'engine/scripts/server.py'), str(port)], env=env, stdout=subprocess.DEVNULL)
    def api(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=data, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    try:
        for _ in range(100):
            try:
                api('/state')
                break
            except OSError:
                time.sleep(.05)
        with sync_playwright() as pw:
            options = {'headless': True}
            if os.environ.get('NAV_CHROME'):
                options['executable_path'] = os.environ['NAV_CHROME']
            browser = pw.chromium.launch(**options)
            context = browser.new_context(ignore_https_errors=True)
            context.route('**/voice/status', lambda route: route.fulfill(json={'state': 'idle'}))
            page = context.new_page()
            page.goto(base, wait_until='domcontentloaded')
            page.wait_for_function('window.Reveal && Reveal.isReady()')
            companion = context.new_page()
            companion.goto(base + '/companion', wait_until='domcontentloaded')
            counts = page.evaluate('''() => Reveal.getSlides().map(s => new Set(
                [...s.querySelectorAll('.fragment')].map(f => f.dataset.fragmentIndex)).size)''')
            def settled(slide, frag):
                expected = {'slide': slide, 'frag': frag}
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    page.wait_for_timeout(50)
                    st = api('/state')
                    if st['confirmed'] and st['actual'] == expected:
                        break
                else:
                    raise AssertionError(('not settled', expected, st))
                for _ in range(3):
                    page.wait_for_timeout(180)
                    actual = page.evaluate('''() => {let i=Reveal.getIndices(); return {slide:i.h+1,frag:typeof i.f==='number'?i.f+1:0}}''')
                    assert actual == expected, ('bounce', expected, actual)
                    assert api('/state')['target'] == expected
            api('/go', {'slide': 23})
            settled(23, 0)
            page.keyboard.press('ArrowLeft')
            settled(22, counts[21])
            page.keyboard.press('ArrowRight')
            settled(23, 0)
            companion.locator('#step-prev').click()
            companion.wait_for_function('!_navBusy')
            settled(22, counts[21])
            companion.locator('#step-next').click()
            companion.wait_for_function('!_navBusy')
            settled(23, 0)
            print('PASS slide 23 back/forward, keyboard and companion', flush=True)
            for slide, count in enumerate(counts, 1):
                api('/go', {'slide': slide})
                settled(slide, 0)
                for frag in range(1, count + 1):
                    companion.locator('#step-next').click()
                    companion.wait_for_function('!_navBusy')
                    settled(slide, frag)
                for frag in range(count - 1, -1, -1):
                    page.keyboard.press('ArrowLeft')
                    settled(slide, frag)
                for frag in range(1, count + 1):
                    page.keyboard.press('ArrowRight')
                    settled(slide, frag)
                print(f'PASS slide {slide}: {count} fragment steps, companion forward + keyboard back/forward', flush=True)
            # Cross-slide backwards land at final fragment, then hide one at a time.
            slide = next(i + 1 for i, n in enumerate(counts[:-1]) if n > 1)
            api('/go', {'slide': slide + 1})
            settled(slide + 1, 0)
            companion.locator('#step-prev').click()
            companion.wait_for_function('!_navBusy')
            settled(slide, counts[slide - 1])
            companion.locator('#step-prev').click()
            companion.wait_for_function('!_navBusy')
            settled(slide, counts[slide - 1] - 1)
            print('PASS companion backward across fragment slide')
            # Burst commands must accumulate, not collapse onto stale actual.
            api('/go', {'slide': slide})
            settled(slide, 0)
            api('/step', {'dir': 1})
            api('/step', {'dir': 1})
            settled(slide, 2)
            old = api('/state')['seq']
            api('/go', {'slide': 1})
            stale = api('/report', {'slide': slide, 'frag': 0, 'seq': old})
            assert stale.get('stale') and stale['target']['slide'] == 1
            settled(1, 0)
            print('PASS rapid commands and stale acknowledgements')
            # Hold one state response while a physical arrow changes the deck.
            api('/go', {'slide': slide})
            settled(slide, 0)
            held = []
            def delay_state(route):
                response = route.fetch()
                held.append(True)
                page.keyboard.press('ArrowRight')
                route.fulfill(response=response)
                page.unroute('**/state', delay_state)
            page.route('**/state', delay_state)
            settled(slide, 1)
            assert held
            print('PASS keyboard reveal during delayed state response')
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)

if __name__ == '__main__':
    main()
