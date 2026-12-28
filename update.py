"""Rebuilds README.md, the month pages and data/delistings.csv from the free CryptoMarkets API. Standard library only: python3 update.py"""
import csv
import json
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

API = "https://cryptomarkets.cc/v1/listings?event=delisting&limit=500"
SITE = "https://cryptomarkets.cc"
UA = "crypto-delistings/1.0 (+https://github.com/cryptomarkets-cc/crypto-delistings)"
HERE = Path(__file__).resolve().parent
CSV = HERE / "data" / "delistings.csv"
FIELDS = ["trading_ends_utc", "exchange", "assets", "market", "published_utc", "title", "notice", "page"]
CREDIT = f"Data: [CryptoMarkets]({SITE})"


def fetch() -> dict:
    with urllib.request.urlopen(urllib.request.Request(API, headers={"User-Agent": UA}), timeout=60) as r:
        return json.load(r)


def row(i: dict) -> dict:
    more = i.get("moreAssets") or 0
    return {"trading_ends_utc": (i.get("effectiveAt") or "").replace(":00.000Z", "Z"), "exchange": i["exchange"], "assets": " ".join(i["assets"]) + (f" +{more}" if more else ""),
            "market": i.get("market") or "", "published_utc": i["publishedAt"][:16] + "Z", "title": i["title"], "notice": i["url"], "page": i.get("page") or ""}


def merge(old: list, new: list) -> list:
    """One row a notice, by its address; a newer reading replaces an older one, but never a known day by an empty one."""
    rows = {r["notice"]: r for r in old}
    for r in new:
        was = rows.get(r["notice"])
        rows[r["notice"]] = {**r, "trading_ends_utc": r["trading_ends_utc"] or (was or {}).get("trading_ends_utc", "")}
    return sorted(rows.values(), key=lambda r: (r["published_utc"], r["notice"]), reverse=True)


def md(s: str) -> str:
    return s.replace("|", "\\|").replace("[", "\\[").replace("]", "\\]").replace("<", "&lt;").replace("\n", " ")


def day(iso: str) -> str:
    d = datetime.strptime(iso[:10], "%Y-%m-%d")
    return f"{d:%b} {d.day}, {d.year}" + (f", {iso[11:16]} UTC" if len(iso) > 10 else "")


def coins(r: dict) -> str:
    names = r["assets"].split(" ") if r["assets"] else []
    extra = names.pop() if names and names[-1].startswith("+") else ""
    if not names:
        return "named in the notice"
    return ", ".join(names) + (f" and {extra[1:]} more" if extra else "")


def table(rows: list) -> list:
    out = ["| Trading ends | Exchange | Coins | Market | Exchange's notice | More |", "|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {day(r['trading_ends_utc']) if r['trading_ends_utc'] else 'not stated'} | {md(r['exchange'])} | {coins(r)} | {r['market'] or 'not stated'} | [{md(r['title'])}]({r['notice']}) | {f"[details]({r['page']})" if r['page'] else ''} |")
    return out


def month_name(m: str) -> str:
    return datetime.strptime(m, "%Y-%m").strftime("%B %Y")


def crypto(rows: list) -> list:
    return [r for r in rows if r["market"] != "tradfi"]


def slug(m: str) -> str:
    """"2027-01" -> "january-2027": the file here and the page on the site."""
    return datetime.strptime(m, "%Y-%m").strftime("%B-%Y").lower()


def month_page(m: str, rows: list, now: str, first: str) -> str:
    mine = sorted(rows, key=lambda r: r["trading_ends_utc"])
    n = len({a for r in mine for a in r["assets"].split() if not a.startswith("+")})
    x = len({r["exchange"] for r in mine})
    return "\n".join([
        f"# Crypto delistings in {month_name(m)}", "",
        f"As of {day(now)}, {x} exchange{'s' if x != 1 else ''} {'have' if x != 1 else 'has'} announced removals of {n} coin{'s' if n != 1 else ''} that take effect in {month_name(m)}, soonest first. A line can remove one pair, margin or futures market while the coin stays on the exchange's other markets. From notices published since {day(first)}.", "",
        *table(mine), "",
        f"Live version with prices, in nine languages: {SITE}/delistings/{slug(m)}", "",
        f"[All months](README.md) · [CSV](data/delistings.csv) · {CREDIT}", ""])


