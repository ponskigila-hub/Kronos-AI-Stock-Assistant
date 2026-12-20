"""
Lightweight, dependency-free intent parser (item #2 groundwork). Works
without any LLM/API key. If assistant.config.GEMINI_API_KEY is set,
assistant.core_assistant can optionally route ambiguous messages through
Gemini for smarter parsing -- but every intent below works offline.
"""
import re

from .ticker_utils import extract_tickers

INTENT_PATTERNS = [
    ("watchlist_add", re.compile(r"\badd\b.*\bwatchlist\b|\bwatchlist\b.*\badd\b", re.I)),
    ("watchlist_remove", re.compile(r"\bremove\b.*\bwatchlist\b|\bwatchlist\b.*\bremove\b|\bdelete\b.*\bwatchlist\b", re.I)),
    ("correlation", re.compile(r"\bcorrelat|\bdiversif", re.I)),
    ("watchlist_show", re.compile(r"\bmy watchlist\b|\bshow.*watchlist\b|\bwatchlist\b$", re.I)),
    ("backtest", re.compile(r"\bbacktest\b|\bback-test\b|\bback test\b", re.I)),
    ("earnings", re.compile(r"\bearnings\b|\breport(s)? date\b|\bwhen.*report\b", re.I)),
    ("analyst", re.compile(r"\banalyst|\bprice target|\brating\b|\bconsensus\b", re.I)),
    ("technicals", re.compile(
        r"\btechnicals?\b|\btechnical analysis\b|\bsupport and resistance\b|"
        r"\bmomentum (on|for)\b|\bprice and volume\b",
        re.I)),
    ("dig_financials", re.compile(
        r"\bdig\s+(through\s+)?(the\s+)?financials?\b|\bfinancial\s+statements?\b|"
        r"\bincome\s+statement\b|\bbalance\s+sheet\b|\bcash\s+flow\s+statement\b|"
        r"\banalyz(?:e|ing)\s+financials?\b",
        re.I)),
    ("wall_street", re.compile(
        r"\bwall.?street\b|\bfull\s+(wall.?street\s+)?breakdown\b|"
        r"\bequity\s+analyst\b|\bfull\s+analysis\b|\bresearch\s+report\b|"
        r"\bbreak\s*down\b.*\b(stock|ticker|company)\b|"
        r"\b(company|stock)\s+breakdown\b|\bdeep\s+dive\b",
        re.I)),
    ("fundamentals", re.compile(r"\bfundamental|\bp/?e ratio\b|\bmarket cap\b|\bvaluation\b|\beps\b|\brevenue\b", re.I)),
    ("opinion", re.compile(
        r"\bshould i (buy|sell|invest)\b|"
        r"\bworth (buying|it|an? investment)\b|"
        r"\b(good|bad|solid|safe|smart|decent)\s+(buy|investment|pick|stock|entry)\b|"
        r"\bbuy or sell\b|\bbuy,?\s*hold,?\s*(or\s*)?sell\b|"
        r"\bis it (a )?(good |bad )?buy\b|\bwould you buy\b|"
        r"\bthumbs up\b|\bshould i get in\b", re.I)),
    ("set_mode", re.compile(r"\b(beginner|simple|plain|advanced|expert|technical)\s+mode\b|"
                             r"\buse\s+(beginner|simple|plain|advanced|expert|technical)\b", re.I)),
    ("compare", re.compile(r"\bcompare\b|\bvs\.?\b|\bversus\b", re.I)),
    ("history", re.compile(r"\bhistory\b|\bshow.*(price|chart)\b", re.I)),
    ("why", re.compile(r"^\s*why\b", re.I)),
    ("risk", re.compile(r"\brisk", re.I)),
    ("news", re.compile(r"\bnews\b", re.I)),
    ("detailed_forecast", re.compile(r"\bdetailed forecast\b|\bsampled paths\b|\bshow paths\b|"
                                      r"\bmultiple paths\b|\bforecast paths\b", re.I)),
    ("forecast", re.compile(r"\bforecast\b|\bpredict\b|\bprediction\b", re.I)),
    ("market", re.compile(r"\bhow (is|are) the markets?\b|\b(market|crash) (status|conditions?|warning|risk)\b|"
                          r"\b(bull|bear) market\b", re.I)),
    ("general", re.compile(
        r"\b(what can you do|what can you help with|what are you able to do|what can this assistant do|"
        r"how does this app work|how does kronos work|how does it work|what stocks do you recommend|"
        r"what do you recommend|what looks good right now|what should i buy|what should i do|"
        r"what do you think|what do you think about|"
        r"can you help me|help me|what is this tool|what is this app|tell me about this app|"
        r"tell me what (this )?(assistant|app|tool) can help with|tell me what you can do|"
        r"tell me what this assistant can do)\b|\bhelp with\b",
        re.I,
    )),
    ("greeting", re.compile(r"^\s*(hi|hello|hey|start|help)\s*$", re.I)),
]

