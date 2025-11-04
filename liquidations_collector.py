import asyncio
import re
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from collections import defaultdict
from telethon import TelegramClient
from telethon.tl.types import Message

# Intentar importar configuración desde config.py
try:
    from config import TELEGRAM_API_ID, TELEGRAM_API_HASH
    API_ID = TELEGRAM_API_ID
    API_HASH = TELEGRAM_API_HASH
except ImportError:
    API_ID = 'GENERIC_API_ID'
    API_HASH = 'GENERIC_API_HASH'

SESSION_NAME = 'liquidations_session'

# Canales a monitorear
CHANNELS = [
    'WhaleBotRektd',
    'binance_liquidations01'
]

# Ventana de tiempo
HOURS_BACK = 6

# Símbolos de interés
SYMBOLS_OF_INTEREST = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'HYPEUSDT']


class LiquidationData:
    """Almacena datos agregados de liquidaciones"""
    
    def __init__(self):
        # Estructura: {symbol: {exchange: {'long': {'count': N, 'amount': X}, 'short': {...}}}}
        self.data = defaultdict(lambda: defaultdict(lambda: {
            'long': {'count': 0, 'amount': 0.0},
            'short': {'count': 0, 'amount': 0.0}
        }))
    
    def add_liquidation(self, symbol: str, side: str, exchange: str, amount: float):
        """Agrega una liquidación a los datos agregados"""
        side_lower = side.lower()
        self.data[symbol][exchange][side_lower]['count'] += 1
        self.data[symbol][exchange][side_lower]['amount'] += amount
    
    def get_summary(self) -> Dict:
        """Retorna resumen completo de liquidaciones"""
        return dict(self.data)
    
    def get_symbol_summary(self, symbol: str) -> Dict:
        """Retorna resumen de un símbolo específico"""
        if symbol not in self.data:
            return {}
        
        total_longs = 0.0
        total_shorts = 0.0
        long_count = 0
        short_count = 0
        
        for exchange_data in self.data[symbol].values():
            long_count += exchange_data['long']['count']
            short_count += exchange_data['short']['count']
            total_longs += exchange_data['long']['amount']
            total_shorts += exchange_data['short']['amount']
        
        return {
            'long_count': long_count,
            'short_count': short_count,
            'long_amount': total_longs,
            'short_amount': total_shorts,
            'ratio': total_shorts / total_longs if total_longs > 0 else 0
        }


def parse_amount(amount_str: str, unit: Optional[str]) -> float:
    """Convierte string de monto con K/M a float"""
    try:
        amount = float(amount_str.replace(',', ''))
        
        if unit:
            if unit.upper() == 'K':
                amount *= 1_000
            elif unit.upper() == 'M':
                amount *= 1_000_000
        
        return amount
    except:
        return 0.0