def readme(rows: list, now: str, months: list) -> str:
    ahead = sorted([r for r in rows if r["trading_ends_utc"] and r["trading_ends_utc"] >= (now if len(r["trading_ends_utc"]) > 10 else now[:10])], key=lambda r: r["trading_ends_utc"])
    recent = [r for r in rows if r not in ahead][:40]
    soon = "; ".join(f"{', '.join(r['assets'].split()) or 'see the notice'} ({r['exchange']}, {day(r['trading_ends_utc'][:10])})" for r in [x for x in ahead if x['assets'] and x['market'] in ('spot', '')][:6])
    return "\n".join([
        "# Crypto delistings calendar: a free delisting tracker", "",
        f"Which coins crypto exchanges are delisting, and when trading ends: Binance, Coinbase, Kraken, OKX, Bybit, Upbit, Bithumb, KuCoin, Gate, MEXC and more. Rebuilt four times a day from the exchanges' own notices. Updated {day(now)}.", "",
        f"**Do you hold one of these coins?** Free tool, no account: [check your coins]({SITE}/check) and see at once which exchanges are delisting them and when. Or get [free alerts]({SITE}/alerts) by e-mail or in the browser.", "",
        *([f"**Next to leave an exchange:** {soon}.", ""] if soon else []),
        "**By month:** " + " · ".join(f"[{month_name(m)}]({slug(m)}.md)" for m in months), "",
        "## Delistings still to come", "", *(table(ahead) if ahead else ["None announced with a date."]), "",
        "## Announced lately", "", *table(recent), "",
        "## Data", "",
        "[data/delistings.csv](data/delistings.csv) holds every notice since this repository started: when trading ends (UTC; empty when the notice states no day we could read), the exchange, the tickers, the market, when it was published, its title and address.", "",
        "- An exchange's notice always wins over this list. Open it before you act: withdrawals often close on a later day of their own.",
        "- A removed futures or margin market does not mean the coin leaves the exchange.",
        "- `update.py` rebuilds everything from the free [CryptoMarkets API](https://cryptomarkets.cc/developers) (no key needed).", "",
        "## The same, live", "",
        f"- [Delistings by month and exchange]({SITE}/delistings), with prices around each notice, in nine languages",
        "- [listing-alerts](https://github.com/cryptomarkets-cc/listing-alerts): the same notices in your own Telegram, Discord or Slack, free and open source",
        "- [crypto-withdrawals-suspended](https://github.com/cryptomarkets-cc/crypto-withdrawals-suspended): coins whose deposits or withdrawals are closed right now",
        f"- [Until when a delisted coin can be withdrawn]({SITE}/delistings/withdrawals), exchange by exchange",
        "- [exchange-delisting-warnings](https://github.com/cryptomarkets-cc/exchange-delisting-warnings): coins under a delisting warning now on Binance, Upbit, Bithumb, GOPAX and MEXC",
        "- [crypto-new-listings](https://github.com/cryptomarkets-cc/crypto-new-listings): which coins exchanges are listing now",
        "- [crypto-listings-delistings-2026](https://github.com/cryptomarkets-cc/crypto-listings-delistings-2026): the year in numbers, with every notice of 2026 as CSV",
        "- [crypto-alert-prompts](https://github.com/cryptomarkets-cc/crypto-alert-prompts): prompts that make ChatGPT, Claude or Gemini check the delistings of your coins every morning",
        "- [tokenized-stocks-list](https://github.com/cryptomarkets-cc/tokenized-stocks-list): which exchange trades which stock token",
        "- [binance-launchpool-history](https://github.com/cryptomarkets-cc/binance-launchpool-history): every Launchpool project and its token's price since",
        f"- [Calendar]({SITE}/listings/calendar) with an .ics feed; for AI assistants an [MCP server](https://github.com/cryptomarkets-cc/cryptomarkets-mcp)", "",
        f"{CREDIT}. The data is free to use with that visible link; the code is MIT. Not financial advice.", ""])


def main() -> None:
    got = fetch()
    assert len(got["items"]) > 20, "the answer is too short, nothing is rewritten"
    old = list(csv.DictReader(CSV.open(encoding="utf-8"))) if CSV.exists() else []
    rows = merge(old, [row(i) for i in got["items"] if not i.get("postponed")])
    CSV.parent.mkdir(exist_ok=True)
    with CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    by = defaultdict(list)
    for r in crypto(rows):
        if r["trading_ends_utc"] and r["assets"]:
            by[r["trading_ends_utc"][:7]].append(r)
    # The notices start on `first`: earlier months would be incomplete, and each page says from when they are read.
    first = min(r["published_utc"] for r in rows)[:10]
    months = [m for m in sorted(by, reverse=True) if f"{m}-01" >= first]
    for m in months:
        (HERE / f"{slug(m)}.md").write_text(month_page(m, by[m], now, first), encoding="utf-8")
    for f in HERE.glob("*-20[0-9][0-9].md"):  # a month page the data no longer makes
        if f.stem not in {slug(m) for m in months}:
            f.unlink()
    (HERE / "README.md").write_text(readme(crypto(rows), now, months), encoding="utf-8")
    print(len(rows), "notices,", len(months), "months")


if __name__ == "__main__":
    main()
