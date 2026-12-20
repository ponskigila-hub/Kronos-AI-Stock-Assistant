"""
Resolves free-form user text ("apple", "AAPL", "bitcoin") into validated
Yahoo Finance ticker symbols.
"""
import re
import yfinance as yf

from .ticker_directory import TICKER_DIRECTORY

# A small set of common aliases so users don't have to know exact tickers.
# This is intentionally short -- anything not listed here is simply
# uppercased and validated directly against Yahoo Finance.
COMPANY_ALIASES = {
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "amazon": "AMZN",
    "meta": "META",
    "facebook": "META",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "amd": "AMD",
    "netflix": "NFLX",
    "bitcoin": "BTC-USD",
    "btc": "BTC-USD",
    "ethereum": "ETH-USD",
    "eth": "ETH-USD",
    "dogecoin": "DOGE-USD",
    "gold": "GC=F",
    "emas": "GC=F",
    "perak": "SI=F",
    "minyak": "CL=F",
    "ihsg": "^JKSE",
    "bca": "BBCA.JK",
    "bank central asia": "BBCA.JK",
    "telkom": "TLKM.JK",
    "silver": "SI=F",
    "oil": "CL=F",
    "s&p": "^GSPC",
    "s&p500": "^GSPC",
    "sp500": "^GSPC",
    "nasdaq": "^IXIC",
    "dow": "^DJI",
    "dow jones": "^DJI",
    "ibm": "IBM",
    "intel": "INTC",
}

# People type "BBCA", Yahoo only knows "BBCA.JK".
_IDX_CODES = {s[:-3]: s for s, _ in TICKER_DIRECTORY if s.endswith(".JK")}

# Short Indonesian words that are also real symbols (DAN, ADA, NAIK...). Skipped unless typed in capitals.
_INDONESIAN_WORDS = set("""
    ada aku analis anda apa apakah atau awal bagus baik banget beli besok bisa boleh buat cara
    cek coba cocok dalam dan dari data daftar dengan depan di dong dua gak gimana grafik hapus harga
    hari harus ini itu jadwal jual juga kabar kalau kamu kapan kasih ke kenapa kok lagi lalu lama
    laba layak lebih lihat mana mau minggu mode mulai naik nanti nya pada pakai paling ramal
    rilis risiko saat saham saja sama sampai saya sekali siang soal sudah tahun tidak tolong turun
    uji untuk yang ya bulan berita berapa bandingin tentang alasan sebab mahal murah info lapor simpan taruh buang mending pilih bahaya akurat nasib kira terus aman kita laporan tanggal
""".split())

_TICKER_RE = re.compile(r"^[A-Z0-9\.\-\^=]{1,12}$")

_validation_cache = {}


def resolve_alias(text):
    """Map a free-text company/asset name to a ticker symbol if known."""
    key = text.strip().lower()
    return COMPANY_ALIASES.get(key)


def looks_like_ticker(token):
    """Cheap structural check before we hit the network."""
    return bool(_TICKER_RE.match(token.upper()))


def validate_ticker(symbol, use_cache=True):
    """
    Confirm a ticker actually exists on Yahoo Finance by requesting a small
    slice of recent history. Returns (is_valid, resolved_symbol).
    """
    symbol = symbol.upper().strip()
    if use_cache and symbol in _validation_cache:
        return _validation_cache[symbol], symbol

    is_valid = False
    try:
        hist = yf.Ticker(symbol).history(period="5d")
        is_valid = hist is not None and not hist.empty
    except Exception:
        is_valid = False

    _validation_cache[symbol] = is_valid
    return is_valid, symbol


def extract_tickers(text, max_tickers=5):
    """
    Pull one or more ticker symbols out of a free-text message.

    Strategy:
    1. Try known company-name aliases (multi-word aware).
    2. Fall back to scanning capitalized/alphanumeric tokens that look like
       tickers and validating them against Yahoo Finance.
    """
    found = []
    lowered = text.lower()

    # 1. alias matching (longest alias first so "s&p 500" beats "s&p")
    for alias in sorted(COMPANY_ALIASES, key=len, reverse=True):
        # Whole words only: "down" is not the Dow, "golden" is not gold.
        pattern = rf"(?<!\w){re.escape(alias)}(?!\w|-\w)"  # leave BTC-USD whole
        if COMPANY_ALIASES[alias] not in found and re.search(pattern, lowered):
            found.append(COMPANY_ALIASES[alias])
            lowered = re.sub(pattern, " ", lowered)
            text = re.sub(pattern, " ", text, flags=re.I)  # "BTC" is bitcoin, not also the BTC fund

    if len(found) >= max_tickers:
        return found[:max_tickers]

    # 2. raw token scan for things like "AAPL", "BTC-USD".
    # \b...\b anchors ensure we only match whole words -- without them a
    # long word like "COMPARE" or "WATCHLIST" gets sliced into bogus
    # fragments ("COMPAR"+"E", "WATCHL"+"IST") that then get validated
    # against Yahoo Finance for nothing.
    # Slash terms like P/E, P/B, EV/EBITDA are ratios, never tickers ("P" alone is a real one).
    scan = re.sub(r"\b[A-Za-z]{1,8}/[A-Za-z]{1,8}\b", " ", text)
    scan = re.sub(r"['\u2019](s|re|ll|ve|d|t|m)\b", " ", scan, flags=re.I)  # "what's" is not ticker S
    tokens = re.findall(r"\b[A-Za-z]{1,6}(?:[\.\-][A-Za-z]{1,4})?\b", scan)
    stopwords = {
        "a", "an", "the", "is", "are", "for", "and", "vs", "compare",
        "forecast", "predict", "show", "me", "why", "what", "risks",
        "watch", "history", "stock", "stocks", "price", "next", "days",
        "day", "of", "to", "in", "on", "my", "watchlist", "add", "remove",
        "list", "with", "against", "week", "month", "please", "can", "you",
        "hi", "hello", "hey", "help", "start", "it", "will", "be",
        "this", "that", "expected", "declining", "rising", "falling",
        "should", "would", "could", "about", "over", "at", "by",
        "mode", "simple", "plain", "expert", "beginner", "advanced",
        "target", "rating", "ratings", "cap", "when", "does", "eps",
        "fundamentals", "earnings", "analyst", "correlation", "diversify",
        "ratio", "report", "reports", "use", "switch", "app", "work",
        "works", "how", "the", "i", "rsi", "macd", "sma", "ema", "atr", "vwap", "dcf", "etf",
    }
    # Common words are real tickers too (OR, RUN, GOOD). When the message has a symbol typed in
    # capitals, trust only capitals; an all-lowercase message still resolves "forecast nvda".
    tokens = [t for t in tokens if t.lower() not in stopwords
              and (t.isupper() or t.lower() not in _INDONESIAN_WORDS)]
    tokens = [t for t in tokens if t.isupper()] or tokens
    for tok in tokens:
        if not looks_like_ticker(tok):
            continue
        candidate = _IDX_CODES.get(tok.upper(), tok.upper())
        if candidate in found:
            continue
        is_valid, resolved = validate_ticker(candidate)
        if is_valid:
            found.append(resolved)
        if len(found) >= max_tickers:
            break

    return found
