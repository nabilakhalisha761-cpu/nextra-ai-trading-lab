from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .providers import provider
from .engine import evaluate_script, backtest

app=FastAPI(title="NEXTRA AI Trading Lab API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class ScriptRequest(BaseModel):
    symbol: str="EURUSD"
    timeframe: str="1h"
    script: str=Field(min_length=1,max_length=12000)
    candles: list[dict] | None=None

class BacktestRequest(ScriptRequest):
    initial_capital: float=10000
    risk_pct: float=1.0

@app.get("/api/health")
def health():
    return {"status":"ok","name":"NEXTRA AI Trading Lab","provider":provider.name}

@app.get("/api/candles")
def get_candles(symbol: str="EURUSD", timeframe: str="1h", limit: int=500):
    if symbol not in {"EURUSD","GBPUSD","USDJPY","AUDUSD","USDCAD","USDCHF","NZDUSD","XAUUSD"}:
        raise HTTPException(400,"Symbol belum tersedia.")
    if timeframe not in {"1m","5m","15m","1h","4h","1d"}: raise HTTPException(400,"Timeframe tidak valid.")
    return {"symbol":symbol,"timeframe":timeframe,"provider":provider.name,"demo":True,"candles":provider.candles(symbol,timeframe,max(50,min(limit,2000)))}

@app.post("/api/indicators")
def indicators(req: ScriptRequest):
    candles=req.candles or provider.candles(req.symbol,req.timeframe,500)
    try: return evaluate_script(req.script,candles)
    except ValueError as e: raise HTTPException(422,str(e))

@app.post("/api/backtest")
def run_backtest(req: BacktestRequest):
    candles=req.candles or provider.candles(req.symbol,req.timeframe,500)
    try:
        result=evaluate_script(req.script,candles)
        return backtest(candles,result["buy_signals"],result["sell_signals"],req.initial_capital,req.risk_pct)
    except ValueError as e: raise HTTPException(422,str(e))
