# 🚀 Crypto Market Analyzer

Sistema modular de análisis de mercado cripto que combina:
- 📊 **Sentimiento** (Long/Short Ratio de Coinglass)
- 📈 **Análisis Técnico** (RSI + EMAs 50/100/200)
- 💥 **Liquidaciones** (Canales de Telegram en tiempo real)

## 📁 Estructura

```
├── coinglass_quick_scrape.py   # Scraper de Coinglass LSR
├── liquidations_collector.py    # Recolector de liquidaciones Telegram
├── analyzer.py                  # Analizador técnico (RSI/EMAs)
├── main.py                      # Orquestador principal ⭐
├── config.py                    # Configuración de API keys (crear manualmente)
├── .gitignore                   # Protege archivos sensibles
└── README.md
```

## 🔧 Instalación

### 1. Clonar repositorio

```bash
git clone <tu-repo>
cd crypto-market-analyzer
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install playwright ccxt pandas numpy telethon
playwright install chromium
```

### 4. Configurar API Keys

Crea un archivo `config.py` en la raíz del proyecto:

```python
# config.py
TELEGRAM_API_ID = 12345678      # Tu API_ID (número, sin comillas)
TELEGRAM_API_HASH = 'abc123...'  # Tu API_HASH (string)
```

**Para obtener credenciales de Telegram:**
1. Ve a https://my.telegram.org
2. Login con tu teléfono
3. "API development tools"
4. Crea una app
5. Copia API_ID y API_HASH

**IMPORTANTE:** `config.py` está en `.gitignore` y NO se subirá a GitHub.

## 🎮 Uso

### Configuración de Módulos

Edita `main.py` líneas 8-11 para activar/desactivar módulos:

```python
ENABLE_COINGLASS = True      # LSR de Coinglass
ENABLE_INDICATORS = True     # RSI + EMAs
ENABLE_LIQUIDATIONS = False  # Liquidaciones Telegram

COINGLASS_FAST_MODE = True   # Modo rápido (0.5s entre símbolos)
```

### Ejecutar análisis

```bash
python main.py
```

### Modos de ejecución:

**1. Solo indicadores técnicos (más rápido, ~5 segundos):**
```python
ENABLE_COINGLASS = False
ENABLE_INDICATORS = True
ENABLE_LIQUIDATIONS = False
```

**2. LSR + Indicadores (recomendado, ~15 segundos):**
```python
ENABLE_COINGLASS = True
ENABLE_INDICATORS = True
ENABLE_LIQUIDATIONS = False
```

**3. Análisis completo (con Telegram, ~25 segundos):**
```python
ENABLE_COINGLASS = True
ENABLE_INDICATORS = True
ENABLE_LIQUIDATIONS = True  # Requiere config.py configurado
```

### Ejecutar módulos individuales

```bash
# Solo Coinglass
python coinglass_quick_scrape.py

# Solo indicadores técnicos
python analyzer.py

# Solo liquidaciones
python liquidations_collector.py
```

## ⚡ Optimización de Velocidad

### Modo Fast (Coinglass)

El `COINGLASS_FAST_MODE = True` reduce tiempos:
- Espera entre símbolos: 1s → 0.5s
- Espera inicial: 2s → 1s
- **Tiempo total: ~15s en lugar de ~25s**

Es seguro y no levanta banderas de bot porque:
- Sigue usando scroll natural
- Mantiene pausas aleatorias
- User-agent realista
- Headless mode

## 📊 Ejemplo de Salida

```
======================================================================
  🚀 CRYPTO MARKET ANALYZER
  2025-01-15 14:32:10 UTC
======================================================================
  Módulos activos: LSR, RSI/EMAs
======================================================================

──────────────────────────────────────────────────────────────────────
  📊 FASE 1: Sentimiento del Mercado (Coinglass LSR)
──────────────────────────────────────────────────────────────────────

📡 Cargando página de Coinglass...
[██████████] 100% ✅

📊 Extrayendo LSR de 4 símbolos:
[██████████] 100% ✅ 4 símbolos

📈 Resultados LSR:

   BTC    → LSR: 0.848 (Long: 45.89% | Short: 54.11%)
   ETH    → LSR: 0.903 (Long: 47.45% | Short: 52.55%)
   SOL    → LSR: 0.932 (Long: 48.25% | Short: 51.75%)
   HYPE   → LSR: 1.099 (Long: 52.36% | Short: 47.64%)

──────────────────────────────────────────────────────────────────────
  📉 FASE 2: Análisis Técnico (RSI + EMAs)
──────────────────────────────────────────────────────────────────────

📈 Obteniendo indicadores de 4 símbolos:
[██████████] 100% ✅ 4 símbolos

⏭️  Fase 3 (Liquidaciones) desactivada

======================================================================
  🎯 ANÁLISIS INTEGRADO
======================================================================

──────────────────────────────────────────────────────────────────────
  BTC
──────────────────────────────────────────────────────────────────────

📊 Sentimiento (LSR):
   LSR: 0.848 | Long: 45.89% | Short: 54.11%
   ✅ Mayoría está Short → Rebote posible

📈 Indicadores Técnicos:
   Precio: $38,450.00 | RSI: 29.8
   EMA50: $38,100.00 | EMA100: $39,500.00 | EMA200: $41,600.00
   🟢 RSI sobreventa → Rebote probable
   📉 Precio < EMA200 → Tendencia bajista

🎯 Conclusión:
   🟢🟢 SEÑAL ALCISTA FUERTE: Shorts dominan + RSI bajo

======================================================================
```

