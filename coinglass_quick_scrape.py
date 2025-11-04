import asyncio
import random
import re
from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout
from typing import Dict, List, Optional


# Variable global para manejo de interrupciones
shutdown_requested = False


# Configuración
HEADLESS = True  # Cambiar a False para ver el navegador
SYMBOLS = ["BTC", "ETH", "SOL", "HYPE"]
URL = "https://www.coinglass.com/LongShortRatio"
DEFAULT_TIMEOUT = 15000  # 15 segundos


async def random_delay(min_ms: int = 1200, max_ms: int = 3000):
    """Pausa aleatoria para simular comportamiento humano"""
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)


async def find_and_open_mui_dropdown(page: Page) -> bool:
    """Encuentra y abre el dropdown MUI Autocomplete CORRECTO (Exchanges section)"""
    try:
        # Buscar el heading específico y hacer scroll
        try:
            headings = await page.query_selector_all("h2, h3, div")
            
            target_heading = None
            for heading in headings:
                try:
                    text = await heading.inner_text()
                    if "Exchanges" in text and "Long/Short Ratio" in text and "Chart" not in text:
                        target_heading = heading
                        break
                except:
                    continue
            
            if target_heading:
                await target_heading.scroll_into_view_if_needed()
                await random_delay(1500, 2000)
                await page.evaluate("window.scrollBy(0, 100)")
                await random_delay(800, 1200)
            else:
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.7)")
                await random_delay(1500, 2000)
                
        except:
            pass
        
        current_url = page.url
        
        # Buscar botones MUI
        open_buttons = await page.query_selector_all("button[aria-label='Open'][class*='MuiAutocomplete']")
        
        if len(open_buttons) == 0:
            open_buttons = await page.query_selector_all("button[aria-label='Open']")
        
        for button in open_buttons:
            try:
                if not await button.is_visible():
                    continue
                
                parent_context = await button.evaluate("""(el) => {
                    let current = el;
                    for(let i = 0; i < 15; i++) {
                        if (!current) break;
                        const text = current.textContent || '';
                        if (text.includes('Chart') && !text.includes('Exchanges')) {
                            return 'CHART_SECTION';
                        }
                        if (text.includes('Exchanges') && text.includes('Long/Short Ratio') && !text.includes('Chart')) {
                            return 'EXCHANGES_SECTION';
                        }
                        current = current.parentElement;
                    }
                    return 'UNKNOWN';
                }""")
                
                if parent_context != 'EXCHANGES_SECTION':
                    continue
                
                await button.scroll_into_view_if_needed()
                await random_delay(400, 800)
                
                await button.click()
                await random_delay(1200, 1800)
                
                if page.url != current_url:
                    await page.go_back()
                    await random_delay(2000, 3000)
                    continue
                
                try:
                    await page.wait_for_selector("ul[role='listbox']", timeout=5000, state="attached")
                    await random_delay(400, 800)
                    return True
                except:
                    continue
                    
            except:
                continue
        
        return False
        
    except Exception as e:
        return False
    """Encuentra y hace clic en el selector de monedas - EVITA H2"""
    try:
        print("🔍 Buscando el dropdown de monedas...")
        
        # Primero ir a la sección
        try:
            heading = await page.query_selector("text=/Exchanges.*Long.*Short.*Ratio/i")
            if heading:
                await heading.scroll_into_view_if_needed()
                await random_delay(1500, 2500)
        except:
            pass
        
        # NUEVA ESTRATEGIA: Buscar específicamente el dropdown que está JUNTO a "4 hour"
        # Este dropdown tiene características específicas
        
        print("🔍 Estrategia 1: Buscar dropdown cerca de '4 hour'...")
        try:
            # Buscar el texto "4 hour" primero
            four_hour_elements = await page.query_selector_all("text=/4 hour|1 hour|12 hour|24 hour/i")
            
            for four_hour_el in four_hour_elements:
                if not await four_hour_el.is_visible():
                    continue
                
                # Buscar elementos BTC cerca de este
                parent = await four_hour_el.evaluate_handle("el => el.parentElement.parentElement")
                btc_near = await parent.query_selector_all("text=BTC")
                
                for btc_el in btc_near:
                    try:
                        if not await btc_el.is_visible():
                            continue
                        
                        tag = await btc_el.evaluate("el => el.tagName")
                        if tag in ['H1', 'H2', 'H3', 'H4', 'H5', 'H6']:
                            continue
                        
                        in_table = await btc_el.evaluate("el => !!el.closest('table')")
                        if in_table:
                            continue
                        
                        # Obtener info del elemento
                        class_name = await btc_el.evaluate("el => el.className")
                        parent_html = await btc_el.evaluate("el => el.parentElement.outerHTML.substring(0, 200)")
                        
                        print(f"   → Candidato: <{tag}> class='{class_name}'")
                        print(f"   → Parent HTML: {parent_html[:100]}...")
                        
                        # Guardar URL
                        current_url = page.url
                        
                        await btc_el.scroll_into_view_if_needed()
                        await random_delay(500, 1000)
                        
                        print(f"   → Haciendo clic en <{tag}>...")
                        await btc_el.click()
                        await random_delay(1500, 2500)
                        
                        new_url = page.url
                        print(f"   → URL después del clic: {new_url}")
                        
                        if current_url == new_url:
                            print("   ✅ Click exitoso, URL no cambió")
                            return True
                        else:
                            print(f"   ⚠️ URL cambió a: {new_url}, regresando...")
                            await page.go_back()
                            await random_delay(2000, 3000)
                    except Exception as e:
                        print(f"   ⚠️ Error en candidato: {e}")
                        continue
        except Exception as e:
            print(f"⚠️ Error en estrategia 1: {e}")
        
        # Estrategia 2: Buscar por selectores CSS específicos
        print("🔍 Estrategia 2: Selectores CSS específicos...")
        dropdown_selectors = [
            "button:has-text('BTC')",
            "div[class*='select']:has-text('BTC')",
            "div[class*='Select']:has-text('BTC')",
            "[role='button']:has-text('BTC')",
            "span[class*='select']:has-text('BTC')",
        ]
        
        for selector in dropdown_selectors:
            try:
                elements = await page.query_selector_all(selector)
                print(f"   → Probando selector: {selector} (encontrados: {len(elements)})")
                
                for element in elements:
                    is_visible = await element.is_visible()
                    if not is_visible:
                        continue
                    
                    in_table = await element.evaluate("el => !!el.closest('table')")
                    if in_table:
                        print(f"      → Descartado: está en tabla")
                        continue
                    
                    tag = await element.evaluate("el => el.tagName")
                    if tag in ['H1', 'H2', 'H3', 'H4', 'H5', 'H6']:
                        print(f"      → Descartado: es header <{tag}>")
                        continue
                    
                    class_name = await element.evaluate("el => el.className")
                    print(f"      → Candidato válido: <{tag}> class='{class_name}'")
                    
                    current_url = page.url
                    await element.scroll_into_view_if_needed()
                    await random_delay(500, 1000)
                    
                    print(f"      → Haciendo clic...")
                    await element.click()
                    await random_delay(1500, 2500)
                    
                    new_url = page.url
                    print(f"      → URL después: {new_url}")
                    
                    if current_url == new_url:
                        print("      ✅ Click exitoso")
                        return True
                    else:
                        print(f"      ⚠️ URL cambió, regresando...")
                        await page.go_back()
                        await random_delay(2000, 3000)
            except Exception as e:
                print(f"   ⚠️ Error con selector {selector}: {e}")
                continue
        
        print("❌ No se encontró el dropdown")
        return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def select_symbol_from_mui_listbox(page: Page, symbol: str) -> bool:
    """Selecciona un símbolo del listbox MUI abierto"""
    try:
        current_url = page.url
        
        # Verificar que el listbox esté presente
        try:
            await page.wait_for_selector("ul[role='listbox']", timeout=5000, state="attached")
        except:
            return False
        
        await random_delay(400, 800)
        
        # Buscar opciones
        options = await page.query_selector_all("ul[role='listbox'] li")
        
        if len(options) == 0:
            all_uls = await page.query_selector_all("ul")
            for ul in all_uls:
                lis = await ul.query_selector_all("li")
                if len(lis) > 0:
                    options = lis
                    break
        
        if len(options) == 0:
            return False
        
        # Buscar la opción exacta
        for option in options:
            try:
                text = await option.inner_text()
                text = text.strip()
                
                if text == symbol:
                    try:
                        await option.scroll_into_view_if_needed()
                        await random_delay(200, 400)
                    except:
                        pass
                    
                    await option.click()
                    await random_delay(1500, 2500)
                    
                    new_url = page.url
                    
                    if "currencies" in new_url.lower() or new_url != current_url:
                        await page.go_back()
                        await random_delay(2000, 3000)
                        return False
                    
                    return True
                    
            except:
                continue
        
        return False
        
    except Exception as e:
        return False
    """Selecciona un símbolo del dropdown abierto"""
    try:
        print(f"🔍 Abriendo dropdown para cambiar a {symbol}...")
        
        # Buscar el dropdown actual (puede decir BTC, ETH, etc.)
        dropdowns = await page.query_selector_all("button, div[role='button'], [class*='select']")
        
        dropdown_opened = False
        for idx, dropdown in enumerate(dropdowns):
            try:
                text = await dropdown.inner_text()
                # Si contiene el nombre de una moneda y no está en tabla
                if any(coin in text for coin in ["BTC", "ETH", "SOL", "HYPE"]):
                    in_table = await dropdown.evaluate("el => !!el.closest('tr')")
                    if not in_table:
                        tag = await dropdown.evaluate("el => el.tagName")
                        class_name = await dropdown.evaluate("el => el.className")
                        
                        print(f"   → Candidato dropdown #{idx}: <{tag}> class='{class_name}' text='{text.strip()}'")
                        
                        # Guardar URL
                        current_url = page.url
                        
                        await dropdown.scroll_into_view_if_needed()
                        await random_delay(300, 600)
                        
                        print(f"   → Haciendo clic en dropdown...")
                        await dropdown.click()
                        await random_delay(1000, 2000)
                        
                        new_url = page.url
                        print(f"   → URL después del clic: {new_url}")
                        
                        # Verificar que no cambió de página
                        if page.url != current_url:
                            print(f"   ⚠️ Dropdown cambió de página, regresando...")
                            await page.go_back()
                            await random_delay(2000, 3000)
                            continue
                        
                        dropdown_opened = True
                        print(f"   ✅ Dropdown abierto exitosamente")
                        break
            except Exception as e:
                print(f"   ⚠️ Error con dropdown #{idx}: {e}")
                continue
        
        if not dropdown_opened:
            print("⚠️ No se pudo abrir el dropdown")
            return False
        
        # Ahora buscar la opción del símbolo
        await random_delay(500, 1000)
        
        print(f"🔍 Buscando opción {symbol} en el dropdown abierto...")
        
        # Buscar todos los elementos con el texto del símbolo
        elements = await page.query_selector_all(f"text={symbol}")
        
        print(f"   → Encontrados {len(elements)} elementos con texto '{symbol}'")
        
        for idx, element in enumerate(elements):
            try:
                is_visible = await element.is_visible()
                if not is_visible:
                    print(f"      → Elemento #{idx}: no visible")
                    continue
                
                text = await element.inner_text()
                tag = await element.evaluate("el => el.tagName")
                
                print(f"      → Elemento #{idx}: <{tag}> text='{text.strip()}'")
                
                if text.strip() == symbol:
                    print(f"      → ¡Coincidencia exacta! Haciendo clic...")
                    
                    current_url = page.url
                    await element.click()
                    await random_delay(2000, 4000)
                    
                    new_url = page.url
                    print(f"      → URL después del clic: {new_url}")
                    
                    if "currencies" in new_url.lower():
                        print(f"      ⚠️ Se fue a currencies, regresando...")
                        await page.go_back()
                        await random_delay(2000, 3000)
                        continue
                    
                    print(f"      ✅ Símbolo seleccionado exitosamente")
                    return True
            except Exception as e:
                print(f"      ⚠️ Error con elemento #{idx}: {e}")
                continue
        
        print(f"⚠️  No se pudo seleccionar {symbol}")
        return False
        
    except Exception as e:
        print(f"❌ Error seleccionando {symbol}: {e}")
        return False


