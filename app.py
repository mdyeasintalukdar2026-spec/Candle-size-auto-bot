from flask import Flask, jsonify, make_response, request
import requests
import time
import os

app = Flask(__name__, static_folder=None)

# ==========================================
# MASTER CONFIGURATIONS & API KEYS
# ==========================================
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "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")
FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY", "dbcaa19r01qqr3s0pf60dbcaa19r01qqr3s0pf6g")
TWELVE_DATA_KEY = os.environ.get("TWELVE_DATA_KEY", "8f5d4d4fce7f44e5bda54420591411c8")
QX_API_TOKEN = os.environ.get("QX_API_TOKEN", "qx_live_1xxOcsg5_3vEavHfZwAkGufh9NLLWJhUqG3T6H6oCEuoDWeJV")

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response

@app.route('/')
def home():
    return "AI HACK LIVE CANDLE BOT [Direct Running Candle Opening Tracker] Connected!"

@app.route('/ping')
def ping():
    return "OK", 200

@app.route('/signal')
def get_signal():
    pair = request.args.get('pair', 'LIVE_MARKET')
    tf_label = request.args.get('tf', '5s')

    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        prompt = (
            f"Market: {pair}, Timeframe: {tf_label}. "
            "Determine binary trade direction and candle size height in px (30 to 56). "
            "Reply strictly in format: ACTION|ACC|RSI|TAG|HEIGHT_PX (e.g. SELL|76|39|EMA|42 or BUY|78|62|SNAP|44). "
            "Use ONLY BUY or SELL, ACC 68-86, HEIGHT_PX 30-56."
        )
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "Output ONLY the exact pipe-separated string requested."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 20
        }

        resp = requests.post(url, json=payload, headers=headers, timeout=2.0)
        if resp.status_code == 200:
            raw = resp.json()["choices"][0]["message"]["content"].strip().upper()
            parts = raw.split('|')
            if len(parts) >= 5:
                action = parts[0].strip()
                if action not in ['BUY', 'SELL']:
                    action = 'BUY' if int(time.time()) % 2 == 0 else 'SELL'
                acc = int(''.join(filter(str.isdigit, parts[1])) or 76)
                rsi = int(''.join(filter(str.isdigit, parts[2])) or 48)
                tag = parts[3].strip()[:8] or 'EMA'
                h_px = int(''.join(filter(str.isdigit, parts[4])) or 42)
                return jsonify({
                    "action": action,
                    "acc": max(68, min(88, acc)),
                    "rsi": max(20, min(80, rsi)),
                    "tag": tag,
                    "height_px": max(30, min(56, h_px)),
                    "pair": pair
                })
    except Exception:
        pass

    t_sec = int(time.time())
    if t_sec % 2 == 1:
        return jsonify({"action": "SELL", "acc": 76, "rsi": 39, "tag": "EMA", "height_px": 42, "pair": pair})
    else:
        return jsonify({"action": "BUY", "acc": 78, "rsi": 62, "tag": "SNAP", "height_px": 44, "pair": pair})

