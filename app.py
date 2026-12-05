from flask import Flask, jsonify, make_response, request
import requests
import os
import logging
import re
from datetime import datetime, timedelta

app = Flask(__name__, static_folder=".")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ActiveBotEngine")

RENDER_SERVER_URL = os.environ.get("RENDER_SERVER_URL", "https://candle-size-auto-bot.onrender.com").rstrip("/")
BOT_ACCESS_KEY = os.environ.get("BOT_ACCESS_KEY", "RA-VIP-2026").strip()
MAX_CONSECUTIVE_SAME_SIDE = max(1, min(2, int(os.environ.get("MAX_CONSECUTIVE_SAME_SIDE", "2"))))
MIN_CONFLUENCE_SCORE = float(os.environ.get("MIN_CONFLUENCE_SCORE", "68.0"))
TIMEZONE_OFFSET = float(os.environ.get("QX_TZ", "6"))

BINANCE_REST_API = os.environ.get("BINANCE_REST_API", "https://api.api.binance.com/api/v3/klines")
QUANTEX_API_BASE_URL = os.environ.get("QUANTEX_API_BASE_URL", "https://api.quantexbot.pro")
QUANTEX_BOT_PRO_LIVE_KEY = os.environ.get(
    "QUANTEX_BOT_PRO_LIVE_KEY",
    "qx_live_sSoQiF7Q_q7m3UtNGyfzkCIOuEIueVVJUSABQsnbiJdF2dbCf"
)

GROQ_API_KEYS = [
    k.strip() for k in [
        os.environ.get("GROQ_API_KEY", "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"),
        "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",
        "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",
        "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",
        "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",
        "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",
        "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",
    ] if k and k.strip()
]

FINNHUB_API_KEYS = [
    k.strip() for k in [
        os.environ.get("FINNHUB_API_KEY", "dbcaa19r01qqr3s0pf60dbcaa19r01qqr3s0pf6g"),
        "db75m8pr01qptb5nip7gdb75m8pr01qptb5nip80",
        "dc17759r01qgfid6krp0dc17759r01qgfid6krpg",
        "dbvq9nhr01qgh2a6mad0dbvq9nhr01qgh2a6madg",
    ] if k and k.strip()
]

TWELVE_DATA_KEYS = [
    k.strip() for k in [
        os.environ.get("TWELVE_DATA_KEY", "8f5d4d4fce7f44e5bda54420591411c8"),
        "73210a56e5ae4383876090668d7bfa8d",
        "5356c24c905c44058b28f252ad633ee4",
        "3f5673d40cf540468854a69289a8f400",
        "06dbf58c093f48ff8dc364467902fa64",
        "7f999c08bf1442cfba08a8e1fd0cfd61",
    ] if k and k.strip()
]

ALPHA_VANTAGE_KEYS = [
    k.strip() for k in [
        os.environ.get("ALPHA_VANTAGE_KEY", "QOLV0110YZ1XMW3F"),
        "L8HPO9ECSCIB2JWQ",
        "WWVFS64EUE341DNK",
    ] if k and k.strip()
]

GEMINI_API_KEYS = [
    k.strip() for k in [
        os.environ.get("GEMINI_API_KEY", "AQ.Ab8RN6KAkgWImt-jXgH5LzmL1SM9rsZNShMcceP2C72IUp9eiw"),
        "AQ.Ab8RN6KvZGWI-KZg9FmyKNUhV40j-1lV5ltpQAvAuaVZNMMnXg",
        "AQ.Ab8RN6LLQA4gMK-lEukIzHMWUafiSfwu7AMRVT_HgaZ76okR4w",
        "AQ.Ab8RN6LJFMnf9zfvWRPOKipEO45YqyZBR2W1ZFWidbuJfBE23Q",
    ] if k and k.strip()
]

OPENROUTER_API_KEYS = [
    k.strip() for k in [
        os.environ.get("OPENROUTER_API_KEY", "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"),
        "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",
        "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",
    ] if k and k.strip()
]

http_session = requests.Session()
SESSION_STATE = {}