def extract_liquidation_info(text: str) -> Optional[Dict]:
    """
    Extrae información de liquidación de un mensaje
    Soporta múltiples formatos de canales
    """
    # Formato WhaleBotRektd: "Binance Liquidated Long on ETHUSDT @ $3,556: Sell $76,732"
    # Formato Binance Futures: "🟢ETHUSDT [Binance] Liquidated Short: $53.71K at $3,748"
    
    patterns = [
        # Patrón 1: WhaleBotRektd - "Exchange Liquidated Long/Short on SYMBOL @ price: Sell/Buy $amount"
        r'(?P<exchange>Binance|Bybit|OKX|Bitmex|Bitfinex|Kraken)\s+Liquidated\s+(?P<side>Long|Short)\s+on\s+(?P<symbol>[A-Z0-9]+USDT)\s+@\s+\$(?P<price>[\d,\.]+):\s+(?:Sell|Buy)\s+\$(?P<amount>[\d,\.]+)',
        
        # Patrón 2: Binance Futures liquidations - "🟢SYMBOL [Exchange] Liquidated Side: $amountK at $price"
        r'[🟢🔴]?\s*(?P<symbol>[A-Z0-9]+USDT)\s+\[(?P<exchange>[^\]]+)\]\s+Liquidated\s+(?P<side>Long|Short):\s+\$(?P<amount>[\d,\.]+)\s*(?P<unit>K|M)?\s+at\s+\$(?P<price>[\d,\.]+)',
        
        # Patrón 3: Formato alternativo con "Liquidated Short/Long"
        r'(?P<symbol>[A-Z0-9]+USDT).*?Liquidated\s+(?P<side>Long|Short).*?\$(?P<amount>[\d,\.]+)\s*(?P<unit>K|M)?',
        
        # Patrón 4: Con exchange explícito
        r'\[(?P<exchange>Binance|Bybit|OKX|Bitmex)\].*?(?P<symbol>[A-Z0-9]+USDT).*?(?P<side>Long|Short).*?\$(?P<amount>[\d,\.]+)\s*(?P<unit>K|M)?',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            data = match.groupdict()
            
            # Extraer exchange si no está en el match
            exchange = data.get('exchange', 'Unknown')
            if exchange == 'Unknown' or not exchange:
                if 'binance' in text.lower():
                    exchange = 'Binance'
                elif 'bybit' in text.lower():
                    exchange = 'Bybit'
                elif 'okx' in text.lower():
                    exchange = 'OKX'
                elif 'bitmex' in text.lower():
                    exchange = 'Bitmex'
            
            # Parsear monto
            amount = parse_amount(data['amount'], data.get('unit'))
            
            if amount == 0:
                continue
            
            return {
                'symbol': data['symbol'].upper(),
                'side': data['side'].capitalize(),
                'exchange': exchange,
                'amount': amount,
                'price': data.get('price', '0').replace(',', '')
            }
    
    return None


async def collect_liquidations_from_channel(client: TelegramClient, channel: str, 
                                           cutoff_time: datetime) -> List[Dict]:
    """
    Recolecta liquidaciones de un canal específico
    """
    liquidations = []
    messages_checked = 0
    
    try:
        async for message in client.iter_messages(channel, limit=200):
            messages_checked += 1
            
            # message.date ya viene con timezone, pero asegurar que cutoff_time también lo tenga
            # Convertir ambos a timestamps para comparación segura
            if message.date.replace(tzinfo=None) < cutoff_time.replace(tzinfo=None):
                break
            
            if not message.text:
                continue
            
            # Extraer información de liquidación
            liq_info = extract_liquidation_info(message.text)
            
            if liq_info and liq_info['symbol'] in SYMBOLS_OF_INTEREST:
                liquidations.append(liq_info)
        
        # Debug info
        if len(liquidations) == 0 and messages_checked > 0:
            print(f" ({messages_checked} msgs verificados)", end='')
        
    except Exception as e:
        print(f"\n⚠️  Error en canal {channel}: {e}")
        import traceback
        traceback.print_exc()
    
    return liquidations


async def collect_all_liquidations() -> LiquidationData:
    """
    Recolecta liquidaciones de todos los canales configurados
    """
    print("📱 Conectando a Telegram...", end=' ', flush=True)
    
    # Inicializar cliente de Telegram
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    
    try:
        await client.start()
        print("✅")
        
        # Calcular tiempo de corte (6 horas atrás) - TIMEZONE AWARE
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)
        
        print(f"\n💥 Recolectando liquidaciones (últimas {HOURS_BACK}h)...")
        
        liq_data = LiquidationData()
        total_collected = 0
        
        # Recolectar de cada canal
        for channel in CHANNELS:
            print(f"   → {channel}...", end=' ', flush=True)
            
            liquidations = await collect_liquidations_from_channel(
                client, channel, cutoff_time
            )
            
            # Agregar a datos
            for liq in liquidations:
                liq_data.add_liquidation(
                    liq['symbol'],
                    liq['side'],
                    liq['exchange'],
                    liq['amount']
                )
            
            total_collected += len(liquidations)
            print(f"✅ ({len(liquidations)} liquidaciones)")
        
        print(f"\n   Total: {total_collected} liquidaciones procesadas")
        
        return liq_data
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return LiquidationData()
    
    finally:
        await client.disconnect()


