# Kraken API env template

This bundle contains a ready-to-edit `.env` for Kraken Spot and Kraken Futures.

## What to fill in
- `KRAKEN_FUTURES_API_KEY` and `KRAKEN_FUTURES_API_SECRET`: create on **futures.kraken.com** and grant only:
  - Funds: **Query**
  - Orders & trades: **Query open**, **Query closed**, **Create & modify orders**, **Cancel & close orders**
  - Data: **Query ledger entries** (optional: Export data)
  - **Do NOT** enable Withdraw or Earn
- If you also trade Spot, set `KRAKEN_SPOT_*` keys as well (keys are created on the main Kraken site).

## Endpoints
- Spot REST: `https://api.kraken.com`
- Spot WS public: `wss://ws.kraken.com` ; private: `wss://ws-auth.kraken.com`
- Futures REST: `https://futures.kraken.com/derivatives/api/v3`
- Futures WS: `wss://futures.kraken.com/ws/v1`

## Security hardening
- Enable **IP address restriction** on the API key (server/static IPs).
- Keep **Withdraw** permission OFF.
- Store this file outside of your repo or in a secret manager.
- Rotate keys periodically.

## Notes for WebSockets
- Spot private WS needs a token from `/0/private/GetWebSocketsToken` (use your Spot REST API credentials).
- Futures WS is authenticated with your Futures key when needed by your library.

## Symbols
- Futures examples: `PI_XBTUSD` (BTC perpetual), `PI_ETHUSD` (ETH perpetual).
- Spot examples: `XBT/USD`, `ETH/USD`.

## Using this file
1) Rename `kraken_env_example.env` to `.env`
2) Paste your keys
3) Start your bot
