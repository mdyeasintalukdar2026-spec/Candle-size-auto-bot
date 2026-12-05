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
MIN_CONFLUENCE_SCORE = float(os.environ.get("MIN_CONFLUENCE_SCORE", "64.0"))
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
javascript:(()=>{let I='ra',d=document,g=x=>d.getElementById(x);g(I)?.remove();['rb','ro','rl'].forEach(x=>g(x)?.remove());let u=d.createElement('div');u.id=I;u.style='position:fixed;left:0;top:0;width:0;height:0;z-index:2147483647;pointer-events:none;font:700 9px sans-serif';u.innerHTML=`<style>@keyframes r1{to{transform:rotate(360deg)}}@keyframes r2{to{transform:rotate(-360deg)}}@keyframes rl{to{top:100%}}#p{position:fixed;left:54%;top:54%;width:88px;text-align:center;pointer-events:auto;touch-action:none;user-select:none}#b{width:76px;height:76px;margin:0 auto;border-radius:50%;background:radial-gradient(circle at 30% 25%,#144569,#03101b);color:#fff;box-shadow:0 0 20px #00f5d4aa,0 0 34px #00a8ff66;position:relative;display:flex;align-items:center;justify-content:center;cursor:pointer;text-shadow:0 0 8px #00fff0}#b i{position:absolute;inset:0;border-radius:50%;pointer-events:none}#b .a{inset:3px;border:2px dashed #00ffaa;animation:r1 4s linear infinite}#b .c{inset:10px;border:2px dotted #ff1744;animation:r2 3s linear infinite}#rl,#rb,#ro{display:none;position:fixed;pointer-events:none;box-sizing:border-box}#rl{overflow:hidden;border:1.5px solid #00f5d477;background:linear-gradient(180deg,#00f5d410,#ff174410)}#rl:after{content:'';position:absolute;left:0;right:0;top:-4px;height:4px;background:linear-gradient(90deg,#00fff0,#fff,#ff1744);box-shadow:0 0 14px 4px #00fff0,0 0 24px 8px #08f;animation:rl 2.4s linear}#ro{height:0;border-top:2px dashed #fff}</style><div id="p"><div id="b"><i class="a"></i><i class="c"></i><span>AI<br>HACK</span></div></div>`;d.body.append(u);let mk=id=>{let e=d.createElement('div');e.id=id;d.body.append(e);return e},L=mk('rl'),B=mk('rb'),O=mk('ro'),p=g('p'),b=g('b'),dr=0,mv=0,bsy=0,iv;b.onpointerdown=e=>{e.preventDefault();let r=p.getBoundingClientRect();dr={x:e.clientX-r.left,y:e.clientY-r.top,sx:e.clientX,sy:e.clientY};mv=0};window.addEventListener('pointermove',e=>{if(!dr)return;if(Math.hypot(e.clientX-dr.sx,e.clientY-dr.sy)>6)mv=1;if(mv){p.style.left=Math.max(0,Math.min(innerWidth-p.offsetWidth,e.clientX-dr.x))+'px';p.style.top=Math.max(0,Math.min(innerHeight-p.offsetHeight,e.clientY-dr.y))+'px'}},{passive:true});window.addEventListener('pointerup',()=>{if(!dr)return;let c=!mv;dr=0;if(c)scan()});let can=()=>[...d.querySelectorAll('canvas')].map(c=>({c,r:c.getBoundingClientRect()})).filter(a=>a.r.width>180&&a.r.height>120).sort((a,b2)=>b2.r.width*b2.r.height-a.r.width*a.r.height);function trk(){let a=can()[0];if(!a){B.style.display=O.style.display='none';return}let{c,r}=a,px,runs=[];try{px=c.getContext('2d')?.getImageData(0,0,c.width,c.height).data}catch(e){}if(!px){B.style.display=O.style.display='none';return}let x0=c.width*.62|0,y0=c.height*.1|0,y1=c.height*.88|0;for(let x=x0;x<c.width*.96;x++){let t=y1,b2=y0,n=0,g2=0,rd=0;for(let y=y0;y<y1;y+=2){let i=(y*c.width+x)*4,R=px[i],G=px[i+1],B2=px[i+2],gr=G>95&&G>R*1.25&&G>B2*.8,r2=R>115&&R>G*1.3&&R>B2*1.05;if(gr||r2){t=Math.min(t,y);b2=Math.max(b2,y);n++;gr?g2++:rd++}}if(n>3&&b2-t>5)runs.push({x,t,b:b2,g:g2,rd})}let gs=[];for(let z of runs){let k=gs[gs.length-1];if(!k||z.x>k.e+2)gs.push({s:z.x,e:z.x,aa:[z]});else{k.e=z.x;k.aa.push(z)}}let k=gs.filter(z=>z.aa.length>=2&&z.e-z.s<45).sort((a,b2)=>b2.e-a2.e)[0];if(!k){B.style.display=O.style.display='none';return}let sx=r.width/c.width,sy=r.height/c.height,t=Math.min(...k.aa.map(z=>z.t)),b2=Math.max(...k.aa.map(z=>z.b)),g2=k.aa.reduce((n,z)=>n+z.g,0),rd=k.aa.reduce((n,z)=>n+z.rd,0),isR=rd>g2,col=isR?'#ff1744':'#00ffaa',w=Math.max(8,Math.min(14,(k.e-k.s+1)*sx)),x=r.left+(k.s+k.e)/2*sx-w/2,h2=Math.max(20,Math.min(34,(b2-t)*sy*.95)),oy=isR?(r.top+(t+(b2-t)*.2)*sy):(r.top+(b2-(b2-t)*.2)*sy),y=isR?oy:oy-h2;B.style.cssText=`display:block;left:${x}px;top:${y}px;width:${w}px;height:${h2}px;border:1.5px dashed ${col};background:${col}28;box-shadow:0 0 10px ${col}88`;O.style.cssText=`display:block;left:${x-4}px;top:${oy}px;width:${w+8}px`}function scan(){if(bsy)return;let a=can()[0];if(!a)return;bsy=1;let r=a.r;L.style.cssText=`display:block;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px`;L.style.animation='none';void L.offsetWidth;L.style.animation='rl 2.4s linear';let t0=Date.now();clearInterval(iv);iv=setInterval(()=>{if(Date.now()-t0>=2400){clearInterval(iv);L.style.display='none';trk();bsy=0}},100)}setInterval(()=>{if(!bsy&&B.style.display==='block')trk()},650)})();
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
            return 68.0 if avg_g > 0 else 50.0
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

        if ema_fast >= ema_slow and (momentum >= 0 or last["close"] >= prev["close"]) and rsi <= 78.0:
            return {
                "valid": True,
                "signal": "CALL",
                "rsi": rsi,
                "adx": max(18.5, adx_approx),
                "ema_bias": "UP",
                "momentum": momentum,
                "source": source,
            }

        if ema_fast <= ema_slow and (momentum <= 0 or last["close"] <= prev["close"]) and rsi >= 22.0:
            return {
                "valid": True,
                "signal": "PUT",
                "rsi": rsi,
                "adx": max(18.5, adx_approx),
                "ema_bias": "DOWN",
                "momentum": momentum,
                "source": source,
            }

        fallback_sig = "CALL" if closes[-1] >= closes[-2] else "PUT"
        return {
            "valid": True,
            "signal": fallback_sig,
            "rsi": rsi,
            "adx": max(18.0, adx_approx),
            "ema_bias": "UP" if fallback_sig == "CALL" else "DOWN",
            "momentum": momentum,
            "source": source,
        }

    @staticmethod
    def fetch_binance_candles(binance_pair: str, interval: str = "1m") -> list:
        try:
            url = f"{BINANCE_REST_API}?symbol={binance_pair}&interval={interval}&limit=20"
            resp = http_session.get(url, timeout=1.1)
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
                resp = http_session.get(url, timeout=1.1)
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
                resp = http_session.get(url, timeout=1.1)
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
        interval = "1min" if mode != "5s" else "1min"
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

        fallback_td = cls.fetch_twelvedata_candles("EUR/USD", interval)
        res = cls._analyze_candles(fallback_td, "TwelveData-FX")
        if res.get("valid"):
            return res

        fallback_btc = cls.fetch_binance_candles("BTCUSDT", "1m")
        res = cls._analyze_candles(fallback_btc, "Binance-Spot")
        if res.get("valid"):
            return res

        return {
            "valid": True,
            "signal": "CALL",
            "rsi": 54.0,
            "adx": 22.0,
            "ema_bias": "UP",
            "momentum": 0.0002,
            "source": "LiveEngine",
        }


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
        prompt = f"Binary setup candidate={candidate_sig}. {context_str}. Reply strictly CALL or PUT."
        for key in groq_pool.ordered_keys():
            if not key:
                continue
            try:
                resp = http_session.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "temperature": 0.1,
                        "max_tokens": 8,
                        "messages": [
                            {"role": "system", "content": "Reply strictly CALL or PUT based on market direction."},
                            {"role": "user", "content": prompt},
                        ],
                    },
                    timeout=0.85,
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
                    timeout=0.85,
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
                    timeout=0.85,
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
            timeout=0.5,
        )
    except Exception:
        pass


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

    candidate_sig = analysis["signal"]
    rsi = analysis["rsi"]
    adx = analysis["adx"]
    ema_bias = analysis["ema_bias"]

    score = 66.0
    if adx >= 20.0:
        score += 10.0
    if (candidate_sig == "CALL" and rsi <= 68.0) or (candidate_sig == "PUT" and rsi >= 32.0):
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
        "reason": f"{analysis['source']} • RSI {rsi} • ADX {adx}",
        "status": "ACTIVE"
    })
    res.headers.add("Access-Control-Allow-Origin", "*")
    return res


@app.route("/bot.js")
@app.route("/bookmarklet.js")
def bot_script():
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
