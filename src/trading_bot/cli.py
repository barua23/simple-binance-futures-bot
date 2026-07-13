import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from .bot import BasicBot, setup_logging

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def validate_positive_float(value):
    try:
        value = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a number")

    if value <= 0:
        raise argparse.ArgumentTypeError("must be > 0")

    return value


def print_order_summary(args):
    summary = {
        "symbol": args.symbol,
        "side": getattr(args, "side", None),
        "order_type": args.cmd.upper(),
        "quantity": getattr(args, "qty", None),
    }
    if hasattr(args, "price"):
        summary["price"] = getattr(args, "price", None)
    if hasattr(args, "stop"):
        summary["stop"] = getattr(args, "stop", None)

    print("Order request summary:")
    print(json.dumps(summary, indent=2))


def print_order_response(res):
    response = {
        "orderId": res.get("orderId"),
        "status": res.get("status"),
        "executedQty": res.get("executedQty"),
    }
    if res.get("avgPrice") is not None:
        response["avgPrice"] = res.get("avgPrice")

    print("Order response details:")
    print(json.dumps(response, indent=2))
    print(f"Success: {res.get('status', 'UNKNOWN')}")


def main():
    load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)
    setup_logging()

    parser = argparse.ArgumentParser(
        prog="basic-bot",
        description="Simplified Binance Futures (USDT-M) Testnet Bot",
    )

    parser.add_argument(
        "--api-key",
        help="Binance API key (or set BINANCE_API_KEY)",
    )
    parser.add_argument(
        "--api-secret",
        help="Binance API secret (or set BINANCE_API_SECRET)",
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv(
            "BINANCE_FUTURES_BASE_URL",
            "https://testnet.binancefuture.com",
        ),
        help="Futures Testnet base URL",
    )
    parser.add_argument(
        "--leverage",
        type=int,
        default=int(os.getenv("DEFAULT_LEVERAGE", "5")),
        help="Leverage to set before trading",
    )
    parser.add_argument(
        "--symbol",
        default=os.getenv("DEFAULT_SYMBOL", "BTCUSDT"),
        help="Default symbol (e.g., BTCUSDT)",
    )

    sub = parser.add_subparsers(dest="cmd", required=True)

    p_m = sub.add_parser("market", help="Place a market order")
    p_m.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        help="Order side",
    )
    p_m.add_argument(
        "--qty",
        required=True,
        type=validate_positive_float,
        help="Quantity (contract size)",
    )

    p_l = sub.add_parser("limit", help="Place a limit order")
    p_l.add_argument("--side", required=True, choices=["BUY", "SELL"])
    p_l.add_argument(
        "--qty",
        required=True,
        type=validate_positive_float,
    )
    p_l.add_argument(
        "--price",
        required=True,
        type=validate_positive_float,
    )
    p_l.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK", "GTX"],
    )

    p_sl = sub.add_parser("stop-limit", help="Place a stop-limit order")
    p_sl.add_argument("--side", required=True, choices=["BUY", "SELL"])
    p_sl.add_argument(
        "--qty",
        required=True,
        type=validate_positive_float,
    )
    p_sl.add_argument(
        "--stop",
        required=True,
        type=validate_positive_float,
        help="Trigger price",
    )
    p_sl.add_argument(
        "--price",
        required=True,
        type=validate_positive_float,
        help="Limit price",
    )
    p_sl.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK", "GTX"],
    )

    p_s = sub.add_parser("status", help="Get order status")
    p_s.add_argument("--order-id", type=int)
    p_s.add_argument("--client-id")

    p_c = sub.add_parser("cancel", help="Cancel an order")
    p_c.add_argument("--order-id", type=int)
    p_c.add_argument("--client-id")

    sub.add_parser("balance", help="Show futures account balances")

    args = parser.parse_args()

    bot = BasicBot(
        api_key=args.api_key,
        api_secret=args.api_secret,
        testnet=True,
        base_url=args.base_url,
    )

    if args.cmd in {"market", "limit", "stop-limit"}:
        try:
            bot.set_leverage(args.symbol, args.leverage)
            bot.set_margin_type(args.symbol, "ISOLATED")
        except Exception:
            pass

    try:
        if args.cmd == "market":
            print_order_summary(args)
            res = bot.place_market_order(
                args.symbol,
                args.side,
                args.qty,
            )

        elif args.cmd == "limit":
            print_order_summary(args)
            res = bot.place_limit_order(
                args.symbol,
                args.side,
                args.qty,
                args.price,
                args.tif,
            )

        elif args.cmd == "stop-limit":
            print_order_summary(args)
            res = bot.place_stop_limit(
                args.symbol,
                args.side,
                args.qty,
                args.stop,
                args.price,
                args.tif,
            )

        elif args.cmd == "status":
            if not args.order_id and not args.client_id:
                raise SystemExit("Provide --order-id or --client-id")

            res = bot.get_order(
                args.symbol,
                args.order_id,
                args.client_id,
            )

        elif args.cmd == "cancel":
            if not args.order_id and not args.client_id:
                raise SystemExit("Provide --order-id or --client-id")

            res = bot.cancel_order(
                args.symbol,
                args.order_id,
                args.client_id,
            )

        elif args.cmd == "balance":
            res = bot.get_balance()

        else:
            raise SystemExit("Unknown command")

        if args.cmd in {"market", "limit", "stop-limit"}:
            print_order_response(res)

        print(json.dumps(res, indent=2, default=str))

    except Exception as e:
        print("Success: False")
        print(json.dumps({"error": str(e)}, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