async def select_symbol(page: Page, symbol: str) -> bool:
    """
    Abre el dropdown MUI y selecciona el símbolo especificado
    """
    try:
        # Abrir el dropdown MUI
        if not await find_and_open_mui_dropdown(page):
            return False
        
        # Seleccionar el símbolo del listbox
        return await select_symbol_from_mui_listbox(page, symbol)
        
    except Exception as e:
        print(f"❌ Error al seleccionar {symbol}: {e}")
        return False


async def extract_general_average(page: Page, symbol: str) -> Optional[Dict[str, str]]:
    """
    Extrae SOLO el promedio general (los porcentajes de hasta arriba)
    """
    try:
        # Esperar a que se actualicen los datos
        await random_delay(1500, 2500)
        
        # Buscar los divs con porcentajes
        percentage_divs = await page.query_selector_all("div.cg-style-i4e4a6")
        
        if len(percentage_divs) < 2:
            # Fallback: buscar cualquier div pequeño con %
            all_divs = await page.query_selector_all("div")
            percentage_divs = []
            for div in all_divs:
                try:
                    text = await div.inner_text()
                    if '%' in text and len(text) < 20:
                        percentage_divs.append(div)
                except:
                    continue
        
        if len(percentage_divs) < 2:
            return None
        
        # Los primeros 2 porcentajes son el promedio general
        long_text = await percentage_divs[0].inner_text()
        short_text = await percentage_divs[1].inner_text()
        
        # Extraer solo el número
        long_match = re.search(r'(\d+\.?\d*)\s*%', long_text)
        short_match = re.search(r'(\d+\.?\d*)\s*%', short_text)
        
        if not long_match or not short_match:
            return None
        
        long_pct = long_match.group(1)
        short_pct = short_match.group(1)
        
        # Validar rangos
        long_val = float(long_pct)
        short_val = float(short_pct)
        
        if not (0 < long_val < 100 and 0 < short_val < 100):
            return None
        
        return {
            'long': long_pct,
            'short': short_pct
        }
        
    except Exception as e:
        print(f"❌ Error extrayendo promedio: {e}")
        return None
    """
    Extrae el promedio general y los primeros 5 exchanges
    NO usa <table>, usa divs de Ant Design y MUI
    """
    try:
        print(f"📊 Extrayendo datos para {symbol}...")
        
        # Esperar a que se actualicen los datos
        await random_delay(2000, 3000)
        
        rows_data = []
        
        # La estructura real es con divs, NO tablas HTML
        # Buscar el contenedor principal con la clase de estilo
        
        # Estrategia 1: Buscar todos los divs que contienen porcentajes
        print(f"🔍 Buscando elementos con porcentajes...")
        
        # Buscar específicamente los divs con clase cg-style-i4e4a6 que contienen los porcentajes
        percentage_divs = await page.query_selector_all("div.cg-style-i4e4a6")
        print(f"   → Encontrados {len(percentage_divs)} divs con porcentajes")
        
        if len(percentage_divs) == 0:
            # Fallback: buscar cualquier div que contenga %
            print(f"   → Buscando divs con '%'...")
            all_divs = await page.query_selector_all("div")
            percentage_divs = []
            for div in all_divs:
                try:
                    text = await div.inner_text()
                    if '%' in text and len(text) < 20:  # Solo divs pequeños con %
                        percentage_divs.append(div)
                except:
                    continue
            print(f"   → Encontrados {len(percentage_divs)} divs con '%'")
        
        # Agrupar los porcentajes en pares (Long%, Short%)
        # Cada fila tiene 2 porcentajes consecutivos
        
        # Primero obtener todos los textos de porcentajes
        all_percentages = []
        for div in percentage_divs:
            try:
                text = await div.inner_text()
                text = text.strip()
                # Verificar que sea un porcentaje válido
                if '%' in text:
                    # Extraer solo el número
                    match = re.search(r'(\d+\.?\d*)\s*%', text)
                    if match:
                        pct = match.group(1)
                        all_percentages.append(pct)
            except:
                continue
        
        print(f"   → Porcentajes extraídos: {len(all_percentages)}")
        print(f"   → Primeros 10: {all_percentages[:10]}")
        
        # Los porcentajes vienen en pares: Long%, Short%
        # El primer par es el promedio general de BTC
        if len(all_percentages) >= 2:
            general_long = all_percentages[0]
            general_short = all_percentages[1]
            print(f"\n📍 Promedio General de {symbol}:")
            print(f"   Long: {general_long}% | Short: {general_short}%")
        
        # Ahora buscar los nombres de los exchanges
        # Los exchanges están en elementos con texto como "Binance", "OKX", etc.
        print(f"\n🔍 Buscando nombres de exchanges...")
        
        # Buscar elementos que contengan nombres conocidos de exchanges
        known_exchanges = ["Binance", "OKX", "Bybit", "KuCoin", "Gate", "Bitget", 
                          "WhiteBIT", "BingX", "MEXC", "Bitunix", "BloFin", "Kraken",
                          "Coinbase", "Huobi", "Bitfinex"]
        
        found_exchanges = []
        
        # Buscar en todos los elementos de texto
        all_text_elements = await page.query_selector_all("div, span, p")
        
        for element in all_text_elements:
            try:
                text = await element.inner_text()
                text = text.strip()
                
                # Verificar si el texto es exactamente un exchange conocido
                # o si empieza con número + exchange (ej: "1 Binance")
                for exchange in known_exchanges:
                    if text == exchange or text.endswith(exchange):
                        # Verificar que no esté duplicado
                        if exchange not in found_exchanges:
                            found_exchanges.append(exchange)
                            if len(found_exchanges) >= 5:
                                break
                        break
                        
            except:
                continue
            
            if len(found_exchanges) >= 5:
                break
        
        print(f"   → Exchanges encontrados: {found_exchanges}")
        
        # Combinar exchanges con porcentajes
        # Después del promedio general (primeros 2), vienen los exchanges
        # Cada exchange tiene 2 porcentajes: Long% y Short%
        
        for i, exchange in enumerate(found_exchanges):
            # El índice en all_percentages: 2 (promedio) + i*2 (pares anteriores)
            long_idx = 2 + (i * 2)
            short_idx = long_idx + 1
            
            if short_idx < len(all_percentages):
                long_pct = all_percentages[long_idx]
                short_pct = all_percentages[short_idx]
                
                try:
                    # Validar que sean porcentajes válidos
                    long_val = float(long_pct)
                    short_val = float(short_pct)
                    
                    if 0 < long_val < 100 and 0 < short_val < 100:
                        rows_data.append({
                            'exchange': exchange,
                            'long': long_pct,
                            'short': short_pct
                        })
                except:
                    continue
        
        if rows_data:
            print(f"\n✅ Extraídos {len(rows_data)} exchanges")
        else:
            print(f"\n⚠️  No se extrajeron datos válidos")
        
        return rows_data if rows_data else None
        
    except Exception as e:
        print(f"❌ Error extrayendo datos: {e}")
        import traceback
        traceback.print_exc()
        return None


