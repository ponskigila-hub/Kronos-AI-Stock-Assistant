# Legal & accessibility checklist

Reviewed 12 December 2026 against the running app (code, pages and network calls).
**This is an engineering review, not legal advice.** Have a lawyer check the policy pages
before you launch publicly, especially because Kronos gives stock forecasts.

Legend: ✅ done / not needed · ⚠️ needs your action · ❌ open risk

## The 20-item checklist

| # | Item | Status | What was found / done |
|---|------|--------|-----------------------|
| 1 | Privacy policy | ✅ | Added `/privacy`, written from what the app actually stores and shares. |
| 2 | Terms of service | ✅ | Added `/terms`: not financial advice, not a licensed adviser, 18+, no warranty. |
| 3 | Refund policy | ✅ | Added `/refunds`: the app is free and takes no payments, so there is nothing to refund. Rewrite it if you ever charge. |
| 4 | Cookie policy | ✅ | Added `/cookies`, listing the one cookie and the browser storage keys. |
| 5 | Cookie consent banner | ✅ not needed | Only a strictly-necessary session cookie plus a theme preference. No analytics or ads. A banner is only needed if you add optional cookies. |
| 6 | Form consents | ✅ | Chat shows a notice (saved, sent to Gemini, don't share personal details). Data deletion needs an explicit tick box. Every page footer links to the policies. |
| 7 | No unnecessary data | ✅ | No accounts, names, emails or payment details. Calculator inputs are never stored. |
| 8 | Third-party SDKs and embeds | ⚠️ | No trackers or embeds. Third parties: Google Fonts (sends visitor IP to Google), Google Gemini (chat text), Yahoo Finance / Finnhub / NewsAPI / Twelve Data / Alpha Vantage (tickers only). All disclosed. **Recommended: self-host the fonts** (see Risks). |
| 9 | Dark patterns | ✅ | None found: no pre-ticked boxes, fake urgency or confirm-shaming. |
| 10 | Hidden fees | ✅ | None. The app is free. |
| 11 | Fake reviews | ✅ | No reviews, testimonials, ratings or user counts anywhere. |
| 12 | Unsupported claims | ✅ | Chat said "for smarter financial decisions": reworded. Forecast and backtest pages already present results as scenarios, not guarantees. |
| 13 | Alt text | ✅ | Every image has alt text. Hero art is correctly marked decorative (`alt=""`). Forecast charts have descriptive alt text. |
| 14 | Colour contrast | ✅ | Light theme gold darkened from 4.17:1 to 5.12:1 (WCAG AA is 4.5:1). Stock page neon colours swapped for theme colours. |
| 15 | Keyboard navigation | ✅ | One visible focus outline everywhere; menus open with Enter, close with Esc. Unlabelled watchlist inputs and icon buttons now have labels. |
| 16 | Business details | ⚠️ | Footer and policies read `OPERATOR_NAME`, `OPERATOR_EMAIL`, `OPERATOR_ADDRESS`, `OPERATOR_COUNTRY` from `.env`. **Not filled in yet**: the pages show a red notice until you set them. |
| 17 | Age consent / kids' data | ✅ | Terms and privacy say 18+ and not for children. No age-gated data is collected. |
| 18 | Unsubscribe link in emails | ✅ not applicable | The app sends no email. If you deploy the WhatsApp bot, Meta/Twilio require opt-in and a STOP option. |
| 19 | Font and image licences | ⚠️ | Fonts (Fraunces, Inter, IBM Plex Mono) are SIL Open Font License: fine. Kronos model is MIT: fine, attributed in footer. **Hero images `hero-light.png` / `hero-dark.png` have no source metadata. Confirm you made them or have a licence.** Removed an unused duplicate. |
| 20 | Data deletion | ✅ | "Delete my data" on `/privacy` erases watchlist, notes, entry zones, theses, demo portfolio, screener history and chats, scrubs backups, zero-fills SQLite, and resets the session. Tested. |

## Other risks found (and fixed)

- **Debugger exposed to the network**: debug mode was on by default and bound to all interfaces, so anyone on your Wi-Fi could reach Flask's code-executing debugger. Debug now binds to `127.0.0.1` only.
- **Public default secret key**: with the repo's default key, anyone could forge another visitor's session and read their data. Production now refuses to start without `WEBAPP_SECRET_KEY`. Cookies are HttpOnly, SameSite=Lax, and HTTPS-only in production.
- **Any visitor could restore server backups**: "Restore" on the watchlist page overwrote every user's watchlists and exposed server file paths. Now only available in debug mode or with `KRONOS_ADMIN_TOOLS=true`.
- **Wrong dividend yields**: Yahoo now returns yields in percent, so AAPL showed 32% instead of 0.32%. Fixed for every page.
- **Third-party brand names**: removed "Pluang-style" and a TradingView mention from visible text (could imply affiliation).

## Open risks that need your decision ❌

1. **Investment-advice licensing (biggest risk).** Kronos shows buy zones, stop-losses, sell targets and
   position sizes from the user's own account size. In Indonesia, giving investment advice as a business
   needs an OJK licence (Penasihat Investasi, UU Pasar Modal). In the US, personalised advice can make you
   an investment adviser (SEC). Free, impersonal, educational tools are lower risk; charging money or
   tailoring advice raises it sharply. The Terms disclaim this, but disclaimers don't override licensing rules.
   **Ask a lawyer before you monetise or market this publicly.**
2. **Data-source terms.** `yfinance` uses Yahoo Finance's unofficial endpoints. Yahoo's terms are for personal use
   and forbid redistribution. NewsAPI's free plan is for development only, and Twelve Data / Alpha Vantage free plans
   are for personal use. A public site needs licensed data plans.
3. **Gemini free tier.** On Google's unpaid Gemini API tier, prompts may be used to improve Google's products, and the
   free tier may not be used for apps that serve users in the EEA, UK or Switzerland. Use a paid tier for a public launch,
   or turn chat off for those regions.
4. **Google Fonts.** Loading fonts from Google sends each visitor's IP to Google. A German court ruled that a GDPR
   breach in 2022. This is disclosed now; the clean fix is to self-host the three fonts (all OFL-licensed).
5. **Server logs.** The dev server logs IP addresses and requested URLs. On a real host, set a short log retention period.
6. **Hero image licences**: see item 19.

## Laws considered

- Indonesia: Personal Data Protection Law (UU No. 27/2022, fully in force since October 2024), the ITE Law, and
  capital-market rules on investment advice (UU No. 8/1995 and OJK regulations). The app's IDX and IDR support
  suggests Indonesian users.
- EU/UK GDPR and ePrivacy (cookies) if EU or UK visitors can use it.
- US: SEC investment-adviser rules; the CCPA thresholds likely don't apply to a free hobby project.
- Accessibility: WCAG 2.1 AA as the reference standard (required by the EU Accessibility Act and the US ADA case law).

## Before going public

1. Fill in `OPERATOR_*` in `.env` (name, email, country, and an address if you run it as a business).
2. Set `WEBAPP_DEBUG=false` and a random `WEBAPP_SECRET_KEY`; serve over HTTPS.
3. Decide on items 1–4 under Open risks.
4. Have a lawyer review `/privacy`, `/terms`, `/cookies` and `/refunds`.
