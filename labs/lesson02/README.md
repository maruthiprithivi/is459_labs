# Lesson 2 lab: collecting data from a real API

**Use case.** ShopLah wants to let shoppers pay with crypto on 12.12. At checkout it shows the price in the coin and holds that price for 15 minutes while the shopper pays. To do that it needs live prices, so you collect them from a real public API: Coinbase's market data. Then you decide which coin ShopLah can safely offer.

**What you call.** The Coinbase Exchange public API, `https://api.exchange.coinbase.com`. It needs no key and no sign-up, and allows 10 requests a second per IP address. You only read public market data: no account, no trading.

**Live and replay.** Step 1 calls the real API, so your numbers are live. Steps 2 to 5 use a recorded copy of the same endpoints that runs inside the lab (`http://localhost:8000/cb`), so everyone gets the same numbers for the discussion. If the real API can't be reached (no Wi-Fi, a firewall), every step uses the replay automatically. Add `--live` to steps 2 and 4 to try them against the real API.

The replay holds real 15-minute candles for BTC, ETH and SOL from 16 Nov 05:00 to 17 Nov 05:00 Singapore time (2026). Its list of single trades is generated in Coinbase's format, so that paging and polling give the same result on every laptop.

**Time:** about 30 minutes in class: 15 to 20 minutes to run and explore, then 10 to 15 minutes of discussion. **You need:** the lab container running (see the main README).

Web scraping (XPath and Scrapy) is practised in the AWS session that follows, not in this lab.

<!-- generated:arch -->
## How this week connects

| | |
| --- | --- |
| **You need** | Nothing from Week 1. The replay runs inside the lab. |
| **Ideas it builds on** | Week 1 step 3 received a live stream. This week you have to ask for data yourself |
| **Leads to** | Week 3 reads another API with pages, a key and a rate limit<br>Week 7 polls again, but from Kafka |

**Connect the weeks (optional).** Compare step 4 with Week 1 step 3. In which one can you miss an event, and why?

The whole route is in [the learning path](../../docs/LEARNING-PATH.md).

## How the lab fits together

```mermaid
flowchart LR
  subgraph lab["lab container"]
    direction TB
    s1["1 · Call a real API"]
    s2["2 · Pull 24 h of candles<br/>one call per coin"]
    s3["3 · Pages and rate limits<br/>CB-AFTER cursor, 429"]
    s4["4 · Poll for new trades"]
    s5["5 · Value: one decision"]
  end
  cb[("Coinbase Exchange public API<br/>internet · no key")]
  rp[["sim container :8000<br/>/cb replay: same paths, recorded data"]]
  subgraph data["data/lesson02/"]
    c[("candles.parquet")]
    t[("trades.parquet")]
  end
  s1 -- "live (replay if offline)" --> cb
  s2 -- "replay by default<br/>(--live: real API)" --> rp
  s3 --> rp
  s4 --> rp
  s2 --> c
  s3 --> t
  c --> s5
  s5 --> out(["is a 15-minute price hold safe?"])
```

## Run it on macOS or Windows

Open the `is459_labs` folder in Terminal (macOS) or PowerShell (Windows). The launcher runs the same step inside the container on both systems, so your numbers match everyone else's.

| | macOS (Terminal) | Windows (PowerShell) |
| --- | --- | --- |
| Start the lab | `./lab.sh start` | `.\lab.ps1 start` |
| Step 1 | `./lab.sh step 2 1` | `.\lab.ps1 step 2 1` |
| Step 2 | `./lab.sh step 2 2` | `.\lab.ps1 step 2 2` |
| Step 3 | `./lab.sh step 2 3` | `.\lab.ps1 step 2 3` |
| Step 4 | `./lab.sh step 2 4` | `.\lab.ps1 step 2 4` |
| Step 5 | `./lab.sh step 2 5` | `.\lab.ps1 step 2 5` |
| All steps in order | `./lab.sh week 2` | `.\lab.ps1 week 2` |
| Something wrong? | `./lab.sh doctor` | `.\lab.ps1 doctor` |