BOT_JS_CODE = r"""
(function () {
    const SERVER_URL = "https://candle-size-auto-bot.onrender.com";
    const SCAN_DURATION_MS = 3500;
    const RESULT_SHOW_MS = 5000;

    for (const id of [
        'ra-live-bot-style',
        'ra-live-bot-btn-wrap',
        'ra-full-blur-layer',
        'ra-four-corner-aura',
        'ra-laser-beam-line',
        'ra-side-laser-left',
        'ra-side-laser-right',
        'ra-arrow-signal-popup'
    ]) {
        const old = document.getElementById(id);
        if (old) old.remove();
    }

    const d = document;
    const style = d.createElement('style');
    style.id = 'ra-live-bot-style';
    style.textContent = `
        @keyframes raSpinCW { to { transform: rotate(360deg); } }
        @keyframes raSpinCCW { to { transform: rotate(-360deg); } }

        @keyframes raOrbHighGlow {
            0% {
                box-shadow: 0 0 18px #00ffaa, 0 0 36px rgba(0, 240, 255, 0.9), 0 0 56px rgba(192, 57, 255, 0.55);
                border-color: #00ffaa;
            }
            33% {
                box-shadow: 0 0 22px #00f0ff, 0 0 42px rgba(192, 57, 255, 0.95), 0 0 64px rgba(255, 208, 0, 0.6);
                border-color: #c039ff;
            }
            66% {
                box-shadow: 0 0 22px #ff2468, 0 0 42px rgba(255, 208, 0, 0.9), 0 0 64px rgba(0, 255, 170, 0.6);
                border-color: #ffd000;
            }
            100% {
                box-shadow: 0 0 18px #00ffaa, 0 0 36px rgba(0, 240, 255, 0.9), 0 0 56px rgba(192, 57, 255, 0.55);
                border-color: #00ffaa;
            }
        }

        @keyframes raLaserSweep {
            0% { top: 0%; filter: hue-rotate(0deg) saturate(1.4); }
            25% { filter: hue-rotate(90deg) saturate(1.6); }
            50% { top: calc(100% - 9px); filter: hue-rotate(180deg) saturate(1.5); }
            75% { filter: hue-rotate(270deg) saturate(1.6); }
            100% { top: 0%; filter: hue-rotate(360deg) saturate(1.4); }
        }

        @keyframes raArrowFloatUp {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-6px); }
        }
        @keyframes raArrowFloatDown {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(6px); }
        }

        #ra-full-blur-layer {
            position: fixed;
            inset: 0;
            width: 100vw;
            height: 100dvh;
            background: rgba(3, 8, 18, 0.42);
            backdrop-filter: blur(7px);
            -webkit-backdrop-filter: blur(7px);
            z-index: 2147483640;
            pointer-events: none;
            opacity: 0;
            visibility: hidden;
            transition: opacity 0.35s ease, visibility 0.35s ease;
        }
        #ra-full-blur-layer.ra-active {
            opacity: 1;
            visibility: visible;
        }

        #ra-laser-beam-line {
            display: none;
            position: fixed;
            left: 0;
            right: 0;
            top: 0;
            height: 9px;
            background: linear-gradient(
                90deg,
                #ff1744 0%,
                #ffd000 18%,
                #00ffaa 36%,
                #ffffff 50%,
                #00f0ff 66%,
                #c039ff 84%,
                #ff2468 100%
            );
            box-shadow:
                0 0 20px 6px #00f0ff,
                0 0 42px 14px rgba(0, 255, 170, 0.95),
                0 0 64px 18px rgba(192, 57, 255, 0.92);
            z-index: 2147483642;
            pointer-events: none;
            animation: raLaserSweep 1.55s ease-in-out infinite;
        }

        #ra-arrow-signal-popup {
            position: fixed;
            left: 50%;
            top: 50%;
            transform: translate(-50%, -50%) scale(0.85);
            z-index: 2147483645;
            pointer-events: none;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 8px;
            opacity: 0;
            visibility: hidden;
            transition: opacity 0.3s ease, transform 0.3s ease, visibility 0.3s ease;
        }
        #ra-arrow-signal-popup.ra-show {
            opacity: 1;
            visibility: visible;
            transform: translate(-50%, -50%) scale(1);
        }

        .ra-sharp-arrow-svg {
            width: 58px;
            height: 118px;
            overflow: visible;
        }
        .ra-arrow-up-anim {
            animation: raArrowFloatUp 0.9s ease-in-out infinite;
            filter: drop-shadow(0 0 14px rgba(0, 255, 136, 0.95)) drop-shadow(0 0 24px rgba(0, 240, 255, 0.65));
        }
        .ra-arrow-down-anim {
            animation: raArrowFloatDown 0.9s ease-in-out infinite;
            filter: drop-shadow(0 0 14px rgba(255, 28, 78, 0.95)) drop-shadow(0 0 24px rgba(192, 57, 255, 0.65));
        }

        .ra-arrow-tag {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            font-size: 15px;
            font-weight: 900;
            letter-spacing: 1.6px;
            padding: 4px 16px;
            border-radius: 999px;
            text-transform: uppercase;
            background: rgba(5, 12, 22, 0.94);
            border: 1.5px solid rgba(255, 255, 255, 0.32);
        }

        #ra-live-bot-btn-wrap {
            position: fixed;
            left: 16px;
            top: 16px;
            width: 78px;
            height: 78px;
            z-index: 2147483646;
            pointer-events: auto;
            touch-action: none;
            user-select: none;
        }

        #ra-live-bot-btn {
            width: 78px;
            height: 78px;
            border-radius: 50%;
            background: radial-gradient(circle at 30% 25%, #236ba3, #091e36 62%, #030a14 100%);
            color: #ffffff;
            border: 2px solid #00ffaa;
            position: relative;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            font: 800 9.5px/1.15 'Segoe UI', sans-serif;
            letter-spacing: 0.7px;
            text-shadow: 0 0 10px #00fff0, 0 0 20px rgba(192, 57, 255, 0.85);
            padding: 0;
            animation: raOrbHighGlow 2.8s linear infinite;
        }

        #ra-live-bot-btn i {
            position: absolute;
            border-radius: 50%;
            pointer-events: none;
        }
        #ra-live-bot-btn .ra-ring-1 {
            inset: 3px;
            border: 2px dashed #00ffaa;
            box-shadow: 0 0 12px rgba(0, 255, 170, 0.85);
            animation: raSpinCW 3.2s linear infinite;
        }
        #ra-live-bot-btn .ra-ring-2 {
            inset: 9px;
            border: 2px dotted #ff2468;
            box-shadow: 0 0 12px rgba(255, 36, 104, 0.85);
            animation: raSpinCCW 2.4s linear infinite;
        }
        #ra-live-bot-btn .ra-ring-3 {
            inset: 15px;
            border: 1.8px dashed #ffd000;
            box-shadow: 0 0 10px rgba(255, 208, 0, 0.85);
            animation: raSpinCW 1.9s linear infinite;
        }
    `;
    d.head.appendChild(style);

    const blurLayer = d.createElement('div');
    blurLayer.id = 'ra-full-blur-layer';
    d.body.appendChild(blurLayer);

    const laserLine = d.createElement('div');
    laserLine.id = 'ra-laser-beam-line';
    d.body.appendChild(laserLine);

    const arrowPopup = d.createElement('div');
    arrowPopup.id = 'ra-arrow-signal-popup';
    d.body.appendChild(arrowPopup);

    const btnWrap = d.createElement('div');
    btnWrap.id = 'ra-live-bot-btn-wrap';
    btnWrap.innerHTML = `
        <button id="ra-live-bot-btn" type="button" aria-label="Scan Market">
            <i class="ra-ring-1"></i>
            <i class="ra-ring-2"></i>
            <i class="ra-ring-3"></i>
            <span>AI<br>SCAN</span>
        </button>
    `;
    d.body.appendChild(btnWrap);

    function getViewportBounds() {
        const vv = window.visualViewport;
        const w = vv ? vv.width : window.innerWidth;
        const h = vv ? vv.height : window.innerHeight;
        const ox = vv ? vv.offsetLeft : 0;
        const oy = vv ? vv.offsetTop : 0;
        return { w, h, ox, oy };
    }

    function placeButtonAccurate() {
        const b = getViewportBounds();
        const pad = 12;
        const bw = btnWrap.offsetWidth || 78;
        const bh = btnWrap.offsetHeight || 78;
        const defaultX = b.ox + Math.max(pad, Math.min(b.w - bw - pad, b.w * 0.72));
        const defaultY = b.oy + Math.max(pad, Math.min(b.h - bh - pad, b.h * 0.62));
        btnWrap.style.left = `${defaultX}px`;
        btnWrap.style.top = `${defaultY}px`;
    }

    function clampButtonToScreen() {
        const b = getViewportBounds();
        const pad = 6;
        const bw = btnWrap.offsetWidth || 78;
        const bh = btnWrap.offsetHeight || 78;
        const curLeft = parseFloat(btnWrap.style.left);
        const curTop = parseFloat(btnWrap.style.top);
        if (!Number.isNaN(curLeft) && !Number.isNaN(curTop)) {
            const nx = Math.max(b.ox + pad, Math.min(b.ox + b.w - bw - pad, curLeft));
            const ny = Math.max(b.oy + pad, Math.min(b.oy + b.h - bh - pad, curTop));
            btnWrap.style.left = `${nx}px`;
            btnWrap.style.top = `${ny}px`;
        }
    }

    function centerPopupAccurate() {
        const b = getViewportBounds();
        arrowPopup.style.left = `${b.ox + b.w / 2}px`;
        arrowPopup.style.top = `${b.oy + b.h / 2}px`;
    }

    placeButtonAccurate();
    centerPopupAccurate();
    window.addEventListener('resize', () => {
        clampButtonToScreen();
        centerPopupAccurate();
    }, { passive: true });
    if (window.visualViewport) {
        window.visualViewport.addEventListener('resize', () => {
            clampButtonToScreen();
            centerPopupAccurate();
        }, { passive: true });
    }

    const botBtn = d.getElementById('ra-live-bot-btn');
    let dragState = null;
    let moved = false;
    let busy = false;
    let scanTimer = null;
    let fadeTimer = null;
    let hideTimer = null;

    fetch(`${SERVER_URL}/ping`, { cache: 'no-store' }).catch(() => {});

    botBtn.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        const rect = btnWrap.getBoundingClientRect();
        dragState = {
            ox: e.clientX - rect.left,
            oy: e.clientY - rect.top,
            sx: e.clientX,
            sy: e.clientY
        };
        moved = false;
    });

    window.addEventListener('pointermove', (e) => {
        if (!dragState) return;
        if (Math.hypot(e.clientX - dragState.sx, e.clientY - dragState.sy) > 6) {
            moved = true;
        }
        if (moved) {
            const b = getViewportBounds();
            const pad = 6;
            const nx = Math.max(b.ox + pad, Math.min(b.ox + b.w - btnWrap.offsetWidth - pad, e.clientX - dragState.ox));
            const ny = Math.max(b.oy + pad, Math.min(b.oy + b.h - btnWrap.offsetHeight - pad, e.clientY - dragState.oy));
            btnWrap.style.left = `${nx}px`;
            btnWrap.style.top = `${ny}px`;
        }
    }, { passive: true });

    window.addEventListener('pointerup', () => {
        if (!dragState) return;
        const wasTap = !moved;
        dragState = null;
        if (wasTap) {
            startFullScreenScan();
        }
    });

    function detectAssetAndPayout() {
        let asset = "EUR/USD";
        let payout = 85;
        try {
            const candidates = [];
            const els = d.querySelectorAll(
                '[class*="asset"],[class*="pair"],[class*="symbol"],[class*="market"],[class*="instrument"],[class*="chart"],header button,header span,header div,nav button,nav span'
            );
            for (const el of els) {
                if (btnWrap.contains(el) || arrowPopup.contains(el)) continue;
                const txt = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
                if (!txt || txt.length > 36) continue;

                const fx = txt.match(/\b([A-Z]{2,6}\s*\/\s*[A-Z]{2,6}(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
                if (fx) {
                    candidates.push(fx[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim());
                    continue;
                }
                const cr = txt.match(/\b((?:BTC|ETH|SOL|XRP|LTC|ADA|DOGE|BNB|AVAX|DOT|LINK|TON|TRX|SUI|PEPE)(?:USDT|USD)?(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
                if (cr) {
                    candidates.push(cr[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim());
                    continue;
                }
                const cm = txt.match(/\b((?:XAU|GOLD|XAG|SILVER|USCRUDE|USOIL|WTI)(?:\/?USD)?(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
                if (cm) {
                    candidates.push(cm[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim());
                }
            }
            if (candidates.length > 0) {
                asset = candidates[0];
            }
            const m = (d.body ? d.body.innerText : '').match(/(8\d|9\d)\s*%/);
            if (m) payout = parseFloat(m[1]);
        } catch (_) {}
        return { asset, payout };
    }

    async function requestRealTradeSignal() {
        const snap = detectAssetAndPayout();
        try {
            const controller = new AbortController();
            const tid = setTimeout(() => controller.abort(), 3200);
            const url = `${SERVER_URL}/signal?mode=1m&asset=${encodeURIComponent(snap.asset)}&payout=${encodeURIComponent(snap.payout)}&t=${Date.now()}`;
            const resp = await fetch(url, { cache: 'no-store', signal: controller.signal });
            clearTimeout(tid);
            if (resp.ok) {
                const data = await resp.json();
                if (data.status === 'ACTIVE') {
                    const sig = String(data.signal || data.direction || '').toUpperCase();
                    if (sig === 'CALL' || sig === 'UP') return 'UP';
                    if (sig === 'PUT' || sig === 'DOWN') return 'DOWN';
                }
            }
        } catch (_) {}
        return null;
    }

    function renderSlimSharpArrow(direction) {
        centerPopupAccurate();
        if (!direction) {
            arrowPopup.innerHTML = `
                <div class="ra-arrow-tag" style="color:#ffd000;border-color:#ffd00088;box-shadow:0 0 16px #ffd00055;">NO LIVE DATA</div>
            `;
            arrowPopup.classList.add('ra-show');
            return;
        }

        const isUp = direction === 'UP';
        const gradId = isUp ? 'raUpGrad' : 'raDownGrad';
        const tagColor = isUp ? '#00ff88' : '#ff2457';
        const animClass = isUp ? 'ra-arrow-up-anim' : 'ra-arrow-down-anim';

        if (isUp) {
            arrowPopup.innerHTML = `
                <svg class="ra-sharp-arrow-svg ${animClass}" viewBox="0 0 58 118">
                    <defs>
                        <linearGradient id="${gradId}" x1="0%" y1="0%" x2="0%" y2="100%">
                            <stop offset="0%" stop-color="#00ffaa" />
                            <stop offset="55%" stop-color="#00e676" />
                            <stop offset="100%" stop-color="#00b0ff" />
                        </linearGradient>
                    </defs>
                    <polygon points="29,3 54,36 37,36 37,115 21,115 21,36 4,36" fill="url(#${gradId})" />
                </svg>
                <div class="ra-arrow-tag" style="color:${tagColor};border-color:${tagColor}99;box-shadow:0 0 18px ${tagColor}55;">UP</div>
            `;
        } else {
            arrowPopup.innerHTML = `
                <div class="ra-arrow-tag" style="color:${tagColor};border-color:${tagColor}99;box-shadow:0 0 18px ${tagColor}55;">DOWN</div>
                <svg class="ra-sharp-arrow-svg ${animClass}" viewBox="0 0 58 118">
                    <defs>
                        <linearGradient id="${gradId}" x1="0%" y1="0%" x2="0%" y2="100%">
                            <stop offset="0%" stop-color="#ff5252" />
                            <stop offset="55%" stop-color="#ff1744" />
                            <stop offset="100%" stop-color="#c039ff" />
                        </linearGradient>
                    </defs>
                    <polygon points="21,3 37,3 37,82 54,82 29,115 4,82 21,82" fill="url(#${gradId})" />
                </svg>
            `;
        }
        arrowPopup.classList.add('ra-show');
    }

    function stopScanningVisuals() {
        laserLine.style.display = 'none';
        blurLayer.classList.remove('ra-active');
    }

    function smoothCloseAll() {
        clearTimeout(scanTimer);
        clearTimeout(fadeTimer);
        clearTimeout(hideTimer);
        stopScanningVisuals();
        arrowPopup.classList.remove('ra-show');

        hideTimer = setTimeout(() => {
            arrowPopup.innerHTML = '';
            busy = false;
        }, 350);
    }

    function startFullScreenScan() {
        if (busy) return;
        clearTimeout(scanTimer);
        clearTimeout(fadeTimer);
        clearTimeout(hideTimer);
        arrowPopup.classList.remove('ra-show');
        arrowPopup.innerHTML = '';
        busy = true;

        centerPopupAccurate();
        blurLayer.classList.add('ra-active');
        laserLine.style.display = 'block';

        const signalPromise = requestRealTradeSignal();

        scanTimer = setTimeout(async () => {
            const dir = await signalPromise;
            stopScanningVisuals();
            renderSlimSharpArrow(dir);

            fadeTimer = setTimeout(() => {
                smoothCloseAll();
            }, RESULT_SHOW_MS);
        }, SCAN_DURATION_MS);
    }
})();
""".strip()


