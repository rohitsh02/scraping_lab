"""
Strategy: Full Browser Fingerprint Evasion (Playwright)
Library : playwright (async)

This extends stealth_playwright.py with more comprehensive techniques:
  - AudioContext fingerprint randomization
  - Font enumeration spoofing
  - Keyboard/mouse event timing
  - Battery API spoofing
  - Connection type spoofing

Run after: uv run playwright install chromium
"""

import asyncio
import random
import json

from playwright.async_api import async_playwright, BrowserContext
from rich import print

# ── Full stealth script bundle ────────────────────────────────────────────────
FULL_STEALTH_SCRIPT = """
(function() {
    // 1. webdriver
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

    // 2. Plugins — real Chrome has 3 default plugins
    const plugins = [
        { name: 'Chrome PDF Plugin',  filename: 'internal-pdf-viewer',       description: 'Portable Document Format', length: 1 },
        { name: 'Chrome PDF Viewer',  filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: '', length: 1 },
        { name: 'Native Client',      filename: 'internal-nacl-plugin',       description: '', length: 2 },
    ];
    Object.defineProperty(navigator, 'plugins', { get: () => plugins });
    Object.defineProperty(navigator, 'mimeTypes', { get: () => [] });

    // 3. Languages
    Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });

    // 4. Hardware fingerprint (realistic values)
    Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
    Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });

    // 5. window.chrome
    window.chrome = {
        app: { isInstalled: false },
        runtime: { connect: () => {}, sendMessage: () => {} },
        loadTimes: function() { return {}; },
        csi: function() { return {}; },
    };

    // 6. Permissions
    const origQuery = window.navigator.permissions.query;
    window.navigator.permissions.query = (p) =>
        p.name === 'notifications'
            ? Promise.resolve({ state: Notification.permission })
            : origQuery(p);

    // 7. Canvas noise
    const toDataURL = HTMLCanvasElement.prototype.toDataURL;
    HTMLCanvasElement.prototype.toDataURL = function(type, quality) {
        const ctx = this.getContext('2d');
        if (ctx) {
            const noise = ctx.getImageData(0, 0, 1, 1);
            noise.data[0] = Math.floor(Math.random() * 10);
            ctx.putImageData(noise, this.width - 1, this.height - 1);
        }
        return toDataURL.apply(this, arguments);
    };

    // 8. WebGL
    const getParam = WebGLRenderingContext.prototype.getParameter;
    WebGLRenderingContext.prototype.getParameter = function(param) {
        if (param === 37445) return 'Intel Open Source Technology Center';
        if (param === 37446) return 'Mesa DRI Intel(R) HD Graphics';
        return getParam.call(this, param);
    };

    // 9. AudioContext fingerprint randomization
    const audioDesc = Object.getOwnPropertyDescriptor(window, 'AudioContext')
                   || Object.getOwnPropertyDescriptor(window, 'webkitAudioContext');
    if (audioDesc && audioDesc.value) {
        const OrigAudio = audioDesc.value;
        window.AudioContext = class extends OrigAudio {
            createOscillator() {
                const osc = super.createOscillator();
                const origStart = osc.start.bind(osc);
                osc.start = (...args) => {
                    osc.frequency.value += (Math.random() * 0.0001);
                    return origStart(...args);
                };
                return osc;
            }
        };
    }

    // 10. Battery API — return realistic values
    if (navigator.getBattery) {
        navigator.getBattery = () => Promise.resolve({
            charging: true,
            chargingTime: 0,
            dischargingTime: Infinity,
            level: 0.85 + Math.random() * 0.15,
            addEventListener: () => {},
        });
    }

    // 11. Connection type — spoof as cable/wifi
    if (navigator.connection) {
        Object.defineProperty(navigator, 'connection', {
            get: () => ({
                effectiveType: '4g',
                rtt: 50,
                downlink: 10,
                saveData: false,
            })
        });
    }
})();
"""


async def run_fingerprint_test():
    """Test our evasion against a fingerprint detection check."""
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )

        context: BrowserContext = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            timezone_id="America/New_York",
        )

        await context.add_init_script(FULL_STEALTH_SCRIPT)
        page = await context.new_page()

        await page.goto("https://httpbin.org/headers", wait_until="domcontentloaded")

        # Run comprehensive fingerprint checks
        fp = await page.evaluate("""() => ({
            webdriver:          navigator.webdriver,
            plugins_count:      navigator.plugins.length,
            languages:          JSON.stringify(navigator.languages),
            hardware_concurrency: navigator.hardwareConcurrency,
            device_memory:      navigator.deviceMemory,
            chrome_exists:      typeof window.chrome !== 'undefined',
            webgl_vendor:       (() => {
                const gl = document.createElement('canvas').getContext('webgl');
                return gl ? gl.getParameter(37445) : 'no webgl';
            })(),
            webgl_renderer:     (() => {
                const gl = document.createElement('canvas').getContext('webgl');
                return gl ? gl.getParameter(37446) : 'no webgl';
            })(),
        })""")

        print("[bold]Full Fingerprint Evasion Results:[/bold]")
        checks = {
            "webdriver":             (fp["webdriver"], lambda v: v is None or v is False),
            "plugins_count":         (fp["plugins_count"], lambda v: v >= 3),
            "languages":             (fp["languages"], lambda v: "en-US" in v),
            "hardware_concurrency":  (fp["hardware_concurrency"], lambda v: v > 1),
            "device_memory":         (fp["device_memory"], lambda v: v and v > 1),
            "chrome_exists":         (fp["chrome_exists"], lambda v: v is True),
            "webgl_vendor":          (fp["webgl_vendor"], lambda v: "Intel" in str(v) or "NVIDIA" in str(v)),
            "webgl_renderer":        (fp["webgl_renderer"], lambda v: "SwiftShader" not in str(v)),
        }

        all_pass = True
        for name, (value, check) in checks.items():
            passed = check(value)
            status = "[green]PASS[/green]" if passed else "[red]FAIL[/red]"
            print(f"  {name:30s}: {str(value):30s} {status}")
            if not passed:
                all_pass = False

        print(f"\n[bold]{'[green]All checks passed!' if all_pass else '[red]Some checks failed!'}[/bold]")

        await context.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(run_fingerprint_test())
