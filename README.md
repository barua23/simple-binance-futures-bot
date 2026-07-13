# Binance Futures Testnet Trading Bot

A simple Python application that places MARKET, LIMIT, and STOP-LIMIT orders on the Binance Futures USDT-M Testnet using the `python-binance` library.

## Features

- Place MARKET orders
- Place LIMIT orders
- Place STOP-LIMIT orders
- Supports BUY and SELL orders
- Command-line interface using argparse
- Input validation
- Logging of API requests, responses, and errors
- Error handling for invalid input and API failures

## Requirements

- Python 3.9+
- Binance Futures Testnet account
- API Key and Secret

## Setup

Clone the repository.

```bash
git clone <repository-url>
cd binance-futures-testnet-bot
```

Create a virtual environment and install dependencies.

```bash
python -m venv .venv

# Windows
.\.venv\Scripts\activate

pip install -r requirements.txt
```

Create a `.env` file from the example.

```bash
copy .env.example .env
```

Update the values with your own Binance Futures Testnet credentials.

```ini
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_FUTURES_BASE_URL=https://testnet.binancefuture.com
DEFAULT_SYMBOL=BTCUSDT
DEFAULT_LEVERAGE=5
```

## Running the Application

Go to the source directory.

```bash
cd src
```

### Market Order

```bash
python -m trading_bot.cli --symbol BTCUSDT market --side BUY --qty 0.001
```

### Limit Order

```bash
python -m trading_bot.cli --symbol BTCUSDT limit --side SELL --qty 0.001 --price 95000 --tif GTC
```

### Stop-Limit Order

```bash
python -m trading_bot.cli --symbol BTCUSDT stop-limit --side SELL --qty 0.001 --stop 96000 --price 95500
```

### Check Order Status

```bash
python -m trading_bot.cli --symbol BTCUSDT status --order-id 123456789
```

### Cancel Order

```bash
python -m trading_bot.cli --symbol BTCUSDT cancel --order-id 123456789
```

### View Balance

```bash
python -m trading_bot.cli balance
```

## Logging

Application logs are stored in:

```
logs/bot.log
```

The log file contains API requests, responses, and errors.

For submission, the repository also includes:

```
submission_logs/market_order.log
submission_logs/limit_order.log
```

## Project Structure

```text
binance-futures-testnet-bot/
├── .env.example
├── requirements.txt
├── logs/
│   └── bot.log
└── src/
    └── trading_bot/
        ├── __init__.py
        ├── bot.py
        └── cli.py
```

## Assumptions

- Uses the Binance Futures USDT-M Testnet.
- API credentials are loaded from the `.env` file.
- Leverage and margin type are set before placing orders.
- Log files are created automatically when the application runs.
- A sample MARKET order and LIMIT order are recorded in `submission_logs/` for submission evidence.