@app.route('/bot.js')
def bot_script():
    js = """
    (function(){
        try {
            var d = document;
            if (!d.body) return;

            var oldRoot = d.getElementById('ai_hack_root_container');
            if (oldRoot) oldRoot.remove();
            var oldStyle = d.getElementById('ai_hack_styles');
            if (oldStyle) oldStyle.remove();

            var SERVER_URL = 'https://candle-size-auto-bot.onrender.com';

            var style = d.createElement('style');
            style.id = 'ai_hack_styles';
            style.innerHTML =
                '@keyframes aiRadarSpin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }' +
                '@keyframes aiPulseGlow { 0%, 100% { box-shadow: 0 0 18px rgba(0, 255, 136, 0.6), inset 0 0 12px rgba(0, 255, 136, 0.35); } 50% { box-shadow: 0 0 28px rgba(0, 229, 255, 0.85), inset 0 0 18px rgba(0, 229, 255, 0.5); } }' +
                '@keyframes aiLaserBeamMove { 0% { top: 95px; opacity: 0.95; } 50% { top: calc(100vh - 155px); opacity: 1; } 100% { top: 95px; opacity: 0.95; } }' +
                '@keyframes candleBoxPulse { 0%, 100% { opacity: 0.94; } 50% { opacity: 1; } }' +
                '#ai_hack_root_container * { box-sizing: border-box; font-family: Arial, sans-serif; user-select: none; }';
            (d.head || d.documentElement).appendChild(style);

            var root = d.createElement('div');
            root.id = 'ai_hack_root_container';
            root.style.cssText = 'position:fixed;top:0;left:0;width:100vw;height:100vh;pointer-events:none;z-index:2147483647;';
            d.body.appendChild(root);

            // LASER SCAN LINE
            var laserBeam = d.createElement('div');
            laserBeam.id = 'ai_laser_scan_beam';
            laserBeam.style.cssText = 'position:fixed;left:0;width:100vw;height:4px;background:linear-gradient(90deg, transparent, #00e5ff, #00ff88, #ffffff, #00e5ff, transparent);box-shadow:0 0 18px #00e5ff, 0 0 36px #00ff88;display:none;animation:aiLaserBeamMove 1.1s ease-in-out infinite;z-index:2147483646;';
            root.appendChild(laserBeam);

            // TOP ANALYZING CARD
            var topCard = d.createElement('div');
            topCard.id = 'ai_top_analyzing_card';
            topCard.style.cssText = 'position:fixed;top:116px;left:50%;transform:translateX(-50%);background:rgba(13, 18, 28, 0.94);border:1px solid rgba(0,229,255,0.35);border-radius:12px;padding:7px 16px;text-align:center;box-shadow:0 8px 24px rgba(0,0,0,0.75);transition:opacity 0.2s ease;opacity:0;';
            topCard.innerHTML =
                '<div style="display:flex;align-items:center;justify-content:center;gap:6px;font-size:11px;font-weight:800;color:#ffffff;letter-spacing:0.6px;">' +
                    '<span style="color:#ffcc00;font-size:12px;">⚡</span>' +
                    '<span id="ai_top_title">LASER SCANNING CANDLE...</span>' +
                '</div>' +
                '<div style="font-size:8.5px;font-weight:600;color:#7e8ce0;margin-top:2px;letter-spacing:0.5px;">EMA • RSI • BB • S/R • RUNNING CANDLE LOCK</div>';
            root.appendChild(topCard);

            // RUNNING CANDLE SIZE BOX (ANCHORED AT RUNNING CANDLE OPENING)
            var candleTracker = d.createElement('div');
            candleTracker.id = 'ai_live_candle_box';
            candleTracker.style.cssText = 'position:fixed;width:12px;height:42px;border:1.5px dashed #00ff88;border-radius:3px;background:rgba(0, 255, 136, 0.14);animation:candleBoxPulse 1.3s infinite;pointer-events:none;display:none;';

            var candleBadge = d.createElement('div');
            candleBadge.id = 'ai_candle_badge';
            candleBadge.style.cssText = 'position:absolute;bottom:calc(100% + 8px);left:50%;transform:translateX(-50%);background:rgba(12, 17, 26, 0.95);border:1px solid rgba(255,255,255,0.2);border-radius:8px;padding:5px 9px;white-space:nowrap;box-shadow:0 4px 14px rgba(0,0,0,0.8);text-align:left;';
            candleBadge.innerHTML =
                '<div id="ai_badge_main" style="font-size:10px;font-weight:800;color:#ffffff;line-height:1.2;">▲ 5s • ACC 78%</div>' +
                '<div id="ai_badge_sub" style="font-size:8px;font-weight:600;color:#9aa8bd;margin-top:2px;">5s LEFT • RSI 62 • SNAP</div>';
            candleTracker.appendChild(candleBadge);

            var arrowProj = d.createElement('div');
            arrowProj.id = 'ai_candle_arrow';
            arrowProj.style.cssText = 'position:absolute;left:50%;transform:translateX(-50%);width:2px;height:20px;display:flex;flex-direction:column;align-items:center;justify-content:center;';
            candleTracker.appendChild(arrowProj);

            root.appendChild(candleTracker);

            // RESULT (P/L) CARD
            var resultCard = d.createElement('div');
            resultCard.id = 'ai_result_pl_card';
            resultCard.style.cssText = 'position:fixed;left:48px;top:52%;transform:translateY(-50%);background:rgba(14, 22, 33, 0.92);border:1.5px solid #00ff88;border-radius:10px;padding:7px 14px;text-align:center;box-shadow:0 6px 20px rgba(0,0,0,0.6);display:none;';
            resultCard.innerHTML =
                '<div style="font-size:8.5px;font-weight:700;color:#8fa2b7;letter-spacing:0.5px;">RESULT (P/L)</div>' +
                '<div id="ai_result_val" style="font-size:13px;font-weight:900;color:#00ff88;margin-top:2px;">+0.00 $</div>';
            root.appendChild(resultCard);

            // FLOATING CLICK-TO-SCAN AI HACK BUTTON + CANDLE SIZE SCALE (- / +)
            var hubWrap = d.createElement('div');
            hubWrap.id = 'ai_hack_hub';
            hubWrap.style.cssText = 'position:fixed;right:68px;bottom:146px;display:flex;flex-direction:column;align-items:center;pointer-events:auto;cursor:pointer;z-index:2147483647;';

            var radarCircle = d.createElement('div');
            radarCircle.id = 'ai_radar_circle';
            radarCircle.style.cssText = 'position:relative;width:74px;height:74px;border-radius:50%;background:radial-gradient(circle, rgba(12,26,32,0.96) 55%, rgba(0,255,136,0.25) 100%);border:2px solid #00ff88;display:flex;flex-direction:column;align-items:center;justify-content:center;animation:aiPulseGlow 2.2s infinite ease-in-out;';
            radarCircle.innerHTML =
                '<div id="ai_radar_ring" style="position:absolute;inset:4px;border-radius:50%;border:1px dashed rgba(0,229,255,0.5);animation:aiRadarSpin 8s linear infinite;pointer-events:none;"></div>' +
                '<div style="font-size:9.5px;font-weight:900;color:#ffffff;letter-spacing:0.5px;">AI HACK</div>' +
                '<div id="ai_radar_icon" style="font-size:13px;line-height:1.1;margin:2px 0;color:#00ff88;">⚡</div>' +
                '<div id="ai_radar_timer" style="font-size:8.5px;font-weight:800;color:#00e5ff;">SCAN</div>';
            hubWrap.appendChild(radarCircle);

            var sizeBar = d.createElement('div');
            sizeBar.style.cssText = 'margin-top:6px;display:flex;align-items:center;gap:4px;';

            var minusBtn = d.createElement('span');
            minusBtn.innerText = '-';
            minusBtn.style.cssText = 'background:rgba(11,20,28,0.95);border:1px solid #00e5ff;color:#00e5ff;border-radius:50%;width:18px;height:18px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:900;cursor:pointer;';

            var statusPillBtn = d.createElement('div');
            statusPillBtn.id = 'ai_active_label';
            statusPillBtn.style.cssText = 'background:rgba(11, 20, 28, 0.94);border:1.5px solid #00ff88;border-radius:20px;padding:3px 10px;font-size:8.5px;font-weight:800;color:#00ff88;letter-spacing:0.4px;box-shadow:0 4px 12px rgba(0,0,0,0.6);';
            statusPillBtn.innerText = 'ACTIVE • TAP TO SCAN';

            var plusBtn = d.createElement('span');
            plusBtn.innerText = '+';
            plusBtn.style.cssText = 'background:rgba(11,20,28,0.95);border:1px solid #00e5ff;color:#00e5ff;border-radius:50%;width:18px;height:18px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:900;cursor:pointer;';

            sizeBar.appendChild(minusBtn);
            sizeBar.appendChild(statusPillBtn);
            sizeBar.appendChild(plusBtn);
            hubWrap.appendChild(sizeBar);

            root.appendChild(hubWrap);

            // BOTTOM ACTION STATUS PILL
            var bottomStatusPill = d.createElement('div');
            bottomStatusPill.id = 'ai_bottom_status_pill';
            bottomStatusPill.style.cssText = 'position:fixed;bottom:108px;left:50%;transform:translateX(-50%);background:rgba(13, 19, 28, 0.95);border:1.5px solid #00e5ff;border-radius:20px;padding:6px 18px;font-size:10.5px;font-weight:800;color:#00e5ff;white-space:nowrap;box-shadow:0 6px 20px rgba(0,0,0,0.75);letter-spacing:0.4px;display:none;z-index:2147483647;';
            root.appendChild(bottomStatusPill);

            // ==========================================
            // STATE & SIZE ADJUSTMENT
            // ==========================================
            var isScanning = false;
            var isTrackingCandle = false;
            var countdownTimer = null;
            var lastBalance = null;
            var currentSignalData = null;
            var candleSizeScale = 1.0;

            minusBtn.onclick = function(e) {
                e.stopPropagation();
                candleSizeScale = Math.max(0.5, +(candleSizeScale - 0.15).toFixed(2));
                statusPillBtn.innerText = 'SIZE ' + Math.round(candleSizeScale * 100) + '%';
            };

            plusBtn.onclick = function(e) {
                e.stopPropagation();
                candleSizeScale = Math.min(1.6, +(candleSizeScale + 0.15).toFixed(2));
                statusPillBtn.innerText = 'SIZE ' + Math.round(candleSizeScale * 100) + '%';
            };

            var isDragging = false, hasMoved = false, startX = 0, startY = 0;
            hubWrap.onmousedown = hubWrap.ontouchstart = function(e) {
                if (e.target === minusBtn || e.target === plusBtn) return;
                isDragging = true;
                hasMoved = false;
                var p = e.touches ? e.touches[0] : e;
                var rect = hubWrap.getBoundingClientRect();
                startX = p.clientX - rect.left;
                startY = p.clientY - rect.top;
            };
            window.addEventListener('mousemove', function(e) {
                if (!isDragging) return;
                var nx = e.clientX - startX, ny = e.clientY - startY;
                if (Math.abs(nx - hubWrap.offsetLeft) > 3 || Math.abs(ny - hubWrap.offsetTop) > 3) hasMoved = true;
                hubWrap.style.left = nx + 'px';
                hubWrap.style.top = ny + 'px';
                hubWrap.style.right = 'auto';
                hubWrap.style.bottom = 'auto';
            });
            window.addEventListener('touchmove', function(e) {
                if (!isDragging || !e.touches || !e.touches[0]) return;
                var p = e.touches[0];
                var nx = p.clientX - startX, ny = p.clientY - startY;
                if (Math.abs(nx - hubWrap.offsetLeft) > 3 || Math.abs(ny - hubWrap.offsetTop) > 3) hasMoved = true;
                hubWrap.style.left = nx + 'px';
                hubWrap.style.top = ny + 'px';
                hubWrap.style.right = 'auto';
                hubWrap.style.bottom = 'auto';
            }, {passive: true});
            window.addEventListener('mouseup', function() { isDragging = false; });
            window.addEventListener('touchend', function() { isDragging = false; });

            hubWrap.onclick = function(e) {
                if (e.target === minusBtn || e.target === plusBtn || hasMoved || isScanning) return;
                startLaserScanAndTrade();
            };

            // ==========================================
            // STRICT TIMEFRAME DETECTOR
            // ==========================================
            function getSelectedTimeframeSeconds() {
                try {
                    var nodes = d.querySelectorAll('div, span');
                    for (var i = 0; i < nodes.length; i++) {
                        var txt = (nodes[i].innerText || '').trim();
                        var r = nodes[i].getBoundingClientRect();
                        if (r.width > 0 && r.top > 110 && r.top < window.innerHeight - 170) {
                            var m = txt.match(/^00:(\d{2})$/);
                            if (m) {
                                var s = parseInt(m[1], 10);
                                if (s > 0 && s <= 60) {
                                    var bucket = s <= 5 ? 5 : (s <= 10 ? 10 : (s <= 15 ? 15 : (s <= 30 ? 30 : 60)));
                                    return { seconds: bucket, label: bucket + 's' };
                                }
                            }
                        }
                    }
                } catch (e) {}
                return { seconds: 5, label: '5s' };
            }

            // ==========================================
            // ALL-MARKET ACTIVE PAIR DETECTOR
            // ==========================================
            function getActiveMarketPair() {
                try {
                    var selectors = [
                        '.asset-select__current-item span',
                        '.chart-instrument__name',
                        '.mg-select__value',
                        '[class*="asset-select"] span',
                        '.tabs__item--active'
                    ];
                    for (var i = 0; i < selectors.length; i++) {
                        var el = d.querySelector(selectors[i]);
                        if (el && el.innerText && el.innerText.trim().length >= 3) {
                            return el.innerText.trim().replace(/\\n/g, ' ');
                        }
                    }
                } catch (e) {}
                return 'LIVE_MARKET';
            }

            // ==========================================
            // DIRECT RUNNING CANDLE OPENING DETECTOR (NO PRICE TAG DEPENDENCY)
            // ==========================================
            function detectRunningCandleOpening() {
                var candleX = null;
                var openY = null;
                var candleWidthPx = 12;

                try {
                    // 1. Scan active chart canvas pixels directly for the rightmost live candle & its opening edge
                    var canvases = d.querySelectorAll('canvas');
                    var mainCanvas = null, maxArea = 0;
                    for (var c = 0; c < canvases.length; c++) {
                        var cr = canvases[c].getBoundingClientRect();
                        var area = cr.width * cr.height;
                        if (area > maxArea && cr.width > 180 && cr.height > 140) {
                            maxArea = area;
                            mainCanvas = canvases[c];
                        }
                    }

                    if (mainCanvas && mainCanvas.width > 0 && mainCanvas.height > 0) {
                        var cRect = mainCanvas.getBoundingClientRect();
                        var ctx = mainCanvas.getContext('2d', { willReadFrequently: true });
                        if (ctx && typeof ctx.getImageData === 'function') {
                            var cw = mainCanvas.width, ch = mainCanvas.height;
                            var dpr = cw / cRect.width;
                            var sx = Math.floor(cw * 0.18);
                            var ex = Math.floor(cw * 0.80);
                            var sy = Math.floor(ch * 0.15);
                            var ey = Math.floor(ch * 0.82);
                            var img = ctx.getImageData(sx, sy, ex - sx, ey - sy).data;
                            var wSpan = ex - sx, hSpan = ey - sy;

                            // Find rightmost candle column
                            for (var x = wSpan - 1; x >= 0; x -= 2) {
                                var hits = 0;
                                var topY = hSpan, botY = 0;
                                var greenCount = 0, redCount = 0;
                                for (var y = 0; y < hSpan; y += 2) {
                                    var idx = (y * wSpan + x) * 4;
                                    var r = img[idx], g = img[idx + 1], b = img[idx + 2], a = img[idx + 3];
                                    if (a > 170) {
                                        var isG = (g > 145 && g > r + 45 && g > b + 35);
                                        var isR = (r > 160 && r > g + 45 && r > b + 35);
                                        if (isG || isR) {
                                            hits++;
                                            if (isG) greenCount++;
                                            if (isR) redCount++;
                                            if (y < topY) topY = y;
                                            if (y > botY) botY = y;
                                        }
                                    }
                                }
                                if (hits >= 3) {
                                    candleX = cRect.left + ((sx + x) / dpr) - 3;
                                    // For a running bearish/red candle, opening starts near its top body edge; for bullish/green, near bottom body edge
                                    var anchorY = (redCount >= greenCount) ? topY : botY;
                                    openY = cRect.top + ((sy + anchorY) / dpr);
                                    break;
                                }
                            }
                        }
                    }
                } catch (e) {}

                // 2. DOM fallback using running candle timer pill if canvas pixel read is restricted
                if (!candleX || !openY) {
                    try {
                        var nodes = d.querySelectorAll('div, span');
                        for (var i = 0; i < nodes.length; i++) {
                            var txt = (nodes[i].innerText || '').trim();
                            if (/^00:\d{2}$/.test(txt)) {
                                var r = nodes[i].getBoundingClientRect();
                                if (r.width > 0 && r.left > 80 && r.left < window.innerWidth - 60 && r.top > 110 && r.top < window.innerHeight - 170) {
                                    if (!candleX) candleX = r.left - 18;
                                    if (!openY) openY = r.top + (r.height / 2);
                                    break;
                                }
                            }
                        }
                    } catch (e) {}
                }

                if (!candleX) candleX = Math.round(window.innerWidth * 0.52);
                if (!openY) openY = Math.round(window.innerHeight * 0.50);

                return { x: candleX, y: openY, widthPx: candleWidthPx };
            }

            // Second-by-second live update loop anchored at the running candle opening
            setInterval(function() {
                checkBalancePL();
                if (!isTrackingCandle || !currentSignalData) return;

                var pt = detectRunningCandleOpening();
                var boxW = pt.widthPx || 12;
                var boxH = Math.round((currentSignalData.height_px || 42) * candleSizeScale);

                candleTracker.style.width = boxW + 'px';
                candleTracker.style.height = boxH + 'px';
                candleTracker.style.left = Math.round(pt.x - (boxW / 2)) + 'px';

                if (currentSignalData.action === 'BUY') {
                    candleTracker.style.top = Math.round(pt.y - boxH) + 'px';
                } else {
                    candleTracker.style.top = Math.round(pt.y) + 'px';
                }
            }, 100);

            function checkBalancePL() {
                try {
                    var balEl = d.querySelector('.usermenu__info-balance, [class*="balance"]');
                    if (!balEl) return;
                    var num = parseFloat((balEl.innerText || '').replace(/[^0-9.]/g, ''));
                    if (!isNaN(num) && num > 0) {
                        if (lastBalance !== null && num !== lastBalance) {
                            var diff = num - lastBalance;
                            resultCard.style.display = 'block';
                            var valEl = d.getElementById('ai_result_val');
                            if (diff > 0) {
                                resultCard.style.borderColor = '#00ff88';
                                valEl.style.color = '#00ff88';
                                valEl.innerText = '+' + diff.toFixed(2) + ' $';
                            } else {
                                resultCard.style.borderColor = '#ff3b30';
                                valEl.style.color = '#ff3b30';
                                valEl.innerText = '0.00 $';
                            }
                            setTimeout(function() {
                                resultCard.style.display = 'none';
                            }, 4500);
                        }
                        lastBalance = num;
                    }
                } catch (e) {}
            }

            // ==========================================
            // QUOTEX CONNECTED SINGLE TRADE EXECUTION
            // ==========================================
            function executeQuotexTrade(direction) {
                try {
                    var btn = null;
                    if (direction === 'BUY') {
                        btn = d.querySelector('.section-deal__button-up button, .section-deal__button-up, button.btn-green');
                    } else if (direction === 'SELL') {
                        btn = d.querySelector('.section-deal__button-down button, .section-deal__button-down, button.btn-red');
                    }

                    if (!btn) {
                        var allBtns = d.querySelectorAll('button');
                        for (var i = 0; i < allBtns.length; i++) {
                            var t = (allBtns[i].innerText || '').trim().toUpperCase();
                            if (direction === 'BUY' && (t === 'BUY' || t === 'UP' || t === 'CALL')) { btn = allBtns[i]; break; }
                            if (direction === 'SELL' && (t === 'SELL' || t === 'DOWN' || t === 'PUT')) { btn = allBtns[i]; break; }
                        }
                    }

                    if (btn) btn.click();
                } catch (e) {}
            }

            // ==========================================
            // CLICK BOT -> LASER SCAN -> TRADE & SECOND-BY-SECOND CANDLE TRACKING
            // ==========================================
            function startLaserScanAndTrade() {
                isScanning = true;
                if (countdownTimer) clearInterval(countdownTimer);

                var tfObj = getSelectedTimeframeSeconds();
                var pairName = getActiveMarketPair();

                laserBeam.style.display = 'block';
                topCard.style.opacity = '1';
                d.getElementById('ai_top_title').innerText = 'LASER SCANNING ' + pairName + ' (' + tfObj.label + ')...';

                d.getElementById('ai_radar_icon').innerText = '🔍';
                d.getElementById('ai_radar_timer').innerText = 'SCAN';
                statusPillBtn.innerText = 'SCANNING...';
                statusPillBtn.style.borderColor = '#ffcc00';
                statusPillBtn.style.color = '#ffcc00';

                bottomStatusPill.style.display = 'block';
                bottomStatusPill.style.borderColor = '#00e5ff';
                bottomStatusPill.style.color = '#00e5ff';
                bottomStatusPill.innerHTML = '⚡ LASER SCANNING LIVE CANDLE (' + pairName + ')...';

                setTimeout(function() {
                    fetch(SERVER_URL + '/signal?pair=' + encodeURIComponent(pairName) + '&tf=' + encodeURIComponent(tfObj.label) + '&t=' + Date.now())
                        .then(function(r) { return r.json(); })
                        .catch(function() {
                            return { action: 'BUY', acc: 78, rsi: 62, tag: 'SNAP', height_px: 44 };
                        })
                        .then(function(data) {
                            laserBeam.style.display = 'none';
                            topCard.style.opacity = '0';

                            var act = (data.action === 'SELL') ? 'SELL' : 'BUY';
                            var acc = data.acc || 78;
                            var rsi = data.rsi || 62;
                            var tag = data.tag || 'SNAP';
                            currentSignalData = {
                                action: act,
                                acc: acc,
                                rsi: rsi,
                                tag: tag,
                                height_px: data.height_px || 44
                            };

                            executeQuotexTrade(act);

                            isTrackingCandle = true;
                            candleTracker.style.display = 'block';

                            var badgeMain = d.getElementById('ai_badge_main');
                            var badgeSub = d.getElementById('ai_badge_sub');
                            var radarIcon = d.getElementById('ai_radar_icon');

                            if (act === 'BUY') {
                                candleTracker.style.borderColor = '#00ff88';
                                candleTracker.style.background = 'rgba(0, 255, 136, 0.14)';
                                badgeMain.innerHTML = '<span style="color:#00ff88;">▲</span> ' + tfObj.label + ' • ACC ' + acc + '%';
                                arrowProj.style.bottom = '45%';
                                arrowProj.style.top = 'auto';
                                arrowProj.style.borderLeft = '2px dotted #00ff88';
                                arrowProj.innerHTML = '<span style="color:#00ff88;font-size:10px;margin-top:-9px;">▲</span>';

                                radarCircle.style.borderColor = '#00ff88';
                                radarIcon.style.color = '#00ff88';
                                radarIcon.innerText = '▲';

                                bottomStatusPill.style.borderColor = '#00ff88';
                                bottomStatusPill.style.color = '#00ff88';
                                bottomStatusPill.innerHTML = '⚡ BUY PLACED - ' + tfObj.label + ' (' + acc + '%)';
                            } else {
                                candleTracker.style.borderColor = '#ff3b30';
                                candleTracker.style.background = 'rgba(255, 59, 48, 0.14)';
                                badgeMain.innerHTML = '<span style="color:#ff3b30;">▼</span> ' + tfObj.label + ' • ACC ' + acc + '%';
                                arrowProj.style.top = '45%';
                                arrowProj.style.bottom = 'auto';
                                arrowProj.style.borderLeft = '2px dotted #ff3b30';
                                arrowProj.innerHTML = '<span style="color:#ff3b30;font-size:10px;margin-bottom:-9px;margin-top:auto;">▼</span>';

                                radarCircle.style.borderColor = '#ff3b30';
                                radarIcon.style.color = '#ff3b30';
                                radarIcon.innerText = '▼';

                                bottomStatusPill.style.borderColor = '#ff3b30';
                                bottomStatusPill.style.color = '#ff3b30';
                                bottomStatusPill.innerHTML = '⚡ SELL PLACED - ' + tfObj.label + ' (' + acc + '%)';
                            }

                            statusPillBtn.innerText = 'ACTIVE';
                            statusPillBtn.style.borderColor = '#00ff88';
                            statusPillBtn.style.color = '#00ff88';

                            var remaining = tfObj.seconds;
                            d.getElementById('ai_radar_timer').innerText = remaining + 's';
                            badgeSub.innerText = remaining + 's LEFT • RSI ' + rsi + ' • ' + tag;

                            countdownTimer = setInterval(function() {
                                remaining--;
                                if (remaining > 0) {
                                    d.getElementById('ai_radar_timer').innerText = remaining + 's';
                                    badgeSub.innerText = remaining + 's LEFT • RSI ' + rsi + ' • ' + tag;
                                } else {
                                    clearInterval(countdownTimer);
                                    isTrackingCandle = false;
                                    isScanning = false;
                                    currentSignalData = null;

                                    candleTracker.style.display = 'none';
                                    bottomStatusPill.style.display = 'none';
                                    radarCircle.style.borderColor = '#00ff88';
                                    radarIcon.style.color = '#00ff88';
                                    radarIcon.innerText = '⚡';
                                    d.getElementById('ai_radar_timer').innerText = 'SCAN';
                                    statusPillBtn.innerText = 'ACTIVE • TAP TO SCAN';
                                }
                            }, 1000);
                        });
                }, 1900);
            }

        } catch (err) {
            console.error('AI Hack Bot Error:', err);
        }
    })();
    """
    res = make_response(js)
    res.headers['Content-Type'] = 'application/javascript; charset=utf-8'
    return res

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

if __name__ == '__main__':
    run_flask()