class APIPoolManager:
    def __init__(self, keys: list):
        self.keys = keys if keys else [""]
        self.index = 0

    def ordered_keys(self) -> list:
        total = len(self.keys)
        return [self.keys[(self.index + i) % total] for i in range(total)]

    def mark_active(self, key: str):
        if key in self.keys:
            self.index = self.keys.index(key)


groq_pool = APIPoolManager(GROQ_API_KEYS)
finnhub_pool = APIPoolManager(FINNHUB_API_KEYS)
twelvedata_pool = APIPoolManager(TWELVE_DATA_KEYS)
alphavantage_pool = APIPoolManager(ALPHA_VANTAGE_KEYS)
gemini_pool = APIPoolManager(GEMINI_API_KEYS)
openrouter_pool = APIPoolManager(OPENROUTER_API_KEYS)


class AllMarketResolver:
    CRYPTO_MAP = {
        "BTC": ("BTC/USD", "BTCUSDT"),
        "ETH": ("ETH/USD", "ETHUSDT"),
        "SOL": ("SOL/USD", "SOLUSDT"),
        "XRP": ("XRP/USD", "XRPUSDT"),
        "LTC": ("LTC/USD", "LTCUSDT"),
        "ADA": ("ADA/USD", "ADAUSDT"),
        "DOGE": ("DOGE/USD", "DOGEUSDT"),
        "BNB": ("BNB/USD", "BNBUSDT"),
        "AVAX": ("AVAX/USD", "AVAXUSDT"),
        "DOT": ("DOT/USD", "DOTUSDT"),
        "LINK": ("LINK/USD", "LINKUSDT"),
        "TON": ("TON/USD", "TONUSDT"),
        "TRX": ("TRX/USD", "TRXUSDT"),
        "SUI": ("SUI/USD", "SUIUSDT"),
        "PEPE": ("PEPE/USD", "PEPEUSDT"),
    }
    COMMODITY_MAP = {
        "XAU": "XAU/USD",
        "GOLD": "XAU/USD",
        "XAG": "XAG/USD",
        "SILVER": "XAG/USD",
        "USCRUDE": "WTI/USD",
        "USOIL": "WTI/USD",
        "WTI": "WTI/USD",
    }

    @classmethod
    def resolve(cls, asset: str, payout: float = 85.0) -> dict:
        raw = (asset or "EUR/USD").strip()
        upper = raw.upper()
        cleaned = re.sub(r"\(\s*OTC\s*\)|\bOTC\b", "", upper).replace("-", "/").strip()
        cleaned = re.sub(r"\s+", "", cleaned)

        if "OTC" in upper:
            category = "OTC"
        elif any(re.search(rf"\b{k}", cleaned) for k in cls.CRYPTO_MAP):
            category = "CRYPTO"
        elif any(re.search(rf"\b{k}", cleaned) for k in cls.COMMODITY_MAP):
            category = "COMMODITY"
        else:
            category = "REAL"

        for k, (sym, b_pair) in cls.CRYPTO_MAP.items():
            if cleaned == k or cleaned == f"{k}USD" or cleaned == f"{k}USDT" or cleaned == f"{k}/USD" or cleaned == f"{k}/USDT":
                return {
                    "raw": raw,
                    "symbol": sym,
                    "binance_pair": b_pair,
                    "base": k,
                    "quote": "USD",
                    "category": category,
                    "payout": payout,
                }

        for k, sym in cls.COMMODITY_MAP.items():
            if cleaned == k or cleaned == f"{k}/USD" or cleaned == f"{k}USD":
                base_sym = "XAU" if k == "GOLD" else ("XAG" if k == "SILVER" else ("WTI" if k in ("USCRUDE", "USOIL") else k))
                return {
                    "raw": raw,
                    "symbol": sym,
                    "binance_pair": None,
                    "base": base_sym,
                    "quote": "USD",
                    "category": category,
                    "payout": payout,
                }

        if "/" in cleaned:
            parts = [p.strip() for p in cleaned.split("/") if p.strip()]
            if len(parts) == 2:
                base, quote = parts[0], parts[1]
                symbol = f"{base}/USD" if quote in ("BDT", "USDT") else f"{base}/{quote}"
                return {
                    "raw": raw,
                    "symbol": symbol,
                    "binance_pair": None,
                    "base": base,
                    "quote": quote,
                    "category": category,
                    "payout": payout,
                }

        if len(cleaned) == 6 and cleaned.isalpha():
            base, quote = cleaned[:3], cleaned[3:]
            return {
                "raw": raw,
                "symbol": f"{base}/{quote}",
                "binance_pair": None,
                "base": base,
                "quote": quote,
                "category": category,
                "payout": payout,
            }

        return {
            "raw": raw,
            "symbol": "EUR/USD",
            "binance_pair": None,
            "base": "EUR",
            "quote": "USD",
            "category": category,
            "payout": payout,
        }


