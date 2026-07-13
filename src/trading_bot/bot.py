import os
import logging
import tempfile
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional, Dict, Any

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from dotenv import load_dotenv

DEFAULT_LOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "logs",
    "bot.log",
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER_VALUES = {
    "your_actual_api_key",
    "your_actual_secret_key",
    "your_testnet_api_key",
    "your_testnet_api_secret",
    "your_api_key",
    "your_api_secret",
    "api_key",
    "api_secret",
}


def _is_placeholder_credential(value: Optional[str]) -> bool:
    if value is None:
        return True
    normalized = value.strip().lower()
    return not normalized or normalized in PLACEHOLDER_VALUES or "your_" in normalized


def setup_logging(log_path: str = DEFAULT_LOG_PATH, level: int = logging.INFO) -> None:
    logger = logging.getLogger()
    logger.setLevel(level)
    logger.handlers = []

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    ch.setLevel(level)

    logger.addHandler(ch)

    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        fh = RotatingFileHandler(log_path, maxBytes=2_000_000, backupCount=3)
    except (PermissionError, OSError):
        fallback_path = os.path.join(tempfile.gettempdir(), "bot.log")
        fh = RotatingFileHandler(fallback_path, maxBytes=2_000_000, backupCount=3)
        logger.warning("Falling back to writable log file: %s", fallback_path)

    fh.setFormatter(fmt)
    fh.setLevel(level)
    logger.addHandler(fh)