# Indonesian phrases -> the English wording INTENT_PATTERNS expects. Order matters: whole
# questions first, single words last. shortcut: replies are still English, translate them if asked.
_INDONESIAN = [(re.compile(p, re.I), en) for p, en in [
    (r"^\s*(halo|hai|permisi|apa kabar|selamat (pagi|siang|sore|malam)|bantuan|mulai)\W*$", "hello"),
    (r"^(.*)\b(kenapa|mengapa|kok|(apa )?(penyebab|sebab|alasan)(nya)?)\b", r"why \1"),
    (r"\b(beli saham apa|saham apa yang|rekomendasi saham)\b.*", "what should i buy"),
    (r"\bbisa apa\b|\bapa (saja )?yang bisa\b.*|\baplikasi ini (buat|untuk) apa\b|\bcara (pakai|kerja)\b.*", "what can you do"),
    (r"\b(kondisi|posisi|status|keadaan|risiko) (pasar|market|bursa)\b|\b(pasar|bursa|market) (lagi|sedang) .*", "market status"),
    (r"\bmode (pemula|sederhana)\b", "beginner mode"),
    (r"\bmode (ahli|mahir|lanjutan)\b", "advanced mode"),
    (r"\b(sebaiknya|haruskah|apakah|apa|boleh(kah)?)\s+((saya|aku|harus)\s+)*(beli|jual)\b", "should i buy"),
    (r"\b(layak|bagus|cocok|aman)\b.*\b((di)?beli|investasi)\b|\bperlu (beli|jual)\b", "worth buying"),
    (r"\b(kapan|jadwal|tanggal)\b.*\blaporan\b.*", "when earnings"),
    (r"\b(lapor|laba)\b.*\b(kapan|tanggal)\b.*", "when earnings"),
    (r"\blaporan keuangan\b|\blapkeu\b", "financial statement"),
    (r"\bneraca\b", "balance sheet"), (r"\blaba rugi\b", "income statement"),
    (r"\barus kas\b", "cash flow statement"), (r"\bpendapatan\b", "revenue"),
    (r"\bkapitalisasi pasar\b", "market cap"), (r"\bvaluasi\b|\bPER\b(?=.*\bberapa\b)|\bberapa PER\b|\bkinerja keuangan\b|\b(ke)?mahal(an)?\b|\bmurah\b", "valuation"),
    (r"\bapa itu\b|\bapa arti(nya)?\b", "what is"), (r"\bjelaskan\b", "explain"),
    (r"\bdaftar pantau(an)?\b", "watchlist"), (r"\bwatchlist (saya|aku|ku)\b", "my watchlist"),
    (r"\b(tambah|masuk|simpan|taruh)(kan|in)?\b", "add"), (r"\b(hapus|keluar|buang|copot)(kan|in)?\b", "remove"),
    (r"\bprediksi (detail|rinci)\b", "detailed forecast"),
    (r"\buji (balik|strategi|model)\b|\b(seberapa )?akurat\b|\bakurasi\b", "backtest"),
    (r"\b(prediksi(nya)?|ramal(an|kan)?|perkira(an|kan)|proyeksi)\b", "forecast"),
    (r"\bbanding(kan|in)\b|\blebih (bagus|baik) mana\b|\bmana yang lebih\b|\b(mending|pilih)\b.*\batau\b|\bperbandingan\b", "compare"),
    (r"\b(berita|kabar|info(rmasi)?)\b", "news"), (r"\b(be)?r[ie]siko(nya)?\b|\b(ber)?bahaya\b", "risk"),
    (r"\bkorelasi\b|\bdiversifikasi\b", "correlation"), (r"\bteknikal\b|\bsupport\b.*\bresistance\b|\blevel support\b", "technical"),
    (r"\btarget harga\b", "price target"), (r"\banalis\b", "analyst"), (r"\briwayat\b", "history"),
    (r"\b(tampilkan|lihat|tunjukkan)\b", "show"), (r"\bgrafik\b", "chart"), (r"\bharga\b", "price"),
]]