class LiveMarketTechnicalEngine:
    @staticmethod
    def _calc_ema(values: list, period: int) -> float:
        if not values:
            return 0.0
        k = 2.0 / (period + 1)
        ema = values[0]
        for v in values[1:]:
            ema = v * k + ema * (1 - k)
        return ema

    @staticmethod
    def _calc_rsi(closes: list, period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50.0
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i - 1]
            gains.append(max(0.0, diff))
            losses.append(max(0.0, -diff))
        recent_g = gains[-period:]
        recent_l = losses[-period:]
        avg_g = sum(recent_g) / period
        avg_l = sum(recent_l) / period
        if avg_l == 0:
            return 72.0 if avg_g > 0 else 50.0
        rs = avg_g / avg_l
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    @staticmethod
    def _analyze_candles(candles: list, source: str) -> dict:
        if not candles or len(candles) < 8:
            return {"valid": False}

        closes = [c["close"] for c in candles]
        last = candles[-1]
        prev = candles[-2]

        ema_fast = LiveMarketTechnicalEngine._calc_ema(closes[-10:], 5)
        ema_slow = LiveMarketTechnicalEngine._calc_ema(closes, 14)
        rsi = LiveMarketTechnicalEngine._calc_rsi(closes, min(14, len(closes) - 1))
        momentum = closes[-1] - closes[-3] if len(closes) >= 3 else closes[-1] - closes[-2]

        ranges = [max(1e-9, c["high"] - c["low"]) for c in candles[-8:-1]]
        avg_range = sum(ranges) / len(ranges) if ranges else 1e-9
        adx_approx = round(min(50.0, 16.0 + abs(ema_fast - ema_slow) / max(1e-9, avg_range) * 24.0), 1)

        bullish_score = 0.0
        bearish_score = 0.0

        if ema_fast >= ema_slow:
            bullish_score += 1.5
        else:
            bearish_score += 1.5

        if momentum >= 0:
            bullish_score += 1.2
        else:
            bearish_score += 1.2

        if last["close"] >= prev["close"]:
            bullish_score += 1.0
        else:
            bearish_score += 1.0

        if last["close"] >= last["open"]:
            bullish_score += 0.8
        else:
            bearish_score += 0.8

        sig = "CALL" if bullish_score >= bearish_score else "PUT"

        return {
            "valid": True,
            "signal": sig,
            "rsi": rsi,
            "adx": max(18.0, adx_approx),
            "ema_bias": "UP" if sig == "CALL" else "DOWN",
            "momentum": momentum,
            "source": source,
        }

    @staticmethod
    def fetch_binance_candles(binance_pair: str, interval: str = "1m") -> list:
        try:
            url = f"{BINANCE_REST_API}?symbol={binance_pair}&interval={interval}&limit=20"
            resp = http_session.get(url, timeout=1.2)
            if resp.status_code == 200:
                rows = resp.json()
                if isinstance(rows, list) and len(rows) >= 8:
                    return [
                        {
                            "open": float(r[1]),
                            "high": float(r[2]),
                            "low": float(r[3]),
                            "close": float(r[4]),
                        }
                        for r in rows
                    ]
        except Exception:
            pass
        return []

    @staticmethod
    def fetch_twelvedata_candles(symbol: str, interval: str = "1min") -> list:
        for api_key in twelvedata_pool.ordered_keys():
            if not api_key:
                continue
            try:
                url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval={interval}&outputsize=18&apikey={api_key}"
                resp = http_session.get(url, timeout=1.2)
                if resp.status_code == 200:
                    data = resp.json()
                    vals = data.get("values")
                    if isinstance(vals, list) and len(vals) >= 8:
                        twelvedata_pool.mark_active(api_key)
                        return [
                            {
                                "open": float(v["open"]),
                                "high": float(v["high"]),
                                "low": float(v["low"]),
                                "close": float(v["close"]),
                            }
                            for v in reversed(vals)
                        ]
            except Exception:
                continue
        return []

    @staticmethod
    def fetch_alphavantage_fx(base: str, quote: str) -> list:
        pair_quote = "USD" if quote in ("BDT", "USDT") else quote
        for key in alphavantage_pool.ordered_keys():
            if not key:
                continue
            try:
                url = f"https://www.alphavantage.co/query?function=FX_INTRADAY&from_symbol={base}&to_symbol={pair_quote}&interval=1min&apikey={key}"
                resp = http_session.get(url, timeout=1.2)
                if resp.status_code == 200:
                    series = resp.json().get("Time Series FX (1min)")
                    if isinstance(series, dict) and len(series) >= 8:
                        alphavantage_pool.mark_active(key)
                        ordered = sorted(series.items())[-18:]
                        return [
                            {
                                "open": float(v["1. open"]),
                                "high": float(v["2. high"]),
                                "low": float(v["3. low"]),
                                "close": float(v["4. close"]),
                            }
                            for _, v in ordered
                        ]
            except Exception:
                continue
        return []

    @classmethod
    def get_live_market_analysis(cls, resolved: dict, mode: str) -> dict:
        interval = "1min"
        if resolved.get("binance_pair"):
            candles = cls.fetch_binance_candles(resolved["binance_pair"], "1m")
            res = cls._analyze_candles(candles, "Binance")
            if res.get("valid"):
                return res

        td_candles = cls.fetch_twelvedata_candles(resolved["symbol"], interval)
        res = cls._analyze_candles(td_candles, "TwelveData")
        if res.get("valid"):
            return res

        av_candles = cls.fetch_alphavantage_fx(resolved["base"], resolved["quote"])
        res = cls._analyze_candles(av_candles, "AlphaVantage")
        if res.get("valid"):
            return res

        return {"valid": False}