The longer `docker compose exec lab python labs/...` commands below do exactly the same thing and also work in both shells. If PowerShell blocks the script, see [Windows: scripts are disabled](../../docs/TROUBLESHOOTING.md#windows-running-scripts-is-disabled).
<!-- /generated:arch -->

## The in-class path (15 to 20 minutes)

| Step | Command | Minutes |
| --- | --- | --- |
| 1 · Call a real API | `docker compose exec lab python labs/lesson02/step1_explore.py` | 3 |
| 2 · Pull 24 hours of prices | `docker compose exec lab python labs/lesson02/step2_candles.py` | 4 |
| 3 · Pages and rate limits | `docker compose exec lab python labs/lesson02/step3_paginate.py` | 4 |
| 4 · Poll: "anything new?" | `docker compose exec lab python labs/lesson02/step4_poll.py` | 3 |
| 5 · Value: one decision | `docker compose exec lab python labs/lesson02/step5_value.py` | 3 |

Keep your output on screen: the discussion questions are answered from it.

## Lab questions

Answer these from your own output, then we discuss them together in class.

1. **Payload.** In which type does the price arrive in a ticker, and in a candle? How do you know what the six numbers in a candle mean? What would go wrong if you skipped the conversion?
2. **Pull.** How many calls and how many rows did 24 hours of candles for three coins take? How many calls would a week take, and why can't you get it in one?
3. **Pages and limits.** How many calls did 1,000 trades take? At which request did the first 429 arrive when you went too fast? What should a polite client do?
4. **Poll.** Of 20 polls, how many brought a new trade? How many trades did polling miss? When would you ask the server to push instead?
5. **Value.** Which coin had the biggest move inside 15 minutes, and how big was it? Is a 15-minute price hold safe for ShopLah, and what would you change?

## Step 1 · Call a real API

```bash
docker compose exec lab python labs/lesson02/step1_explore.py
```

One GET request lists the markets; three more fetch the latest price of BTC, ETH and SOL. Look at the status code, the content type, the field names and the types before you use the data. Try the same call without Python:

```bash
docker compose exec lab curl -s https://api.exchange.coinbase.com/products/BTC-USD/ticker
```

## Step 2 · Pull 24 hours of prices

```bash
docker compose exec lab python labs/lesson02/step2_candles.py
```

A candle summarises one time bucket: lowest, highest, first and last price, and volume. The payload is a list of lists with no field names, newest first, with the time in seconds since 1970. The step names the columns, converts the time to Singapore time, sorts, and saves `data/lesson02/candles.parquet`. Then it asks for a whole week in one call, which the API refuses.

## Step 3 · Pages and rate limits

```bash
docker compose exec lab python labs/lesson02/step3_paginate.py
```

Trades come 100 at a time. The `CB-AFTER` response header is the cursor for the next page. The step collects 1,000 trades politely, then sends 30 calls with no pause to show HTTP 429 and `Retry-After`.

## Step 4 · Poll

```bash
docker compose exec lab python labs/lesson02/step4_poll.py
```

Twenty polls, two seconds apart. Count the polls that brought nothing new and the trades that happened between polls and were never seen.

## Step 5 · Value

```bash
docker compose exec lab python labs/lesson02/step5_value.py
```

For each coin: the biggest move inside one 15-minute window, what that does to a US$100 basket, and how many windows moved more than 0.5%.

## Going further

- Run step 2 with `--live`, then step 5 again. Did the answer change with today's prices?
- Change `LIMIT` in `step5_value.py` to 1.0. Which coins pass now?
- Pull 5-minute candles (`granularity=300`) for 24 hours from the live API. How many calls do you need?
- Read the API reference: https://docs.cdp.coinbase.com/exchange/reference
- Real-time challenge: Coinbase also has a WebSocket feed. What would step 4 look like if the server pushed each trade to you?

## For the teaching team

`python3 labs/lesson02/record_snapshot.py` (run on your laptop, not in the container) replaces the replay with a fresh recording of the last 24 hours. The discussion answers change with it, so rerun the steps and update `instructor/ANSWERS.md` afterwards.

Prices are for a data exercise only. Nothing here is financial advice.
