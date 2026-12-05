"use client";
import {useEffect,useRef,useState} from "react";
import {createChart, CandlestickSeries, LineSeries, type IChartApi, type ISeriesApi, type UTCTimestamp} from "lightweight-charts";

type Candle={time:number;open:number;high:number;low:number;close:number;volume:number};
const API="http://localhost:8000";
const starter=`//@version=6
indicator("NEXTRA RSI Lab", overlay=false)
plot(ta.rsi(close, 14))`;
const native=`// NEXTRA native strategy
plot(ta.rsi(close, 14))
buy_when(ta.rsi(close, 14) < 30)
sell_when(ta.rsi(close, 14) > 70)`;

export default function Home(){
 const host=useRef<HTMLDivElement>(null), chart=useRef<IChartApi|null>(null), candlesSeries=useRef<ISeriesApi<"Candlestick">|null>(null), indicatorSeries=useRef<ISeriesApi<"Line">|null>(null);
 const [candles,setCandles]=useState<Candle[]>([]),[symbol,setSymbol]=useState("EURUSD"),[tf,setTf]=useState("1h"),[mode,setMode]=useState("REPLAY"),[script,setScript]=useState(starter),[cursor,setCursor]=useState(0),[playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1),[status,setStatus]=useState("Loading demo candles…"),[result,setResult]=useState<any>(null),[busy,setBusy]=useState(false);
 useEffect(()=>{if(!host.current)return;const c=createChart(host.current,{layout:{background:{color:"#101827"},textColor:"#aab8ca"},grid:{vertLines:{color:"#1d2b3e"},horzLines:{color:"#1d2b3e"}},rightPriceScale:{borderColor:"#31435d"},timeScale:{borderColor:"#31435d",timeVisible:true},width:host.current.clientWidth,height:490});chart.current=c;candlesSeries.current=c.addSeries(CandlestickSeries,{upColor:"#22c995",downColor:"#ef6474",borderVisible:false,wickUpColor:"#22c995",wickDownColor:"#ef6474"});indicatorSeries.current=c.addSeries(LineSeries,{color:"#f6c85f",lineWidth:2,priceScaleId:""});const ro=new ResizeObserver(()=>c.applyOptions({width:host.current?.clientWidth||700}));ro.observe(host.current);return()=>{ro.disconnect();c.remove();chart.current=null}},[]);
 async function load(){setPlaying(false);setResult(null);setStatus("Loading…");try{const r=await fetch(`${API}/api/candles?symbol=${symbol}&timeframe=${tf}&limit=500`);if(!r.ok)throw new Error(await r.text());const d=await r.json();setCandles(d.candles);setCursor(d.candles.length-1);setStatus(`${d.provider} • ${d.candles.length} bars • synthetic demo data`)}catch(e:any){setStatus("API belum aktif. Jalankan backend sesuai README. "+e.message)}}
 useEffect(()=>{load()},[symbol,tf]);
 const visible=candles.slice(0,cursor+1);
 useEffect(()=>{if(!candlesSeries.current||!candles.length)return;candlesSeries.current.setData(visible.map(c=>({...c,time:c.time as UTCTimestamp})));chart.current?.timeScale().fitContent()},[candles,cursor]);
 useEffect(()=>{if(!playing)return;const id=setInterval(()=>setCursor(v=>{if(v>=candles.length-1){setPlaying(false);return v}return v+1}),Math.max(60,700/speed));return()=>clearInterval(id)},[playing,speed,candles.length]);
 async function run(kind:"indicators"|"backtest"){setBusy(true);try{const r=await fetch(`${API}/api/${kind}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({symbol,timeframe:tf,script,candles:visible,initial_capital:10000,risk_pct:1})});const d=await r.json();if(!r.ok)throw new Error(d.detail||"Request failed");setResult(d);if(kind==="indicators"){const expr=Object.keys(d.plots||{})[0];const vals=expr?d.plots[expr]:[];indicatorSeries.current?.setData(vals.map((v:number|null,i:number)=>v==null?null:{time:visible[i].time as UTCTimestamp,value:v}).filter(Boolean) as any);setStatus("Indicator executed")}else setStatus("Backtest completed")}catch(e:any){setResult({error:e.message})}finally{setBusy(false)}}
 const current=candles[cursor];
 return <main className="shell">
  <header className="top"><div><div className="brand">NEXTRA AI <span style={{color:"#27c99a"}}>TRADING LAB</span></div><div className="small">Forex • Replay • Live workspace • Script & Backtest</div></div><div className="row"><span className="pill">MVP BUILD 0.1</span><button onClick={()=>setMode(mode==="REPLAY"?"LIVE":"REPLAY")}>{mode} MODE ↔</button></div></header>
  <div className="grid"><section className="panel">
   <div className="toolbar"><select value={symbol} onChange={e=>setSymbol(e.target.value)}>{["EURUSD","GBPUSD","USDJPY","AUDUSD","USDCAD","USDCHF","NZDUSD","XAUUSD"].map(x=><option key={x}>{x}</option>)}</select><select value={tf} onChange={e=>setTf(e.target.value)}>{["1m","5m","15m","1h","4h","1d"].map(x=><option key={x}>{x}</option>)}</select><span className="pill">{mode==="LIVE"?"LIVE PROVIDER SLOT":"HISTORICAL REPLAY"}</span></div>
   <div className="row"><b>{symbol} · {tf}</b><span className="small">{current?new Date(current.time*1000).toLocaleString():"—"}</span></div><div id="chart" ref={host}/>
   <div className="toolbar"><button onClick={()=>{setPlaying(false);setCursor(0)}}>⏮ Reset</button><button onClick={()=>setCursor(v=>Math.max(0,v-1))}>◀ Step</button><button className="primary" onClick={()=>setPlaying(v=>!v)} disabled={!candles.length}>{playing?"Ⅱ Pause":"▶ Play"}</button><button onClick={()=>setCursor(v=>Math.min(candles.length-1,v+1))}>Step ▶</button><select value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[1,2,5,10,20].map(x=><option value={x} key={x}>{x}x</option>)}</select></div>
   <input className="range" type="range" min="0" max={Math.max(0,candles.length-1)} value={cursor} onChange={e=>{setPlaying(false);setCursor(Number(e.target.value))}}/>
   <div className="small">{status}</div>
   <div className="stats"><div className="stat"><span className="small">Open</span><b>{current?.open.toFixed(5)??"—"}</b></div><div className="stat"><span className="small">High</span><b>{current?.high.toFixed(5)??"—"}</b></div><div className="stat"><span className="small">Low</span><b>{current?.low.toFixed(5)??"—"}</b></div></div>
  </section>
  <aside className="panel"><div className="section">SCRIPT WORKSPACE</div><div className="toolbar"><button onClick={()=>setScript(starter)}>Pine example</button><button onClick={()=>setScript(native)}>Native strategy</button></div><textarea className="editor" value={script} onChange={e=>setScript(e.target.value)} spellCheck={false}/><p className="small">Pine-compatible subset + NEXTRA native DSL. Unsupported Pine statements will return an error; full Pine v5/v6 compatibility is not claimed.</p><div className="toolbar"><button className="primary" disabled={busy} onClick={()=>run("indicators")}>{busy?"Running…":"Run Indicator"}</button><button disabled={busy} onClick={()=>run("backtest")}>Backtest</button></div>
   <div className="section" style={{marginTop:18}}>BACKTEST / OUTPUT</div>{result?.error?<p style={{color:"#ff8a8a"}}>{result.error}</p>:result?.total_trades!==undefined?<><div className="stats"><div className="stat"><span className="small">Net P/L</span><b>{Number(result.net_profit).toFixed(2)}</b></div><div className="stat"><span className="small">Win rate</span><b>{Number(result.win_rate).toFixed(1)}%</b></div><div className="stat"><span className="small">Trades</span><b>{result.total_trades}</b></div><div className="stat"><span className="small">Max DD</span><b>{Number(result.max_drawdown_pct).toFixed(2)}%</b></div><div className="stat"><span className="small">Profit factor</span><b>{result.profit_factor==null?"—":Number(result.profit_factor).toFixed(2)}</b></div><div className="stat"><span className="small">Final equity</span><b>{Number(result.final_equity).toFixed(2)}</b></div></div></>:<div className="small">Jalankan indikator atau backtest untuk melihat hasil di sini.</div>}
   <div className="small" style={{marginTop:18}}>DATA SAFETY: feed yang tersedia saat ini adalah data demo sintetis, bukan harga Forex real-time. Live mode menunggu provider feed yang sah dikonfigurasi pada backend.</div>
  </aside></div>
  <footer className="small" style={{marginTop:18}}>NEXTRA AI Trading Lab is a research prototype. Backtest results exclude spread, slippage, swaps, commissions and execution constraints. Not for live order execution.</footer>
 </main>
}