async def scrape_for_symbol(page: Page, symbol: str, is_first: bool = False, silent: bool = False) -> Optional[Dict]:
    """
    Scrapea datos para un símbolo específico
    silent: si es True, no imprime nada (para uso desde analyzer)
    """
    if not silent:
        print(f"{symbol}... ", end='', flush=True)
    
    # Verificar que estamos en la URL correcta
    current_url = page.url
    if "LongShortRatio" not in current_url:
        await page.goto(URL, wait_until='networkidle', timeout=30000)
        await random_delay(2000, 3000)
        is_first = True
    
    # Para BTC (primera vez) no hace falta seleccionar, ya está por defecto
    if not is_first:
        if not await select_symbol(page, symbol):
            if not silent:
                print(f"❌")
            return None
    
    # Extraer el promedio general
    data = await extract_general_average(page, symbol)
    
    if not data:
        if not silent:
            print(f"❌")
        return None
    
    long_pct = float(data['long'])
    short_pct = float(data['short'])
    lsr = long_pct / short_pct if short_pct != 0 else 0
    
    if not silent:
        print(f"✅ Long: {long_pct:.2f}% | Short: {short_pct:.2f}% | LSR: {lsr:.3f}")
    
    return {
        'symbol': symbol,
        'long': long_pct,
        'short': short_pct,
        'lsr': lsr
    }