def _to_english(text):
    for pattern, english in _INDONESIAN:
        text = pattern.sub(english, text)
    return text


BEGINNER_WORDS = {"beginner", "simple", "plain"}
ADVANCED_WORDS = {"advanced", "expert", "technical"}


def detect_mode(text):
    """Returns True for beginner mode, False for advanced, None if the text
    does not mention a mode at all.

    Requires an explicit mode phrase so "technical analysis AAPL" does not
    flip the user into advanced mode by accident.
    """
    lowered = text.lower()
    if re.search(r"\b(beginner|simple|plain)\s+mode\b", lowered) or re.search(
        r"\buse\s+(beginner|simple|plain)\b", lowered
    ):
        return True
    if re.search(r"\b(advanced|expert|technical)\s+mode\b", lowered) or re.search(
        r"\buse\s+(advanced|expert|technical)\b", lowered
    ):
        return False
    return None



def parse_intent(text, context=None):
    """
    Returns a dict: {"intent": str, "tickers": [str], "raw": text, "mode": bool|None}

    `context` (an assistant.conversation.ConversationContext) is used to
    resolve pronoun-like follow-ups ("why is it declining?", "compare with
    Microsoft" -> reuses the last ticker discussed).
    """
    raw = text.strip()
    text = _to_english(raw)
    intent = "unknown"
    for name, pattern in INTENT_PATTERNS:
        if pattern.search(text):
            intent = name
            break

    # "halo" is a greeting here, not Halozyme (HALO).
    tickers = [] if intent in ("greeting", "market") else extract_tickers(raw)

    # These intents trigger on a single common word (\brisk, \bnews\b,
    # \bhistory\b, \bcorrelat...) which is great for a quick follow-up
    # ("any risks?", "news?") but was also silently hijacking longer,
    # genuinely open-ended questions that just happen to contain the word
    # ("what's the historical relationship between rates and risk assets in
    # general") -- especially once combined with the followup-ticker reuse
    # below, which would then attach an unrelated previous ticker to a
    # question that was never about it. If there's no ticker in the message
    # itself and it's not short/command-like, let it fall through to
    # "unknown" -> general_chat instead, where Gemini can actually judge
    # what was meant instead of a keyword match forcing a specific ticker
    # command.
    AMBIGUOUS_WHEN_LONG = {"risk", "news", "history", "correlation", "fundamentals", "analyst", "earnings"}
    SHORT_COMMAND_WORD_LIMIT = 6
    if intent in AMBIGUOUS_WHEN_LONG and not tickers and len(text.split()) > SHORT_COMMAND_WORD_LIMIT:
        intent = "unknown"
    # "what is a P/E ratio?" asks for a definition, not a company's numbers.
    if intent in AMBIGUOUS_WHEN_LONG and not tickers and re.match(
            r"\s*(what('?s| is| are| does)|explain|define|meaning of)\b", text, re.I):
        intent = "unknown"

    # Follow-up resolution: only reuse last ticker for explicit follow-up intents
    # (e.g. "why is it moving?", "compare with Microsoft"). Plain conversational
    # questions such as "what do you think?" and "how does this app work?"
    # should stay general and not trigger a forecast out of the blue.
    followup_intents = {"why", "compare", "risk", "news", "history", "fundamentals", "analyst", "earnings", "opinion", "watchlist_show", "wall_street", "dig_financials", "technicals"}
    if not tickers and intent in followup_intents and context is not None and context.last_tickers:
        tickers = list(context.last_tickers)
    elif intent == "compare" and len(tickers) == 1 and context is not None and context.last_tickers:
        # "compare with Microsoft" -> combine new ticker with last one
        for t in context.last_tickers:
            if t not in tickers:
                tickers.append(t)

    if intent == "unknown" and tickers:
        # Bare ticker mention defaults to a forecast request.
        intent = "forecast"

    if intent == "general" and not tickers:
        # Conversational questions should stay conversational even if there was a
        # previous forecast in context; the user has to ask for a market action.
        pass

    return {"intent": intent, "tickers": tickers, "raw": raw, "mode": detect_mode(text)}
