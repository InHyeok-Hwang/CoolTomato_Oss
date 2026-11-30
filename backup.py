"""Versioned, portable account backups. No credentials or executable data."""
import json
import re
import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import db
import trading
from market import FIRST_DAY, LAST_DAY, SYMBOLS, UPBIT, STOCK, DEMO

MAX_BYTES = 2 * 1024 * 1024
MAX_TRADES = 5000
FORMAT = "cooltomato-account"
ACCOUNT = ("scenario", "initial_cash", "cash", "start_day", "current_day", "finished")
TABLES = {
    "positions": ("symbol", "units", "cost"),
    "trades": ("request_id", "symbol", "side", "units", "unit_price", "amount",
               "source", "as_of", "fetched_at", "simulated_day"),
    "checkpoints": ("day", "total"),
}


class BackupError(ValueError):
    pass


def require(condition):
    if not condition:
        raise BackupError("백업의 형식이나 계좌 데이터가 올바르지 않아요.")


def fields(value, names):
    require(type(value) is dict and set(value) == set(names))


def integer(value, minimum=0, maximum=trading.SQLITE_MAX_INTEGER):
    require(type(value) is int and minimum <= value <= maximum)


def day(value):
    require(type(value) is str and len(value) == 10)
    try:
        require(date.fromisoformat(value).isoformat() == value)
    except ValueError:
        raise BackupError("백업 날짜가 올바르지 않아요.") from None
    require(FIRST_DAY <= value <= LAST_DAY)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def decode(raw):
    require(0 < len(raw) <= MAX_BYTES)
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=lambda _: require(False))
        validate(data)
        return data
    except (UnicodeError, ValueError, TypeError, KeyError, OverflowError, RecursionError, InvalidOperation) as error:
        raise BackupError("올바른 토마토 계좌 JSON 백업 파일을 선택해 주세요.") from error


def validate(data):
    fields(data, ("format", "version", "account", *TABLES))
    require(data["format"] == FORMAT and type(data["version"]) is int and data["version"] == 1)
    account = data["account"]
    fields(account, ACCOUNT)
    require(type(account["scenario"]) is str and account["scenario"] in trading.SCENARIOS)
    integer(account["initial_cash"], 1, trading.MAX_CASH)
    integer(account["cash"])
    integer(account["finished"], 0, 1)
    for key in ("start_day", "current_day"):
        day(account[key])
    require(account["start_day"] < LAST_DAY and account["start_day"] <= account["current_day"])
    preset = trading.SCENARIOS[account["scenario"]][1]
    require(preset is None or preset == account["initial_cash"])
    for table, names in TABLES.items():
        rows = data[table]
        require(type(rows) is list and len(rows) <= (MAX_TRADES if table == "trades" else 182))
        for row in rows:
            fields(row, names)

    # Replay ledger arithmetic independently of external prices before any DB write.
    cash = account["initial_cash"]
    holdings = {}
    requests = set()
    previous_day = account["start_day"]
    for row in data["trades"]:
        symbol = row["symbol"]
        require(type(symbol) is str and symbol in SYMBOLS)
        require(type(row["request_id"]) is str and
                re.fullmatch(r"[0-9a-f]{32}", row["request_id"]) is not None)
        require(row["request_id"] not in requests)
        requests.add(row["request_id"])
        require(row["side"] in ("buy", "sell"))
        integer(row["units"], 1, trading.MAX_ORDER_UNITS * trading.scale(symbol))
        integer(row["amount"], 1)
        day(row["simulated_day"])
        require(previous_day <= row["simulated_day"] <= account["current_day"])
        previous_day = row["simulated_day"]
        require(row["as_of"] == row["simulated_day"])
        allowed = (UPBIT,) if SYMBOLS[symbol].kind == "coin" else (STOCK, DEMO)
        require(row["source"] in allowed)
        require(type(row["fetched_at"]) is str and len(row["fetched_at"]) <= 40)
        require(datetime.fromisoformat(row["fetched_at"]).tzinfo is not None)
        require(type(row["unit_price"]) is str and
                re.fullmatch(r"[0-9]{1,13}(?:\.[0-9]{1,24})?", row["unit_price"]) is not None)
        price = Decimal(row["unit_price"])
        require(0 < price <= 10**12)
        require(trading.won(price * trading.quantity(symbol, row["units"])) == row["amount"])
        units, cost = holdings.get(symbol, (0, 0))
        if row["side"] == "buy":
            require(cash >= row["amount"])
            cash -= row["amount"]
            units += row["units"]
            cost += row["amount"]
        else:
            require(units >= row["units"])
            remaining = units - row["units"]
            cost = trading.won(Decimal(cost) * remaining / units)
            units = remaining
            cash += row["amount"]
        integer(cash)
        integer(units)
        integer(cost)
        if units:
            holdings[symbol] = (units, cost)
        else:
            holdings.pop(symbol, None)
    actual = {}
    for row in data["positions"]:
        require(type(row["symbol"]) is str and row["symbol"] in SYMBOLS)
        require(row["symbol"] not in actual)
        integer(row["units"], 1)
        integer(row["cost"])
        actual[row["symbol"]] = (row["units"], row["cost"])
    require(actual == holdings and cash == account["cash"])

    checkpoints = data["checkpoints"]
    require(bool(checkpoints))
    previous_day = ""
    for row in checkpoints:
        day(row["day"])
        integer(row["total"])
        require(account["start_day"] <= row["day"] <= account["current_day"])
        require(previous_day < row["day"])
        previous_day = row["day"]
    require(checkpoints[0]["day"] == account["start_day"])
    require(checkpoints[-1]["day"] == account["current_day"])
    if len(checkpoints) > 1:
        require(checkpoints[0]["total"] == account["initial_cash"])
    # Checkpoint prices cannot be authenticated without the historical provider.
    # This is a personal backup, not a signed score or competition submission.


def export_account(connection):
    with connection:
        connection.execute("BEGIN")
        current = trading.account(connection)
        if current is None:
            raise BackupError("먼저 투자 계좌를 시작해 주세요.")
        data = {"format": FORMAT, "version": 1,
                "account": {key: current[key] for key in ACCOUNT}}
        for table, columns in TABLES.items():
            order = "id" if table == "trades" else ("symbol" if table == "positions" else "day")
            data[table] = [dict(row) for row in connection.execute(
                f"SELECT {', '.join(columns)} FROM {table} ORDER BY {order}")]
    raw = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    if len(raw) > MAX_BYTES or len(data["trades"]) > MAX_TRADES:
        raise BackupError("백업 한도(2MiB 또는 거래 5,000건)를 초과했어요.")
    decode(raw)  # Every downloadable file must also be restorable.
    return raw


def restore_account(connection, data, expected_account_id):
    validate(data)
    with db.transaction(connection):
        current = trading.account(connection)
        require((str(current["id"]) if current else "") == expected_account_id)
        for table in ("trades", "positions", "checkpoints", "account"):
            connection.execute(f"DELETE FROM {table}")
        # AUTOINCREMENT creates a fresh ID: old tabs cannot submit stale orders.
        account = data["account"]
        connection.execute(f"INSERT INTO account ({', '.join(ACCOUNT)}) VALUES ({', '.join('?' for _ in ACCOUNT)})",
                           [account[key] for key in ACCOUNT])
        for table, columns in TABLES.items():
            for original in data[table]:
                row = dict(original)
                if table == "trades":
                    row["request_id"] = secrets.token_hex(16)
                connection.execute(
                    f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
                    [row[key] for key in columns])
