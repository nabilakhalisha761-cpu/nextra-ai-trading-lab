"""Small indicator and backtest engine. Signals are evaluated on closed bars."""
import math, re

def sma(values, n):
    out=[]
    for i in range(len(values)):
        out.append(sum(values[max(0,i-n+1):i+1])/n if i+1 >= n else None)
    return out

def ema(values, n):
    out=[None]*len(values)
    if len(values)<n: return out
    seed=sum(values[:n])/n
    out[n-1]=seed
    alpha=2/(n+1)
    prev=seed
    for i in range(n,len(values)):
        prev=values[i]*alpha+prev*(1-alpha)
        out[i]=prev
    return out

def rsi(values, n=14):
    out=[None]*len(values)
    if len(values)<=n: return out
    gains=[]; losses=[]
    for i in range(1,n+1):
        d=values[i]-values[i-1]; gains.append(max(d,0)); losses.append(max(-d,0))
    ag=sum(gains)/n; al=sum(losses)/n
    out[n]=100 if al==0 else 100-100/(1+ag/al)
    for i in range(n+1,len(values)):
        d=values[i]-values[i-1]
        ag=(ag*(n-1)+max(d,0))/n
        al=(al*(n-1)+max(-d,0))/n
        out[i]=100 if al==0 else 100-100/(1+ag/al)
    return out

def atr(candles, n=14):
    tr=[]
    for i,c in enumerate(candles):
        prev=candles[i-1]["close"] if i else c["close"]
        tr.append(max(c["high"]-c["low"], abs(c["high"]-prev), abs(c["low"]-prev)))
    return sma(tr,n)

def evaluate_script(script: str, candles):
    """Conservative parser for a small Pine-compatible subset and NEXTRA native DSL."""
    if len(script)>12000: raise ValueError("Script terlalu panjang (maksimum 12.000 karakter).")
    closes=[c["close"] for c in candles]
    opens=[c["open"] for c in candles]
    highs=[c["high"] for c in candles]
    lows=[c["low"] for c in candles]
    lines=[x.strip() for x in script.splitlines() if x.strip() and not x.strip().startswith("//")]
    plots={}
    buys=[False]*len(candles); sells=[False]*len(candles)

    def calc(expr):
        expr=expr.strip()
        m=re.fullmatch(r"(?:ta\.)?(sma|ema|rsi)\(\s*(close|open|high|low)\s*,\s*(\d{1,3})\s*\)",expr)
        if m:
            fn,src,n=m.group(1),m.group(2),int(m.group(3))
            if n<1 or n>500: raise ValueError("Periode indikator harus 1–500.")
            vals={"close":closes,"open":opens,"high":highs,"low":lows}[src]
            return {"sma":sma,"ema":ema,"rsi":rsi}[fn](vals,n)
        m=re.fullmatch(r"(?:ta\.)?atr\(\s*(\d{1,3})\s*\)",expr)
        if m:
            n=int(m.group(1))
            if not 1<=n<=500: raise ValueError("Periode ATR harus 1–500.")
            return atr(candles,n)
        if expr in ("close","open","high","low"):
            return {"close":closes,"open":opens,"high":highs,"low":lows}[expr]
        raise ValueError(f"Ekspresi belum didukung: {expr}")

    def condition(expr):
        m=re.fullmatch(r"(?:ta\.)?rsi\(\s*close\s*,\s*(\d{1,3})\s*\)\s*(<|>|<=|>=)\s*(\d+(?:\.\d+)?)",expr.strip())
        if not m: raise ValueError(f"Kondisi belum didukung: {expr}")
        vals=rsi(closes,int(m.group(1))); op=m.group(2); level=float(m.group(3))
        return [False if v is None else {"<":v<level,">":v>level,"<=":v<=level,">=":v>=level}[op] for v in vals]

    for line in lines:
        if line.startswith("@@") or line.startswith("indicator(") or line.startswith("strategy("):
            continue
        m=re.fullmatch(r"plot\(\s*(.+?)\s*\)",line)
        if m:
            expr=m.group(1)
            plots[expr]=calc(expr)
            continue
        m=re.fullmatch(r"(buy_when|sell_when)\(\s*(.+)\s*\)",line)
        if m:
            flags=condition(m.group(2))
            if m.group(1)=="buy_when": buys=flags
            else: sells=flags
            continue
        raise ValueError(f"Baris tidak didukung: {line}")
    if not plots and not any(buys) and not any(sells):
        raise ValueError("Tidak ada plot atau aturan sinyal yang dikenali.")
    return {"plots":plots,"buy_signals":buys,"sell_signals":sells}

def backtest(candles, buy, sell, initial=10000, risk_pct=1.0):
    cash=float(initial); position=None; trades=[]; equity=[]
    risk=max(0.01,min(float(risk_pct),10))/100
    for i,c in enumerate(candles):
        if position and (sell[i] or i==len(candles)-1):
            exit_price=c["open"] if i>position["entry_i"] else c["close"]
            pnl=(exit_price-position["entry"])*position["units"]
            cash+=pnl
            trades.append({"entry_time":position["time"],"exit_time":c["time"],"entry":position["entry"],"exit":exit_price,"pnl":pnl})
            position=None
        if not position and buy[i] and i+1<len(candles):
            entry=candles[i+1]["open"]
            units=(cash*risk)/max(entry*0.001,0.0000001)
            position={"entry":entry,"entry_i":i+1,"time":candles[i+1]["time"],"units":units}
        unrealized=(c["close"]-position["entry"])*position["units"] if position else 0
        equity.append(cash+unrealized)
    wins=sum(1 for t in trades if t["pnl"]>0)
    gross_profit=sum(t["pnl"] for t in trades if t["pnl"]>0)
    gross_loss=abs(sum(t["pnl"] for t in trades if t["pnl"]<0))
    peak=initial; max_dd=0
    for e in equity:
        peak=max(peak,e)
        if peak: max_dd=max(max_dd,(peak-e)/peak*100)
    return {"initial_capital":initial,"final_equity":equity[-1] if equity else initial,
            "net_profit":(equity[-1]-initial) if equity else 0,"trades":trades,
            "total_trades":len(trades),"win_rate":(wins/len(trades)*100 if trades else 0),
            "profit_factor":(gross_profit/gross_loss if gross_loss else None),
            "max_drawdown_pct":max_dd,"equity_curve":equity}
