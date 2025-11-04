import asyncio
import sys
from datetime import datetime

ENABLE_COINGLASS = False      # Sentimiento LSR
ENABLE_INDICATORS = False     # RSI + EMAs  
ENABLE_LIQUIDATIONS = True    # Liquidaciones de Telegram
COINGLASS_FAST_MODE = False   # Reduce esperas entre símbolos

async def run_complete_analysis():
    """
    Ejecuta el análisis completo: Coinglass + Indicadores + Liquidaciones
    """
    print(f"\n{'='*70}")
    print("  🚀 CRYPTO MARKET ANALYZER")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"{'='*70}")
    
    # FASE 1: Obtener datos de Coinglass
    print(f"\n{'─'*70}")
    print("  📊 FASE 1: Sentimiento del Mercado (Coinglass LSR)")
    print(f"{'─'*70}\n")
    
    lsr_data = {}
    
    try:
        import coinglass_quick_scrape as scraper
        
        print("📡 Cargando página de Coinglass...")
        
        async with scraper.async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            
            page = await context.new_page()
            page.set_default_timeout(scraper.DEFAULT_TIMEOUT)
            
            # Cargar página con indicador
            print("[          ] 0%", end='', flush=True)
            await page.goto(scraper.URL, wait_until='networkidle', timeout=60000)
            print("\r[██████████] 100% ✅")
            
            await asyncio.sleep(2)
            
            # Extraer datos de cada símbolo
            results = []
            total_symbols = len(scraper.SYMBOLS)
            
            print(f"\n📊 Extrayendo LSR de {total_symbols} símbolos:")
            
            for idx, symbol in enumerate(scraper.SYMBOLS):
                # Barra de progreso
                progress = int((idx / total_symbols) * 10)
                bar = "█" * progress + " " * (10 - progress)
                pct = int((idx / total_symbols) * 100)
                
                print(f"\r[{bar}] {pct}% - Procesando {symbol}...", end='', flush=True)
                
                is_first = (idx == 0)
                result = await scraper.scrape_for_symbol(page, symbol, is_first, silent=True)
                if result:
                    results.append(result)
                await asyncio.sleep(1)
            
            # Completado
            print(f"\r[██████████] 100% ✅ {total_symbols} símbolos procesados")
            
            await browser.close()
        
        lsr_data = {r['symbol']: r for r in results}
        
        if lsr_data:
            print(f"\n📈 Resultados LSR:\n")
            for symbol, data in lsr_data.items():
                print(f"   {symbol:6} → LSR: {data['lsr']:.3f} (Long: {data['long']:.2f}% | Short: {data['short']:.2f}%)")
        
    except Exception as e:
        print(f"\n❌ Error obteniendo datos de Coinglass: {e}")
        print("⚠️  Continuando sin datos de LSR...")
    
    # FASE 2: Obtener indicadores técnicos
    print(f"\n{'─'*70}")
    print("  📉 FASE 2: Análisis Técnico (RSI + EMAs)")
    print(f"{'─'*70}\n")
    
    import ccxt.async_support as ccxt
    import pandas as pd
    
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'options': {'defaultType': 'future'}
    })
    
    indicators_data = {}
    
    symbols_map = {
        'BTC': 'BTC/USDT',
        'ETH': 'ETH/USDT',
        'SOL': 'SOL/USDT',
        'HYPE': 'HYPE/USDT'
    }
    
    total_symbols = len(symbols_map)
    
    print(f"📈 Obteniendo indicadores de {total_symbols} símbolos:")
    
    for idx, (symbol, pair) in enumerate(symbols_map.items()):
        try:
            # Barra de progreso
            progress = int((idx / total_symbols) * 10)
            bar = "█" * progress + " " * (10 - progress)
            pct = int((idx / total_symbols) * 100)
            
            print(f"\r[{bar}] {pct}% - {symbol}...", end='', flush=True)
            
            ohlcv = await exchange.fetch_ohlcv(pair, '1h', limit=250)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            closes = df['close']
            
            # RSI
            deltas = closes.diff()
            gain = (deltas.where(deltas > 0, 0)).rolling(window=14).mean()
            loss = (-deltas.where(deltas < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            # EMAs
            price = float(closes.iloc[-1])
            ema50 = round(closes.ewm(span=50, adjust=False).mean().iloc[-1], 2)
            ema100 = round(closes.ewm(span=100, adjust=False).mean().iloc[-1], 2)
            ema200 = round(closes.ewm(span=200, adjust=False).mean().iloc[-1], 2)
            
            indicators_data[symbol] = {
                'price': price,
                'rsi': round(rsi.iloc[-1], 1),
                'ema50': ema50,
                'ema100': ema100,
                'ema200': ema200
            }
            
        except Exception as e:
            print(f"\r❌ Error con {symbol}: {e}" + " " * 30)
    
    print(f"\r[██████████] 100% ✅ {len(indicators_data)} símbolos procesados")
    
    await exchange.close()
    
    # FASE 3: Obtener liquidaciones de Telegram
    print(f"\n{'─'*70}")
    print("  💥 FASE 3: Liquidaciones Recientes (Telegram)")
    print(f"{'─'*70}\n")
    
    liq_data = None
    
    try:
        import liquidations_collector as liq_collector
        
        # Verificar que API_ID y API_HASH estén configurados
        if liq_collector.API_ID == 'YOUR_API_ID' or liq_collector.API_HASH == 'YOUR_API_HASH':
            print("⚠️  Telegram API no configurado.")
            print("   Edita liquidations_collector.py con tus credenciales de https://my.telegram.org")
            print("   Continuando sin datos de liquidaciones...\n")
        else:
            liq_data = await liq_collector.collect_all_liquidations()
            
            # Mostrar resumen breve
            if liq_data.get_summary():
                print("\n📊 Resumen de liquidaciones:")
                for symbol in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'HYPEUSDT']:
                    summary = liq_data.get_symbol_summary(symbol)
                    if summary and (summary['long_count'] > 0 or summary['short_count'] > 0):
                        print(f"   {symbol:10} → L:{summary['long_count']}/{liq_collector.format_amount(summary['long_amount'])} "
                              f"S:{summary['short_count']}/{liq_collector.format_amount(summary['short_amount'])}")
            else:
                print("\n⚠️  No se encontraron liquidaciones en el período")
        
    except Exception as e:
        print(f"⚠️  Error obteniendo liquidaciones: {e}")
        print("   Continuando sin datos de liquidaciones...\n")
    
    # ANÁLISIS FINAL INTEGRADO
    if not lsr_data and not indicators_data:
        print("\n❌ No se pudieron obtener datos suficientes para el análisis\n")
        return
    
    print(f"\n{'='*70}")
    print("  🎯 ANÁLISIS INTEGRADO")
    print(f"{'='*70}\n")
    
    # Si no hay LSR, usar solo indicadores
    symbols_to_analyze = list(lsr_data.keys()) if lsr_data else list(indicators_data.keys())
    
    for symbol in symbols_to_analyze:
        symbol_usdt = f"{symbol}USDT"
        
        print(f"{'─'*70}")
        print(f"  {symbol}")
        print(f"{'─'*70}")
        
        # Datos LSR (si existen)
        if symbol in lsr_data:
            lsr = lsr_data[symbol]['lsr']
            long_pct = lsr_data[symbol]['long']
            short_pct = lsr_data[symbol]['short']
            
            print(f"\n📊 Sentimiento (LSR):")
            print(f"   LSR: {lsr:.3f} | Long: {long_pct:.2f}% | Short: {short_pct:.2f}%")
            
            if lsr > 1.1:
                print(f"   ⚠️  Mayoría está Long → Riesgo de corrección bajista")
            elif lsr < 0.9:
                print(f"   ✅ Mayoría está Short → Posible rebote alcista")
            else:
                print(f"   ➖ Neutral")
        else:
            lsr = None
        
        # Indicadores técnicos
        if symbol in indicators_data:
            ind = indicators_data[symbol]
            print(f"\n📈 Indicadores Técnicos:")
            print(f"   Precio: ${ind['price']:,.2f} | RSI: {ind['rsi']}")
            print(f"   EMA50: ${ind['ema50']:,.2f} | EMA100: ${ind['ema100']:,.2f} | EMA200: ${ind['ema200']:,.2f}")
            
            # Análisis RSI
            if ind['rsi'] < 35:
                print(f"   🟢 RSI en sobreventa → Rebote probable")
            elif ind['rsi'] > 65:
                print(f"   🔴 RSI en sobrecompra → Corrección probable")
            
            # Análisis EMAs
            if ind['price'] > ind['ema200']:
                print(f"   📈 Precio sobre EMA200 → Tendencia alcista")
            else:
                print(f"   📉 Precio bajo EMA200 → Tendencia bajista")
        
        # Liquidaciones
        if liq_data:
            signal = liq_collector.analyze_liquidations_signal(symbol_usdt, liq_data)
            print(f"\n💥 Liquidaciones:")
            print(f"   {signal}")
        
        # CONCLUSIÓN INTEGRADA
        print(f"\n🎯 Conclusión:")
        
        signals = []
        
        # Confluencia LSR + RSI (solo si tenemos LSR)
        if lsr and symbol in indicators_data:
            if lsr < 0.9 and indicators_data[symbol]['rsi'] < 35:
                signals.append("🟢🟢 SEÑAL ALCISTA FUERTE: Shorts dominan + RSI bajo")
            elif lsr > 1.1 and indicators_data[symbol]['rsi'] > 65:
                signals.append("🔴🔴 SEÑAL BAJISTA FUERTE: Longs dominan + RSI alto")
        
        # Confluencia con liquidaciones
        if liq_data and lsr:
            summary = liq_data.get_symbol_summary(symbol_usdt)
            if summary:
                if summary['short_count'] > summary['long_count'] * 2 and lsr < 1.0:
                    signals.append("🟢 Shorts siendo liquidados + LSR bajo → Momentum alcista")
                elif summary['long_count'] > summary['short_count'] * 2 and lsr > 1.0:
                    signals.append("🔴 Longs siendo liquidados + LSR alto → Momentum bajista")
        
        if signals:
            for sig in signals:
                print(f"   {sig}")
        else:
            print(f"   ⚪ Sin señales fuertes de confluencia")
        
        print()
    
    print(f"{'='*70}\n")
    """
    Ejecuta el análisis completo: Coinglass + Indicadores + Liquidaciones
    """
    print(f"\n{'='*70}")
    print("  🚀 CRYPTO MARKET ANALYZER")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"{'='*70}")
    
    # FASE 1: Obtener datos de Coinglass
    print(f"\n{'─'*70}")
    print("  📊 FASE 1: Sentimiento del Mercado (Coinglass LSR)")
    print(f"{'─'*70}\n")
    
    lsr_data = {}
    
    try:
        import coinglass_quick_scrape as scraper
        
        print("📡 Obteniendo datos de Coinglass...")
        
        # Mostrar barra de progreso simulada mientras carga
        async def show_progress():
            for i in range(11):
                filled = i
                empty = 10 - i
                bar = "🟩" * filled + "🟨" * min(1, empty) + "⬜" * max(0, empty - 1)
                percentage = int((i / 10) * 100)
                print(f"\r[{bar}] {percentage}%...", end='', flush=True)
                await asyncio.sleep(2)
        
        # Obtener datos de Coinglass
        async def get_data():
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
                
                results = []
                for idx, symbol in enumerate(scraper.SYMBOLS):
                    is_first = (idx == 0)
                    result = await scraper.scrape_for_symbol(page, symbol, is_first, silent=True)
                    if result:
                        results.append(result)
                    await asyncio.sleep(1)
                
                await browser.close()
                return results
        
        # Ejecutar ambas tareas en paralelo
        progress_task = asyncio.create_task(show_progress())
        data_task = asyncio.create_task(get_data())
        
        results = await data_task
        progress_task.cancel()
        
        print(f"\r✅ Datos obtenidos" + " " * 30)
        
        lsr_data = {r['symbol']: r for r in results}
        
        if lsr_data:
            print(f"\n📈 Datos LSR obtenidos para {len(lsr_data)} símbolos\n")
            for symbol, data in lsr_data.items():
                print(f"   {symbol:6} → LSR: {data['lsr']:.3f} (Long: {data['long']:.2f}% | Short: {data['short']:.2f}%)")
        
    except Exception as e:
        print(f"\n❌ Error obteniendo datos de Coinglass: {e}")
        print("⚠️  Continuando sin datos de LSR...")
    
    # FASE 2: Obtener indicadores técnicos
    print(f"\n{'─'*70}")
    print("  📉 FASE 2: Análisis Técnico (RSI + EMAs)")
    print(f"{'─'*70}\n")
    
    import ccxt.async_support as ccxt
    import pandas as pd
    
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'options': {'defaultType': 'future'}
    })
    
    indicators_data = {}
    
    symbols_map = {
        'BTC': 'BTC/USDT',
        'ETH': 'ETH/USDT',
        'SOL': 'SOL/USDT',
        'HYPE': 'HYPE/USDT'
    }
    
    print("Obteniendo indicadores técnicos...")
    
    for symbol, pair in symbols_map.items():
        try:
            print(f"   → {symbol}...", end=' ', flush=True)
            
            ohlcv = await exchange.fetch_ohlcv(pair, '1h', limit=250)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            closes = df['close']
            
            # RSI
            deltas = closes.diff()
            gain = (deltas.where(deltas > 0, 0)).rolling(window=14).mean()
            loss = (-deltas.where(deltas < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            # EMAs
            price = float(closes.iloc[-1])
            ema50 = round(closes.ewm(span=50, adjust=False).mean().iloc[-1], 2)
            ema100 = round(closes.ewm(span=100, adjust=False).mean().iloc[-1], 2)
            ema200 = round(closes.ewm(span=200, adjust=False).mean().iloc[-1], 2)
            
            indicators_data[symbol] = {
                'price': price,
                'rsi': round(rsi.iloc[-1], 1),
                'ema50': ema50,
                'ema100': ema100,
                'ema200': ema200
            }
            
            print("✅")
            
        except Exception as e:
            print(f"❌ ({e})")
    
    await exchange.close()
    
    # FASE 3: Obtener liquidaciones de Telegram
    print(f"\n{'─'*70}")
    print("  💥 FASE 3: Liquidaciones Recientes (Telegram)")
    print(f"{'─'*70}\n")
    
    liq_data = None
    
    try:
        import liquidations_collector as liq_collector
        
        # Verificar que API_ID y API_HASH estén configurados
        if liq_collector.API_ID == 'YOUR_API_ID' or liq_collector.API_HASH == 'YOUR_API_HASH':
            print("⚠️  Telegram API no configurado.")
            print("   Edita liquidations_collector.py con tus credenciales de https://my.telegram.org")
            print("   Continuando sin datos de liquidaciones...\n")
        else:
            liq_data = await liq_collector.collect_all_liquidations()
            
            # Mostrar resumen breve
            print("\n📊 Resumen de liquidaciones:")
            for symbol in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'HYPEUSDT']:
                summary = liq_data.get_symbol_summary(symbol)
                if summary and (summary['long_count'] > 0 or summary['short_count'] > 0):
                    print(f"   {symbol:10} → L:{summary['long_count']}/{liq_collector.format_amount(summary['long_amount'])} "
                          f"S:{summary['short_count']}/{liq_collector.format_amount(summary['short_amount'])}")
        
    except Exception as e:
        print(f"⚠️  Error obteniendo liquidaciones: {e}")
        print("   Continuando sin datos de liquidaciones...\n")
    
    # ANÁLISIS FINAL INTEGRADO  
    if not lsr_data and not indicators_data:
        print("\n❌ No se pudieron obtener datos suficientes para el análisis\n")
        return
    
    print(f"\n{'='*70}")
    print("  🎯 ANÁLISIS INTEGRADO")
    print(f"{'='*70}\n")
    
    # Si no hay LSR, usar solo indicadores
    symbols_to_analyze = list(lsr_data.keys()) if lsr_data else list(indicators_data.keys())
    
    for symbol in symbols_to_analyze:
        symbol_usdt = f"{symbol}USDT"
        
        print(f"{'─'*70}")
        print(f"  {symbol}")
        print(f"{'─'*70}")
        
        # Datos LSR (si existen)
        if symbol in lsr_data:
            lsr = lsr_data[symbol]['lsr']
            long_pct = lsr_data[symbol]['long']
            short_pct = lsr_data[symbol]['short']
            
            print(f"\n📊 Sentimiento (LSR):")
            print(f"   LSR: {lsr:.3f} | Long: {long_pct:.2f}% | Short: {short_pct:.2f}%")
            
            if lsr > 1.1:
                print(f"   ⚠️  Mayoría está Long → Riesgo de corrección bajista")
            elif lsr < 0.9:
                print(f"   ✅ Mayoría está Short → Posible rebote alcista")
            else:
                print(f"   ➖ Neutral")
        else:
            lsr = None
        
        # Indicadores técnicos
        if symbol in indicators_data:
            ind = indicators_data[symbol]
            print(f"\n📈 Indicadores Técnicos:")
            print(f"   Precio: ${ind['price']:,.2f} | RSI: {ind['rsi']}")
            print(f"   EMA50: ${ind['ema50']:,.2f} | EMA100: ${ind['ema100']:,.2f} | EMA200: ${ind['ema200']:,.2f}")
            
            # Análisis RSI
            if ind['rsi'] < 35:
                print(f"   🟢 RSI en sobreventa → Rebote probable")
            elif ind['rsi'] > 65:
                print(f"   🔴 RSI en sobrecompra → Corrección probable")
            
            # Análisis EMAs
            if ind['price'] > ind['ema200']:
                print(f"   📈 Precio sobre EMA200 → Tendencia alcista")
            else:
                print(f"   📉 Precio bajo EMA200 → Tendencia bajista")
        
        # Liquidaciones
        if liq_data:
            signal = liq_collector.analyze_liquidations_signal(symbol_usdt, liq_data)
            print(f"\n💥 Liquidaciones:")
            print(f"   {signal}")
        
        # CONCLUSIÓN INTEGRADA
        print(f"\n🎯 Conclusión:")
        
        signals = []
        
        # Confluencia LSR + RSI (solo si tenemos LSR)
        if lsr and symbol in indicators_data:
            if lsr < 0.9 and indicators_data[symbol]['rsi'] < 35:
                signals.append("🟢🟢 SEÑAL ALCISTA FUERTE: Shorts dominan + RSI bajo")
            elif lsr > 1.1 and indicators_data[symbol]['rsi'] > 65:
                signals.append("🔴🔴 SEÑAL BAJISTA FUERTE: Longs dominan + RSI alto")
        
        # Confluencia con liquidaciones
        if liq_data and lsr:
            summary = liq_data.get_symbol_summary(symbol_usdt)
            if summary:
                if summary['short_count'] > summary['long_count'] * 2 and lsr < 1.0:
                    signals.append("🟢 Shorts siendo liquidados + LSR bajo → Momentum alcista")
                elif summary['long_count'] > summary['short_count'] * 2 and lsr > 1.0:
                    signals.append("🔴 Longs siendo liquidados + LSR alto → Momentum bajista")
        
        if signals:
            for sig in signals:
                print(f"   {sig}")
        else:
            print(f"   ⚪ Sin señales fuertes de confluencia")
        
        print()
    
    print(f"{'='*70}\n")
    """
    Ejecuta el análisis completo: Coinglass + Indicadores + Liquidaciones
    """
    print(f"\n{'='*70}")
    print("  🚀 CRYPTO MARKET ANALYZER")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"{'='*70}")
    
    # FASE 1: Obtener datos de Coinglass con barra de progreso
    print(f"\n{'─'*70}")
    print("  📊 FASE 1: Sentimiento del Mercado (Coinglass LSR)")
    print(f"{'─'*70}")
    
    # Simular barra de progreso mientras se carga Coinglass
    import threading
    
    lsr_data = {}
    error_occurred = False
    
    def load_coinglass():
        nonlocal lsr_data, error_occurred
        try:
            import coinglass_quick_scrape as scraper
            
            async def get_data():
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
                    
                    results = []
                    for idx, symbol in enumerate(scraper.SYMBOLS):
                        is_first = (idx == 0)
                        result = await scraper.scrape_for_symbol(page, symbol, is_first, silent=True)
                        if result:
                            results.append(result)
                        await asyncio.sleep(1)
                    
                    await browser.close()
                    return results
            
            results = asyncio.run(get_data())
            lsr_data = {r['symbol']: r for r in results}
            
        except Exception as e:
            error_occurred = True
            print(f"\n❌ Error obteniendo datos de Coinglass: {e}")
    
    # Ejecutar en thread separado mientras se muestra progreso
    thread = threading.Thread(target=load_coinglass)
    thread.start()
    
    print_progress_bar(20, "Obteniendo datos de Coinglass")
    
    thread.join()
    
    if error_occurred or not lsr_data:
        print("\n⚠️  No se pudieron obtener datos de Coinglass. Continuando sin LSR...")
    else:
        print(f"\n📈 Datos LSR obtenidos para {len(lsr_data)} símbolos\n")
        for symbol, data in lsr_data.items():
            print(f"   {symbol:6} → LSR: {data['lsr']:.3f} (Long: {data['long']:.2f}% | Short: {data['short']:.2f}%)")
    
    # FASE 2: Obtener indicadores técnicos
    print(f"\n{'─'*70}")
    print("  📉 FASE 2: Análisis Técnico (RSI + EMAs)")
    print(f"{'─'*70}\n")
    
    import ccxt.async_support as ccxt
    import pandas as pd
    
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'options': {'defaultType': 'future'}
    })
    
    indicators_data = {}
    
    symbols_map = {
        'BTC': 'BTC/USDT',
        'ETH': 'ETH/USDT',
        'SOL': 'SOL/USDT',
        'HYPE': 'HYPE/USDT'
    }
    
    print("Obteniendo indicadores técnicos...")
    
    for symbol, pair in symbols_map.items():
        try:
            print(f"   → {symbol}...", end=' ', flush=True)
            
            ohlcv = await exchange.fetch_ohlcv(pair, '1h', limit=250)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            closes = df['close']
            
            # RSI
            deltas = closes.diff()
            gain = (deltas.where(deltas > 0, 0)).rolling(window=14).mean()
            loss = (-deltas.where(deltas < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            # EMAs
            price = float(closes.iloc[-1])
            ema50 = round(closes.ewm(span=50, adjust=False).mean().iloc[-1], 2)
            ema100 = round(closes.ewm(span=100, adjust=False).mean().iloc[-1], 2)
            ema200 = round(closes.ewm(span=200, adjust=False).mean().iloc[-1], 2)
            
            indicators_data[symbol] = {
                'price': price,
                'rsi': round(rsi.iloc[-1], 1),
                'ema50': ema50,
                'ema100': ema100,
                'ema200': ema200
            }
            
            print("✅")
            
        except Exception as e:
            print(f"❌ ({e})")
    
    await exchange.close()
    
    # FASE 3: Obtener liquidaciones de Telegram
    print(f"\n{'─'*70}")
    print("  💥 FASE 3: Liquidaciones Recientes (Telegram)")
    print(f"{'─'*70}\n")
    
    try:
        import liquidations_collector as liq_collector
        
        liq_data = await liq_collector.collect_all_liquidations()
        
        # Mostrar resumen breve
        print("\n📊 Resumen de liquidaciones:")
        for symbol in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'HYPEUSDT']:
            summary = liq_data.get_symbol_summary(symbol)
            if summary and (summary['long_count'] > 0 or summary['short_count'] > 0):
                print(f"   {symbol:10} → L:{summary['long_count']}/{liq_collector.format_amount(summary['long_amount'])} "
                      f"S:{summary['short_count']}/{liq_collector.format_amount(summary['short_amount'])}")
        
    except Exception as e:
        print(f"⚠️  Error obteniendo liquidaciones: {e}")
        print("   Continuando sin datos de liquidaciones...")
        liq_data = None
    
    # ANÁLISIS FINAL INTEGRADO
    print(f"\n{'='*70}")
    print("  🎯 ANÁLISIS INTEGRADO")
    print(f"{'='*70}\n")
    
    for symbol in lsr_data.keys():
        symbol_usdt = f"{symbol}USDT"
        
        print(f"{'─'*70}")
        print(f"  {symbol}")
        print(f"{'─'*70}")
        
        # Datos LSR
        lsr = lsr_data[symbol]['lsr']
        long_pct = lsr_data[symbol]['long']
        short_pct = lsr_data[symbol]['short']
        
        print(f"\n📊 Sentimiento (LSR):")
        print(f"   LSR: {lsr:.3f} | Long: {long_pct:.2f}% | Short: {short_pct:.2f}%")
        
        if lsr > 1.1:
            print(f"   ⚠️  Mayoría está Long → Riesgo de corrección bajista")
        elif lsr < 0.9:
            print(f"   ✅ Mayoría está Short → Posible rebote alcista")
        else:
            print(f"   ➖ Neutral")
        
        # Indicadores técnicos
        if symbol in indicators_data:
            ind = indicators_data[symbol]
            print(f"\n📈 Indicadores Técnicos:")
            print(f"   Precio: ${ind['price']:,.2f} | RSI: {ind['rsi']}")
            print(f"   EMA50: ${ind['ema50']:,.2f} | EMA100: ${ind['ema100']:,.2f} | EMA200: ${ind['ema200']:,.2f}")
            
            # Análisis RSI
            if ind['rsi'] < 35:
                print(f"   🟢 RSI en sobreventa → Rebote probable")
            elif ind['rsi'] > 65:
                print(f"   🔴 RSI en sobrecompra → Corrección probable")
            
            # Análisis EMAs
            if ind['price'] > ind['ema200']:
                print(f"   📈 Precio sobre EMA200 → Tendencia alcista")
            else:
                print(f"   📉 Precio bajo EMA200 → Tendencia bajista")
        
        # Liquidaciones
        if liq_data:
            signal = liq_collector.analyze_liquidations_signal(symbol_usdt, liq_data)
            print(f"\n💥 Liquidaciones:")
            print(f"   {signal}")
        
        # CONCLUSIÓN INTEGRADA
        print(f"\n🎯 Conclusión:")
        
        signals = []
        
        # Confluencia LSR + RSI
        if lsr < 0.9 and symbol in indicators_data and indicators_data[symbol]['rsi'] < 35:
            signals.append("🟢🟢 SEÑAL ALCISTA FUERTE: Shorts dominan + RSI bajo")
        elif lsr > 1.1 and symbol in indicators_data and indicators_data[symbol]['rsi'] > 65:
            signals.append("🔴🔴 SEÑAL BAJISTA FUERTE: Longs dominan + RSI alto")
        
        # Confluencia con liquidaciones
        if liq_data:
            summary = liq_data.get_symbol_summary(symbol_usdt)
            if summary:
                if summary['short_count'] > summary['long_count'] * 2 and lsr < 1.0:
                    signals.append("🟢 Shorts siendo liquidados + LSR bajo → Momentum alcista")
                elif summary['long_count'] > summary['short_count'] * 2 and lsr > 1.0:
                    signals.append("🔴 Longs siendo liquidados + LSR alto → Momentum bajista")
        
        if signals:
            for sig in signals:
                print(f"   {sig}")
        else:
            print(f"   ⚪ Sin señales fuertes de confluencia")
        
        print()
    
    print(f"{'='*70}\n")


if __name__ == "__main__":
    try:
        asyncio.run(run_complete_analysis())
    except KeyboardInterrupt:
        print("\n\n✅ Análisis detenido correctamente\n")
        sys.exit(0)