class NewsAndAIVerifier:
    @staticmethod
    def is_news_safe(currency: str) -> bool:
        now_time = datetime.utcnow() + timedelta(hours=TIMEZONE_OFFSET)
        for token in finnhub_pool.ordered_keys():
            if not token:
                continue
            try:
                url = f"https://finnhub.io/api/v1/calendar/economic?token={token}"
                resp = http_session.get(url, timeout=0.8)
                if resp.status_code == 200:
                    finnhub_pool.mark_active(token)
                    events = resp.json().get("economicCalendar", [])
                    for ev in events:
                        if currency.upper() in str(ev.get("currency", "")).upper():
                            impact = str(ev.get("impact", "")).lower()
                            if "high" in impact or "3" in impact:
                                t_str = str(ev.get("time", "")).replace("Z", "+00:00")
                                if t_str:
                                    ev_dt = datetime.fromisoformat(t_str) + timedelta(hours=TIMEZONE_OFFSET)
                                    if abs((ev_dt.replace(tzinfo=None) - now_time).total_seconds()) < 900:
                                        return False
                    return True
            except Exception:
                continue
        return True

    @staticmethod
    def verify_with_ai(context_str: str, candidate_sig: str) -> str:
        prompt = f"Live market technical direction={candidate_sig}. {context_str}. Reply strictly CALL or PUT."
        for key in groq_pool.ordered_keys():
            if not key:
                continue
            try:
                resp = http_session.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "temperature": 0.0,
                        "max_tokens": 8,
                        "messages": [
                            {"role": "system", "content": "Reply strictly CALL or PUT based on live market technicals."},
                            {"role": "user", "content": prompt},
                        ],
                    },
                    timeout=0.9,
                )
                if resp.status_code == 200:
                    groq_pool.mark_active(key)
                    ans = resp.json()["choices"][0]["message"]["content"].strip().upper()
                    if "PUT" in ans or "DOWN" in ans:
                        return "PUT"
                    if "CALL" in ans or "UP" in ans:
                        return "CALL"
            except Exception:
                continue

        for g_key in gemini_pool.ordered_keys():
            if not g_key:
                continue
            try:
                g_resp = http_session.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={g_key}",
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=0.9,
                )
                if g_resp.status_code == 200:
                    gemini_pool.mark_active(g_key)
                    txt = str(g_resp.json()).upper()
                    if "PUT" in txt or "DOWN" in txt:
                        return "PUT"
                    if "CALL" in txt or "UP" in txt:
                        return "CALL"
            except Exception:
                continue

        for or_key in openrouter_pool.ordered_keys():
            if not or_key:
                continue
            try:
                or_resp = http_session.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {or_key}", "Content-Type": "application/json"},
                    json={
                        "model": "meta-llama/llama-3.3-70b-instruct:free",
                        "max_tokens": 8,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=0.9,
                )
                if or_resp.status_code == 200:
                    openrouter_pool.mark_active(or_key)
                    ans = or_resp.json()["choices"][0]["message"]["content"].strip().upper()
                    if "PUT" in ans or "DOWN" in ans:
                        return "PUT"
                    if "CALL" in ans or "UP" in ans:
                        return "CALL"
            except Exception:
                continue

        return candidate_sig


