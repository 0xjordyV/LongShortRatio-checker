import asyncio
import sys
from typing import Dict, Optional, List
import ccxt.async_support as ccxt
import pandas as pd
import numpy as np


# Configuración
SYMBOLS_MAP = {
    'BTC': 'BTC/USDT',
    'ETH': 'ETH/USDT',
    'SOL': 'SOL/USDT',
    'HYPE': 'HYPE/USDT'
}

TIMEFRAME = '1h'  # Timeframe para indicadores
CANDLES_LIMIT = 250  # Suficiente para calcular EMA200


async def get_lsr_data() -> Dict[str, float]:
    """
    Obtiene datos LSR del scraper de Coinglass
    Importa y ejecuta el scraper directamente
    """
    try:
        # Importar el módulo del scraper
        sys.path.insert(0, '.')
        import coinglass_quick_scrape as scraper
        
        print("📡 Obteniendo datos de Coinglass...", end=' ', flush=True)
        
        # Ejecutar el scraper y capturar resultados
        results = []
        
        async with scraper.async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            
            page = await context.new_page()
            page.set_default_timeout(scraper.DEFAULT_TIMEOUT)
            
            await page.goto(scraper.URL, wait_until='networkidle', timeout=60000)
            await asyncio.sleep(2)
            
            for idx, symbol in enumerate(scraper.SYMBOLS):
                is_first = (idx == 0)
                result = await scraper.scrape_for_symbol(page, symbol, is_first)
                if result:
                    results.append(result)
                await asyncio.sleep(1)
            
            await browser.close()
        
        print("✅")
        
        # Convertir a diccionario {symbol: lsr}
        lsr_data = {r['symbol']: r['lsr'] for r in results}
        return lsr_data
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return {}


