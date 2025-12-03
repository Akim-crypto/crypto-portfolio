from dataclasses import dataclass, field, asdict
from typing import Dict, List
import json
from pathlib import Path

from prices import fetch_prices_usd


# ---------- Модели ----------

@dataclass
class Trade:
    symbol: str
    quantity: float
    price: float
    side: str  # 'buy' или 'sell'


@dataclass
class Position:
    quantity: float = 0.0
    avg_price: float = 0.0


@dataclass
class Portfolio:
    trades: List[Trade] = field(default_factory=list)
    positions: Dict[str, Position] = field(default_factory=dict)
    realized_pnl: float = 0.0  # суммарный реализованный PnL

    def add_trade(self, trade: Trade) -> None:
        """Добавить сделку и обновить позицию + реализованный PnL (FIFO по средней)."""
        self.trades.append(trade)
        pos = self.positions.get(trade.symbol, Position())

        if trade.side == "buy":
            total_cost = pos.quantity * pos.avg_price + trade.quantity * trade.price
            new_qty = pos.quantity + trade.quantity
            pos.quantity = new_qty
            pos.avg_price = total_cost / new_qty if new_qty != 0 else 0.0

        elif trade.side == "sell":
            # простая модель: считаем, что продаём из текущей средней
            if trade.quantity > pos.quantity:
                trade_qty = pos.quantity
            else:
                trade_qty = trade.quantity

            self.realized_pnl += trade_qty * (trade.price - pos.avg_price)

            pos.quantity -= trade.quantity
            if pos.quantity < 0:
                pos.quantity = 0.0

        else:
            raise ValueError("side must be 'buy' or 'sell'")

        self.positions[trade.symbol] = pos

    def print_portfolio(self) -> None:
        """Показать позиции, реализованный и нереализованный PnL с live ценами."""
        if not self.positions:
            print("Портфель пуст.")
            return

        symbols = [s for s, p in self.positions.items() if p.quantity > 0]
        prices = fetch_prices_usd(symbols)
        unrealized_total = 0.0

        print("Текущий портфель:")
        for symbol, pos in self.positions.items():
            if pos.quantity <= 0:
                continue

            current_price = prices.get(symbol)
            if current_price is not None:
                market_value = pos.quantity * current_price
                cost_basis = pos.quantity * pos.avg_price
                unrealized_pnl = market_value - cost_basis
                unrealized_total += unrealized_pnl
                print(
                    f"{symbol}: qty={pos.quantity}, "
                    f"avg_price={pos.avg_price}, "
                    f"price={current_price}, "
                    f"unrealized_pnl={unrealized_pnl}"
                )
            else:
                print(
                    f"{symbol}: qty={pos.quantity}, "
                    f"avg_price={pos.avg_price}, "
                    f"цена недоступна"
                )

        print(f"Realized PnL: {self.realized_pnl}")
        print(f"Unrealized PnL: {unrealized_total}")


# ---------- Сохранение / загрузка ----------

PORTFOLIO_FILE = Path("portfolio.json")


def save_portfolio(portfolio: Portfolio, path: Path = PORTFOLIO_FILE) -> None:
    data = {
        "trades": [asdict(t) for t in portfolio.trades],
        "positions": {
            sym: asdict(pos) for sym, pos in portfolio.positions.items()
        },
        "realized_pnl": portfolio.realized_pnl,
    }
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def load_portfolio(path: Path = PORTFOLIO_FILE) -> Portfolio:
    if not path.exists():
        return Portfolio()

    data = json.loads(path.read_text())
    trades = [Trade(**t) for t in data.get("trades", [])]
    positions = {
        sym: Position(**pos_dict)
        for sym, pos_dict in data.get("positions", {}).items()
    }
    realized_pnl = data.get("realized_pnl", 0.0)
    return Portfolio(trades=trades, positions=positions, realized_pnl=realized_pnl)


# ---------- CLI ----------

def main():
    portfolio = load_portfolio()
    print("Портфель загружен (или создан новый).")

    while True:
        print("\n1. Добавить сделку")
        print("2. Показать портфель")
        print("3. Сохранить портфель")
        print("4. Выход")
        choice = input("Выберите пункт: ").strip()

        if choice == "1":
            symbol = input("Тикер (например, BTC): ").strip().upper()
            side = input("Тип (buy/sell): ").strip().lower()
            qty = float(input("Количество: ").strip())
            price = float(input("Цена за единицу: ").strip())

            trade = Trade(symbol=symbol, quantity=qty, price=price, side=side)
            portfolio.add_trade(trade)
            print("Сделка добавлена.")

        elif choice == "2":
            try:
                portfolio.print_portfolio()
            except Exception as e:
                print(f"Ошибка при получении цен: {e}")

        elif choice == "3":
            save_portfolio(portfolio)
            print("Портфель сохранён в portfolio.json.")

        elif choice == "4":
            save_portfolio(portfolio)
            print("Портфель сохранён. Выход.")
            break

        else:
            print("Неверный пункт меню.")


if __name__ == "__main__":
    main()