## ⚙️ Configuración Avanzada

### Cambiar timeframe de indicadores

En `main.py` línea de `fetch_ohlcv`:

```python
ohlcv = await exchange.fetch_ohlcv(pair, '4h', limit=250)  # 1h → 4h
```

### Cambiar ventana de liquidaciones

En `liquidations_collector.py`:

```python
HOURS_BACK = 12  # 6h → 12h
```

### Agregar más símbolos

En los 3 archivos principales:

```python
SYMBOLS = ["BTC", "ETH", "SOL", "HYPE", "DOGE", "XRP"]
```

### Agregar más canales de Telegram

En `liquidations_collector.py`:

```python
CHANNELS = [
    'WhaleBotRektd',
    'binance_liquidations01',
    'tu_nuevo_canal'
]
```

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'config'"
- Crea el archivo `config.py` con tus API keys
- O desactiva liquidaciones: `ENABLE_LIQUIDATIONS = False`

### Coinglass muy lento
- Activa modo rápido: `COINGLASS_FAST_MODE = True`
- O desactiva: `ENABLE_COINGLASS = False`

### Telegram no conecta
- Verifica API_ID y API_HASH en `config.py`
- Borra `liquidations_session.session` y reautentica

### Playwright browser error
```bash
playwright install chromium
```

## 🔒 Seguridad para GitHub

### Antes de subir a GitHub:

1. **Verifica que .gitignore existe** con estos contenidos:
```
config.py
*.session
*.session-journal
.venv/
__pycache__/
```

2. **Nunca hagas commit de:**
- `config.py` (API keys)
- `*.session` (sesiones de Telegram)
- `.venv/` (entorno virtual)

3. **Si ya subiste accidentalmente:**
```bash
git rm --cached config.py
git rm --cached *.session
git commit -m "Remove sensitive files"
git push
```

4. **Rota tus credenciales** si se expusieron.

## 📝 Notas de Rendimiento

- **Coinglass (Normal):** ~25 segundos
- **Coinglass (Fast):** ~15 segundos
- **Solo Indicadores:** ~5 segundos
- **Telegram:** ~5-10 segundos adicionales

## 📄 Licencia

Uso personal/educativo. No redistribuir sin permiso.


Sistema completo de análisis de mercado cripto que combina:
- 📊 **Sentimiento** (Long/Short Ratio de Coinglass)
- 📈 **Análisis Técnico** (RSI + EMAs)
- 💥 **Liquidaciones** (Telegram channels)

## 📁 Estructura

```
├── coinglass_quick_scrape.py   # Scraper de Coinglass LSR
├── liquidations_collector.py    # Collector de liquidaciones Telegram
├── analyzer.py                  # Analizador técnico (RSI/EMAs)
└── main.py                      # Orquestador principal ⭐
```

## 🔧 Instalación

### 1. Dependencias Python

```bash
pip install playwright ccxt pandas numpy telethon
playwright install chromium
```

### 2. Configurar Telegram API

Para usar `liquidations_collector.py` necesitas credenciales de Telegram:

1. Ve a https://my.telegram.org
2. Inicia sesión con tu número de teléfono
3. Ve a "API development tools"
4. Crea una aplicación y obtén:
   - `API_ID` (número)
   - `API_HASH` (string)

5. Edita `liquidations_collector.py` y reemplaza:

```python
API_ID = 'YOUR_API_ID'      # Tu API_ID numérico
API_HASH = 'YOUR_API_HASH'  # Tu API_HASH string
```

**IMPORTANTE:** La primera vez que ejecutes el script te pedirá autenticación:
- Introducir tu número de teléfono
- Código de verificación que recibirás por Telegram
- Si tienes 2FA, también tu contraseña

Esto solo se hace UNA VEZ. Se crea un archivo `liquidations_session.session` que guarda la sesión.

## 🎮 Uso

### Ejecutar análisis completo

```bash
python main.py
```

Esto ejecutará las 3 fases automáticamente:
1. ✅ Obtiene LSR de Coinglass (con barra de progreso)
2. ✅ Calcula indicadores técnicos (RSI, EMAs)
3. ✅ Recolecta liquidaciones de Telegram (últimas 6h)
4. ✅ Muestra análisis integrado

### Ejecutar módulos individuales

```bash
# Solo scraper de Coinglass
python coinglass_quick_scrape.py

# Solo análisis técnico
python analyzer.py

# Solo liquidaciones
python liquidations_collector.py
```

