"""Market-data provider boundary. Replace DemoProvider with a licensed Forex feed."""
from datetime import datetime, timedelta, timezone
import math, random

class DemoProvider:
    name = "DEMO — synthetic data"

    def candles(self, symbol: str = "EURUSD", timeframe: str = "1h", limit: int = 500):
        # Deterministic demo series, clearly not real market prices.
        seed = sum(ord(c) for c in symbol + timeframe)
        rng = random.Random(seed)
        base = 1.08 if symbol == "EURUSD" else (1.27 if symbol == "GBPUSD" else 150.0)
        step = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}.get(timeframe, 3600)
        now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        price = base
        out = []
        for i in range(limit, 0, -1):
            drift = rng.uniform(-0.0018, 0.0018) * (base / 100)
            o = price
            c = max(base * 0.5, o + drift)
            h = max(o, c) + abs(rng.uniform(0, 0.0008 * base / 100))
            l = min(o, c) - abs(rng.uniform(0, 0.0008 * base / 100))
            t = int((now - timedelta(seconds=step*i)).timestamp())
            out.append({"time": t, "open": o, "high": h, "low": l, "close": c, "volume": rng.randint(50, 500)})
            price = c
        return out

provider = DemoProvider()