def format_amount(amount: float) -> str:
    """Formatea monto en K o M"""
    if amount >= 1_000_000:
        return f"${amount/1_000_000:.1f}M"
    elif amount >= 1_000:
        return f"${amount/1_000:.0f}K"
    else:
        return f"${amount:.0f}"


def print_liquidations_summary(liq_data: LiquidationData):
    """Imprime resumen de liquidaciones en consola"""
    summary = liq_data.get_summary()
    
    if not summary:
        print("\n⚠️  No se encontraron liquidaciones en el período")
        return
    
    print(f"\n{'='*70}")
    print(f"  💥 LIQUIDACIONES (últimas {HOURS_BACK}h)")
    print(f"{'='*70}\n")
    
    for symbol in sorted(summary.keys()):
        print(f"📊 {symbol}")
        
        for exchange, data in summary[symbol].items():
            long_count = data['long']['count']
            short_count = data['short']['count']
            long_amount = data['long']['amount']
            short_amount = data['short']['amount']
            
            if long_count > 0 or short_count > 0:
                long_str = f"{long_count} Longs ({format_amount(long_amount)})" if long_count > 0 else "0 Longs"
                short_str = f"{short_count} Shorts ({format_amount(short_amount)})" if short_count > 0 else "0 Shorts"
                
                print(f"   {exchange:10} → {long_str:25} / {short_str}")
        
        print()
    
    print(f"{'='*70}\n")


def analyze_liquidations_signal(symbol: str, liq_data: LiquidationData) -> str:
    """
    Analiza liquidaciones y genera señal interpretativa
    """
    summary = liq_data.get_symbol_summary(symbol)
    
    if not summary or (summary['long_count'] == 0 and summary['short_count'] == 0):
        return "Sin datos de liquidaciones recientes"
    
    long_count = summary['long_count']
    short_count = summary['short_count']
    long_amount = summary['long_amount']
    short_amount = summary['short_amount']
    
    total_count = long_count + short_count
    long_pct = (long_count / total_count * 100) if total_count > 0 else 0
    
    # Análisis
    if long_pct > 70:
        return f"🔴 Liquidaciones masivas de Longs ({long_pct:.0f}%) → Caída fuerte"
    elif long_pct < 30:
        return f"🟢 Liquidaciones masivas de Shorts ({100-long_pct:.0f}%) → Subida fuerte"
    elif long_amount > short_amount * 2:
        return f"🟠 Más Longs liquidados en monto ({format_amount(long_amount)}) → Presión bajista"
    elif short_amount > long_amount * 2:
        return f"🟢 Más Shorts liquidados en monto ({format_amount(short_amount)}) → Presión alcista"
    else:
        return f"⚪ Balance equilibrado (L:{long_count}/S:{short_count})"


async def main():
    """Función principal para testing"""
    print(f"\n{'='*70}")
    print("  📱 LIQUIDATIONS COLLECTOR")
    print(f"{'='*70}\n")
    
    # Recolectar liquidaciones
    liq_data = await collect_all_liquidations()
    
    # Mostrar resumen
    print_liquidations_summary(liq_data)
    
    # Mostrar señales por símbolo
    print(f"{'='*70}")
    print("  🎯 SEÑALES DE LIQUIDACIONES")
    print(f"{'='*70}\n")
    
    for symbol in SYMBOLS_OF_INTEREST:
        signal = analyze_liquidations_signal(symbol, liq_data)
        print(f"{symbol:10} → {signal}")
    
    print(f"\n{'='*70}\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Recolección detenida")