def calculate_rsi(prices: pd.Series, period: int = 14) -> float:
    """Calcula RSI usando cambios de precio"""
    deltas = prices.diff()
    gain = (deltas.where(deltas > 0, 0)).rolling(window=period).mean()
    loss = (-deltas.where(deltas < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    return round(rsi.iloc[-1], 1)


def calculate_ema(prices: pd.Series, period: int) -> float:
    """Calcula EMA (Exponential Moving Average)"""
    ema = prices.ewm(span=period, adjust=False).mean()
    return round(ema.iloc[-1], 2)


async def get_indicators(symbol: str, exchange: ccxt.Exchange) -> Optional[Dict]:
    """
    Obtiene RSI y EMAs para un símbolo específico
    """
    try:
        pair = SYMBOLS_MAP.get(symbol)
        if not pair:
            return None
        
        # Obtener velas OHLCV
        ohlcv = await exchange.fetch_ohlcv(pair, TIMEFRAME, limit=CANDLES_LIMIT)
        
        if not ohlcv or len(ohlcv) < 200:
            return None
        
        # Convertir a DataFrame
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        closes = df['close']
        
        # Calcular indicadores
        current_price = float(closes.iloc[-1])
        rsi = calculate_rsi(closes)
        ema50 = calculate_ema(closes, 50)
        ema100 = calculate_ema(closes, 100);
        ema200 = calculate_ema(closes, 200)
        
        return {
            'price': current_price,
            'rsi': rsi,
            'ema50': ema50,
            'ema100': ema100,
            'ema200': ema200
        }
        
    except Exception as e:
        print(f"⚠️  Error obteniendo indicadores de {symbol}: {e}")
        return None


def analyze_symbol(symbol: str, lsr: float, indicators: Dict) -> str:
    """
    Analiza un símbolo y genera interpretación textual
    Combina LSR, RSI y EMAs para dar señales
    """
    price = indicators['price']
    rsi = indicators['rsi']
    ema50 = indicators['ema50']
    ema100 = indicators['ema100']
    ema200 = indicators['ema200']
    
    # Condiciones
    lsr_bullish = lsr < 0.9  # Mayoría short → posible rebote
    lsr_bearish = lsr > 1.1  # Mayoría long → riesgo bajista
    rsi_oversold = rsi < 35
    rsi_overbought = rsi > 65
    above_ema200 = price > ema200
    below_ema200 = price < ema200
    
    # Señales combinadas
    signals = []
    
    # Análisis LSR
    if lsr_bearish:
        signals.append("⚠️ Mayoría long (riesgo bajista)")
    elif lsr_bullish:
        signals.append("✅ Mayoría short (rebote posible)")
    else:
        signals.append("➖ LSR neutro")
    
    # Análisis RSI
    if rsi_oversold:
        signals.append("RSI sobreventa (rebote esperado)")
    elif rsi_overbought:
        signals.append("RSI sobrecompra (corrección posible)")
    
    # Análisis de tendencia con EMAs
    if below_ema200:
        signals.append("Precio < EMA200 (tendencia bajista)")
    elif above_ema200:
        signals.append("Precio > EMA200 (tendencia alcista)")
    
    # Confluencias importantes
    conclusion = ""
    
    if lsr_bullish and rsi_oversold:
        conclusion = "🟢 SEÑAL ALCISTA FUERTE: Shorts dominan + RSI bajo → Rebote probable"
    elif lsr_bearish and rsi_overbought:
        conclusion = "🔴 SEÑAL BAJISTA FUERTE: Longs dominan + RSI alto → Corrección probable"
    elif lsr_bullish and above_ema200:
        conclusion = "🟢 Rebote posible en tendencia alcista"
    elif lsr_bearish and below_ema200:
        conclusion = "🔴 Riesgo alto en tendencia bajista"
    elif rsi_oversold and above_ema200:
        conclusion = "🟡 Sobreventa en tendencia alcista → Oportunidad de compra"
    elif rsi_overbought and below_ema200:
        conclusion = "🟡 Sobrecompra en tendencia bajista → Oportunidad de venta"
    else:
        conclusion = "⚪ Neutro, sin confluencia fuerte"
    
    return conclusion


def format_number(num: float) -> str:
    """Formatea números con separadores de miles"""
    if num >= 1000:
        return f"{num:,.0f}"
    elif num >= 100:
        return f"{num:.1f}"
    else:
        return f"{num:.2f}"


async def main():
    """Función principal del analizador"""
    print(f"\n{'='*70}")
    print("  📈 MARKET ANALYZER")
    print(f"{'='*70}\n")
    
    # Obtener datos LSR de Coinglass
    lsr_data = await get_lsr_data()
    
    if not lsr_data:
        print("❌ No se pudieron obtener datos de Coinglass")
        return
    
    # Inicializar exchange (Binance)
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'options': {'defaultType': 'future'}  # Usar futuros para más liquidez
    })
    
    print("\n📊 Obteniendo indicadores técnicos...")
    
    results = []
    
    # Procesar cada símbolo
    for symbol in lsr_data.keys():
        print(f"   → {symbol}...", end=' ', flush=True)
        
        lsr = lsr_data[symbol]
        indicators = await get_indicators(symbol, exchange)
        
        if indicators:
            analysis = analyze_symbol(symbol, lsr, indicators)
            results.append({
                'symbol': symbol,
                'lsr': lsr,
                'indicators': indicators,
                'analysis': analysis
            })
            print("✅")
        else:
            print("❌")
    
    await exchange.close()
    
    # Mostrar resultados
    if results:
        print(f"\n{'='*70}")
        print("  🎯 ANÁLISIS DE MERCADO")
        print(f"{'='*70}\n")
        
        for r in results:
            symbol = r['symbol']
            lsr = r['lsr']
            ind = r['indicators']
            analysis = r['analysis']
            
            price = format_number(ind['price'])
            ema50 = format_number(ind['ema50'])
            ema100 = format_number(ind['ema100'])
            ema200 = format_number(ind['ema200'])
            
            print(f"{symbol:6} → LSR={lsr:.3f} | RSI={ind['rsi']:.1f} | "
                  f"Precio=${price} | EMA50=${ema50}")
            print(f"         EMA100=${ema100} | EMA200=${ema200}")
            print(f"  ▸ {analysis}")
            print()
        
        print(f"{'='*70}\n")
    else:
        print("\n⚠️  No se pudieron obtener resultados\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Análisis detenido correctamente")
        sys.exit(0)