class BasicBot:
    """Binance Futures Testnet trading bot."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        testnet: bool = True,
        base_url: Optional[str] = None,
    ):
        load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)

        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if _is_placeholder_credential(self.api_key) or _is_placeholder_credential(self.api_secret):
            raise ValueError(
                "API credentials are missing or still placeholders. Set BINANCE_API_KEY and BINANCE_API_SECRET in .env with your real Binance testnet keys."
            )

        self.client = Client(self.api_key, self.api_secret, testnet=False, demo=False, ping=False)
        self.client.session.trust_env = False
        self.client.session.proxies = {}
        self.client.session.verify = False

        self.base_url = (
            base_url
            or os.getenv("BINANCE_FUTURES_BASE_URL")
            or "https://testnet.binancefuture.com"
        ).rstrip("/")

        self.client.API_URL = self.base_url

        if hasattr(self.client, "FUTURES_URL"):
            self.client.FUTURES_URL = f"{self.base_url}/fapi"

        self.logger = logging.getLogger(self.__class__.__name__)

    def set_leverage(self, symbol: str, leverage: int) -> Dict[str, Any]:
        try:
            res = self.client.futures_change_leverage(
                symbol=symbol.upper(),
                leverage=int(leverage),
            )
            self.logger.info(
                "SET LEVERAGE request=%s response=%s",
                {"symbol": symbol, "leverage": leverage},
                res,
            )
            return res
        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error setting leverage: %s", e)
            raise

    def set_margin_type(
        self,
        symbol: str,
        margin_type: str = "ISOLATED",
    ) -> Dict[str, Any]:
        margin_type = margin_type.upper()

        if margin_type not in ("ISOLATED", "CROSSED"):
            raise ValueError("margin_type must be ISOLATED or CROSSED")

        try:
            res = self.client.futures_change_margin_type(
                symbol=symbol.upper(),
                marginType=margin_type,
            )
            self.logger.info(
                "SET MARGIN TYPE request=%s response=%s",
                {"symbol": symbol, "marginType": margin_type},
                res,
            )
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.warning("Margin type change issue: %s", e)
            raise

    def get_balance(self) -> Dict[str, Any]:
        try:
            res = self.client.futures_account_balance()
            self.logger.info("GET BALANCE response=%s", res)
            return {"balances": res}

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error fetching balance: %s", e)
            raise

    def get_price(self, symbol: str) -> Dict[str, Any]:
        try:
            res = self.client.futures_symbol_ticker(symbol=symbol.upper())
            self.logger.info(
                "GET PRICE request=%s response=%s",
                {"symbol": symbol},
                res,
            )
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error fetching price: %s", e)
            raise

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        side = side.upper()

        if side not in ("BUY", "SELL"):
            raise ValueError("side must be BUY or SELL")

        if quantity <= 0:
            raise ValueError("quantity must be > 0")

        payload = dict(
            symbol=symbol.upper(),
            side=side,
            type="MARKET",
            quantity=quantity,
        )

        if reduce_only:
            payload["reduceOnly"] = True

        try:
            res = self.client.futures_create_order(**payload)
            self.logger.info("MARKET ORDER request=%s response=%s", payload, res)
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error placing market order: %s", e)
            raise

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        tif: str = "GTC",
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        side = side.upper()
        tif = tif.upper()

        if side not in ("BUY", "SELL"):
            raise ValueError("side must be BUY or SELL")

        if quantity <= 0 or price <= 0:
            raise ValueError("quantity and price must be > 0")

        if tif not in ("GTC", "IOC", "FOK", "GTX"):
            raise ValueError(
                "Invalid timeInForce for futures: choose GTC, IOC, FOK, or GTX"
            )

        payload = dict(
            symbol=symbol.upper(),
            side=side,
            type="LIMIT",
            timeInForce=tif,
            quantity=quantity,
            price=price,
        )

        if reduce_only:
            payload["reduceOnly"] = True

        try:
            res = self.client.futures_create_order(**payload)
            self.logger.info("LIMIT ORDER request=%s response=%s", payload, res)
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error placing limit order: %s", e)
            raise

    def place_stop_limit(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop: float,
        price: float,
        tif: str = "GTC",
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        """Place a stop-limit order."""

        side = side.upper()
        tif = tif.upper()

        if side not in ("BUY", "SELL"):
            raise ValueError("side must be BUY or SELL")

        if min(quantity, stop, price) <= 0:
            raise ValueError("quantity, stop, and price must be > 0")

        if tif not in ("GTC", "IOC", "FOK", "GTX"):
            raise ValueError("Invalid timeInForce")

        payload = dict(
            symbol=symbol.upper(),
            side=side,
            type="STOP",
            timeInForce=tif,
            quantity=quantity,
            price=price,
            stopPrice=stop,
            workingType="MARK_PRICE",
        )

        if reduce_only:
            payload["reduceOnly"] = True

        try:
            res = self.client.futures_create_order(**payload)
            self.logger.info("STOP-LIMIT ORDER request=%s response=%s", payload, res)
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error placing stop-limit order: %s", e)
            raise

    def get_order(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        symbol = symbol.upper()

        try:
            if order_id is not None:
                res = self.client.futures_get_order(
                    symbol=symbol,
                    orderId=int(order_id),
                )
            elif client_order_id is not None:
                res = self.client.futures_get_order(
                    symbol=symbol,
                    origClientOrderId=client_order_id,
                )
            else:
                raise ValueError("Provide order_id or client_order_id")

            self.logger.info(
                "GET ORDER request=%s response=%s",
                {
                    "symbol": symbol,
                    "order_id": order_id,
                    "client_order_id": client_order_id,
                },
                res,
            )
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error fetching order: %s", e)
            raise

    def cancel_order(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        symbol = symbol.upper()

        try:
            if order_id is not None:
                res = self.client.futures_cancel_order(
                    symbol=symbol,
                    orderId=int(order_id),
                )
            elif client_order_id is not None:
                res = self.client.futures_cancel_order(
                    symbol=symbol,
                    origClientOrderId=client_order_id,
                )
            else:
                raise ValueError("Provide order_id or client_order_id")

            self.logger.info(
                "CANCEL ORDER request=%s response=%s",
                {
                    "symbol": symbol,
                    "order_id": order_id,
                    "client_order_id": client_order_id,
                },
                res,
            )
            return res

        except (BinanceAPIException, BinanceRequestException) as e:
            self.logger.exception("Error cancelling order: %s", e)
            raise