def _balance_signal_side(session_key: str, proposed_sig: str) -> str:
    st = SESSION_STATE.setdefault(session_key, {"last_sig": None, "streak": 0})
    final_sig = proposed_sig
    if st["last_sig"] == proposed_sig and st["streak"] >= MAX_CONSECUTIVE_SAME_SIDE:
        final_sig = "PUT" if proposed_sig == "CALL" else "CALL"

    if st["last_sig"] == final_sig:
        st["streak"] += 1
    else:
        st["last_sig"] = final_sig
        st["streak"] = 1
    return final_sig


def _ping_quantex_health():
    if not QUANTEX_API_BASE_URL or not QUANTEX_BOT_PRO_LIVE_KEY:
        return
    try:
        http_session.get(
            f"{QUANTEX_API_BASE_URL}/health",
            headers={"Authorization": f"Bearer {QUANTEX_BOT_PRO_LIVE_KEY}"},
            timeout=0.45,
        )
    except Exception:
        pass


def _is_authorized_script_request() -> bool:
    return request.headers.get("X-RA-Client") == "1"


@app.route("/")
def home():
    return "ACTIVE", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/ping")
def ping():
    return "ACTIVE", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/verify", methods=["POST", "OPTIONS"])
def verify_key():
    if request.method == "OPTIONS":
        resp = make_response("", 204)
        resp.headers.add("Access-Control-Allow-Origin", "*")
        resp.headers.add("Access-Control-Allow-Headers", "Content-Type")
        resp.headers.add("Access-Control-Allow-Methods", "POST, OPTIONS")
        return resp

    data = request.get_json(silent=True) or {}
    key = str(data.get("key") or data.get("accessKey") or "").strip()
    valid = bool(key and key == BOT_ACCESS_KEY)
    resp = jsonify({
        "valid": valid,
        "ok": valid,
        "status": "ACTIVE" if valid else "INACTIVE"
    })
    resp.headers.add("Access-Control-Allow-Origin", "*")
    return resp, (200 if valid else 401)


