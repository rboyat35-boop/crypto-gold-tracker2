import dash
from dash import dcc, html, Input, Output
import plotly.graph_objs as go
import ccxt
import pandas as pd
import yfinance as yf
import requests

# --- TELEGRAM BOT DETAILS ---
BOT_TOKEN = "YAHAN_APNA_BOT_TOKEN_DAALEIN"
CHAT_ID = "YAHAN_APNA_CHAT_ID_DAALEIN"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print("Telegram alert failed:", e)

# Initialize App
app = dash.Dash(__name__)
exchange = ccxt.binance()

# Spam rokne ke liye set
alerted_trades = set()

app.layout = html.Div([
    html.H1("Live Market Tracker & Whale Analyzer", style={'textAlign': 'center', 'color': '#2c3e50'}),
    
    html.Div([
        html.Div([
            html.H3("Bitcoin (BTC/USDT) Analysis"),
            dcc.Graph(id='btc-order-book-imbalance'), 
            dcc.Graph(id='live-btc-volume-graph'),
            html.H4(id='btc-whale-alerts', style={'color': 'red', 'fontWeight': 'bold'})
        ], style={'width': '48%', 'display': 'inline-block', 'verticalAlign': 'top'}),

        html.Div([
            html.H3("Gold (XAU/USD) Trend"),
            dcc.Graph(id='live-gold-graph'),
        ], style={'width': '48%', 'display': 'inline-block', 'float': 'right', 'verticalAlign': 'top'})
    ]),

    dcc.Interval(id='interval-component', interval=5*1000, n_intervals=0) 
])

@app.callback(
    [Output('btc-order-book-imbalance', 'figure'),
     Output('live-btc-volume-graph', 'figure'), 
     Output('btc-whale-alerts', 'children')],
    [Input('interval-component', 'n_intervals')]
)
def update_btc(n):
    # 1. Order Book Imbalance
    order_book = exchange.fetch_order_book('BTC/USDT', limit=50)
    bids = sum([bid[1] for bid in order_book['bids']])
    asks = sum([ask[1] for ask in order_book['asks']])
    imbalance_pct = ((bids - asks) / (bids + asks)) * 100
    
    imbalance_fig = go.Figure(go.Indicator(
        mode = "gauge+number", value = imbalance_pct,
        title = {'text': "Order Book Imbalance (%)"},
        gauge = {'axis': {'range': [-100, 100]},
                 'steps': [{'range': [-100, -20], 'color': "#ff9999"},
                           {'range': [-20, 20], 'color': "#e6e6e6"},
                           {'range': [20, 100], 'color': "#99ff99"}]}
    ))

    # 2. Fetch Recent Trades
    trades = exchange.fetch_trades('BTC/USDT', limit=50)
    # Ensure hume trade ID mile spam rokne ke liye
    df = pd.DataFrame(trades, columns=['id', 'timestamp', 'side', 'price', 'amount'])
    
    buy_vol = df[df['side'] == 'buy']['amount'].sum()
    sell_vol = df[df['side'] == 'sell']['amount'].sum()

    vol_fig = go.Figure(data=[
        go.Bar(name='Buy Vol', x=['BTC'], y=[buy_vol], marker_color='green'),
        go.Bar(name='Sell Vol', x=['BTC'], y=[sell_vol], marker_color='red')
    ])

    # 3. Whale Alert System (Over 0.5 BTC)
    whale_trades = df[df['amount'] > 0.5] 
    alert_msg_ui = "Market Normal - No Big Whales Active."
    
    for index, trade in whale_trades.iterrows():
        trade_id = trade['id']
        
        # Check agar is trade ka alert pehle ja chuka hai ya nahi
        if trade_id not in alerted_trades:
            side = trade['side'].upper()
            amt = trade['amount']
            price = trade['price']
            
            # Telegram Message Format
            tg_msg = f"🚨 WHALE ALERT 🚨\nAsset: BTC/USDT\nAction: {side}\nAmount: {amt} BTC\nPrice: ${price}"
            
            # Send to Telegram
            if BOT_TOKEN != "YAHAN_APNA_BOT_TOKEN_DAALEIN":
                send_telegram_alert(tg_msg)
            
            alerted_trades.add(trade_id)
            alert_msg_ui = f"🚨 NEW WHALE {side} EXECUTED!"
            
            # Set memory manage karne ke liye purane alerts clear karna
            if len(alerted_trades) > 500:
                alerted_trades.clear()
    
    return imbalance_fig, vol_fig, alert_msg_ui

@app.callback(
    Output('live-gold-graph', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_gold(n):
    gold_data = yf.download("GC=F", period="1d", interval="1m").tail(20)
    fig = go.Figure(data=[go.Scatter(x=gold_data.index, y=gold_data['Close'], mode='lines+markers')])
    fig.update_layout(title="Gold Futures Live Chart", plot_bgcolor='black', paper_bgcolor='black', font=dict(color='white'))
    return fig

if __name__ == '__main__':
    app.run_server(debug=True)