## 📊 Ejemplo de Salida

```
======================================================================
  🚀 CRYPTO MARKET ANALYZER
  2025-01-15 14:32:10 UTC
======================================================================

──────────────────────────────────────────────────────────────────────
  📊 FASE 1: Sentimiento del Mercado (Coinglass LSR)
──────────────────────────────────────────────────────────────────────

Obteniendo datos de Coinglass...
[🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩] 100%...
✅ Obteniendo datos de Coinglass completado

📈 Datos LSR obtenidos para 4 símbolos

   BTC    → LSR: 0.848 (Long: 45.89% | Short: 54.11%)
   ETH    → LSR: 0.903 (Long: 47.45% | Short: 52.55%)
   SOL    → LSR: 0.932 (Long: 48.25% | Short: 51.75%)
   HYPE   → LSR: 1.099 (Long: 52.36% | Short: 47.64%)

──────────────────────────────────────────────────────────────────────
  📉 FASE 2: Análisis Técnico (RSI + EMAs)
──────────────────────────────────────────────────────────────────────

Obteniendo indicadores técnicos...
   → BTC... ✅
   → ETH... ✅
   → SOL... ✅
   → HYPE... ✅

──────────────────────────────────────────────────────────────────────
  💥 FASE 3: Liquidaciones Recientes (Telegram)
──────────────────────────────────────────────────────────────────────

📱 Conectando a Telegram... ✅

💥 Recolectando liquidaciones (últimas 6h)...
   → WhaleBotRektd... ✅ (24 liquidaciones)
   → binance_liquidations01... ✅ (18 liquidaciones)

   Total: 42 liquidaciones procesadas

📊 Resumen de liquidaciones:
   BTCUSDT    → L:8/$1.2M S:3/$410K
   ETHUSDT    → L:2/$380K S:1/$90K

======================================================================
  🎯 ANÁLISIS INTEGRADO
======================================================================

──────────────────────────────────────────────────────────────────────
  BTC
──────────────────────────────────────────────────────────────────────

📊 Sentimiento (LSR):
   LSR: 0.848 | Long: 45.89% | Short: 54.11%
   ✅ Mayoría está Short → Posible rebote alcista

📈 Indicadores Técnicos:
   Precio: $38,450.00 | RSI: 29.8
   EMA50: $38,100.00 | EMA100: $39,500.00 | EMA200: $41,600.00
   🟢 RSI en sobreventa → Rebote probable
   📉 Precio bajo EMA200 → Tendencia bajista

💥 Liquidaciones:
   🔴 Liquidaciones masivas de Longs (73%) → Caída fuerte

🎯 Conclusión:
   🟢🟢 SEÑAL ALCISTA FUERTE: Shorts dominan + RSI bajo
   🔴 Longs siendo liquidados + LSR alto → Momentum bajista
```

## ⚙️ Configuración Avanzada

### Cambiar timeframe de indicadores

En `main.py` o `analyzer.py`:

```python
TIMEFRAME = '4h'  # Cambiar de 1h a 4h, 1d, etc.
```

### Cambiar ventana de liquidaciones

En `liquidations_collector.py`:

```python
HOURS_BACK = 12  # Cambiar de 6h a 12h, 24h, etc.
```

### Agregar más símbolos

En los 3 archivos, actualizar:

```python
SYMBOLS = ["BTC", "ETH", "SOL", "HYPE", "DOGE", "XRP"]
```

### Agregar más canales de Telegram

En `liquidations_collector.py`:

```python
CHANNELS = [
    'WhaleBotRektd',
    'binance_liquidations01',
    'tu_nuevo_canal'
]
```

## 🐛 Troubleshooting

### Error: "API_ID" o "API_HASH" inválidos
- Verifica que copiaste correctamente desde https://my.telegram.org
- El API_ID debe ser numérico (sin comillas en el código)
- El API_HASH debe ser string (con comillas)

### Error: Playwright navegador no instalado
```bash
playwright install chromium
```

### Error: "Session expired"
- Borra el archivo `liquidations_session.session`
- Vuelve a ejecutar para autenticarte de nuevo

### Liquidaciones no aparecen
- Verifica que los canales sean públicos
- Ajusta los regex en `extract_liquidation_info()` si el formato cambió
- Aumenta `HOURS_BACK` para buscar en más tiempo

## 📝 Notas

- **Primera ejecución:** Tarda ~30-40 segundos (carga Coinglass + Telegram)
- **Ejecuciones posteriores:** ~20-25 segundos
- **Rate limits:** Respeta los límites de APIs (Binance, Telegram)
- **Headless:** Coinglass corre en modo headless (sin ventana)

## 🔒 Seguridad

- **NO compartas** tu `API_HASH` ni el archivo `.session`
- Agrega a `.gitignore`:
  ```
  *.session
  liquidations_session.session
  ```

## 📄 Licencia

Uso personal/educativo. No redistribuir sin permiso.