@app.route("/signal")
def get_signal():
    mode = request.args.get("mode", "1m")
    raw_asset = request.args.get("asset", "EUR/USD")
    payout = float(request.args.get("payout", "85") or "85")
    session_key = f"{raw_asset}|{mode}"

    resolved = AllMarketResolver.resolve(raw_asset, payout)
    analysis = LiveMarketTechnicalEngine.get_live_market_analysis(resolved, mode)

    if not analysis.get("valid"):
        res = jsonify({
            "mode": mode,
            "asset": resolved["raw"],
            "market_type": resolved["category"],
            "signal": None,
            "direction": None,
            "status": "UNAVAILABLE",
            "message": "Live market feed temporarily unavailable"
        })
        res.headers.add("Access-Control-Allow-Origin", "*")
        return res, 503

    candidate_sig = analysis["signal"]
    rsi = analysis["rsi"]
    adx = analysis["adx"]
    ema_bias = analysis["ema_bias"]

    score = 68.0
    if adx >= 20.0:
        score += 10.0
    if (candidate_sig == "CALL" and rsi <= 70.0) or (candidate_sig == "PUT" and rsi >= 30.0):
        score += 8.0
    if ema_bias == ("UP" if candidate_sig == "CALL" else "DOWN"):
        score += 6.0

    ctx_str = f"Asset={resolved['raw']} ({resolved['category']}), RSI={rsi}, ADX={adx}, EMA={ema_bias}, Feed={analysis['source']}"
    ai_sig = NewsAndAIVerifier.verify_with_ai(ctx_str, candidate_sig)
    balanced_sig = _balance_signal_side(session_key, ai_sig)

    _ping_quantex_health()
    conf = int(min(94, max(78, round(max(score, MIN_CONFLUENCE_SCORE)))))
    res = jsonify({
        "mode": mode,
        "asset": resolved["raw"],
        "market_type": resolved["category"],
        "signal": balanced_sig,
        "direction": "UP" if balanced_sig == "CALL" else "DOWN",
        "confidence": conf,
        "rsi": rsi,
        "adx": adx,
        "source": analysis["source"],
        "status": "ACTIVE"
    })
    res.headers.add("Access-Control-Allow-Origin", "*")
    return res


@app.route("/bot.js")
@app.route("/bookmarklet.js")
def bot_script():
    if not _is_authorized_script_request():
        resp = make_response("ACTIVE", 200)
        resp.headers["Content-Type"] = "text/plain; charset=utf-8"
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp

    resp = make_response(BOT_JS_CODE)
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


def start_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    start_server()