async def main():
    """Función principal que ejecuta el scraping para todos los símbolos"""
    global shutdown_requested
    
    print(f"\n{'='*60}")
    print("  🚀 Coinglass Long/Short Ratio Scraper")
    print(f"{'='*60}")
    print(f"  Símbolos: {', '.join(SYMBOLS)}")
    print(f"  Presiona Ctrl+C para detener")
    print(f"{'='*60}\n")
    
    results = []
    browser = None
    
    try:
        async with async_playwright() as p:
            try:
                browser = await p.chromium.launch(
                    headless=HEADLESS,
                    args=['--disable-blink-features=AutomationControlled']
                )
                
                context = await browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                )
                
                page = await context.new_page()
                page.set_default_timeout(DEFAULT_TIMEOUT)
                
                print("📡 Cargando página...", end=' ', flush=True)
                await page.goto(URL, wait_until='networkidle', timeout=60000)
                print("✅\n")
                
                await random_delay(2000, 3000)
                
                # Scrapear cada símbolo
                print("📊 Extrayendo datos:\n")
                for idx, symbol in enumerate(SYMBOLS):
                    if shutdown_requested:
                        print("\n⚠️  Detenido por el usuario")
                        break
                    
                    try:
                        is_first = (idx == 0)
                        result = await scrape_for_symbol(page, symbol, is_first)
                        if result:
                            results.append(result)
                        await random_delay(1200, 2000)
                    except Exception as e:
                        if shutdown_requested:
                            break
                        print(f"❌ Error")
                        continue
                
                if browser:
                    await browser.close()
                    browser = None
                
            except PlaywrightTimeout:
                print("\n❌ Timeout al cargar la página")
                return
            except Exception as e:
                if not shutdown_requested:
                    print(f"\n❌ Error: {e}")
                return
                
    except KeyboardInterrupt:
        print("\n⚠️  Deteniendo...")
    finally:
        if browser:
            try:
                await browser.close()
            except:
                pass
    
    # Mostrar resumen final
    if not shutdown_requested and results:
        print(f"\n{'='*60}")
        print("  📊 RESUMEN GLOBAL")
        print(f"{'='*60}\n")
        
        for result in results:
            print(f"  {result['symbol']:6}  │  Long: {result['long']:6.2f}%  │  Short: {result['short']:6.2f}%  │  LSR: {result['lsr']:.3f}")
        
        print(f"\n{'='*60}\n")
    elif not results and not shutdown_requested:
        print("\n⚠️  No se obtuvieron resultados\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Script detenido correctamente")
        import sys
        sys.exit(0)