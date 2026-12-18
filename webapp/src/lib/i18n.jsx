import React, { createContext, useContext, useEffect, useMemo, useState } from 'react'

const DICT = {
  en: {
    app_sub: 'WEST MARKET TERMINAL', home:'Home', market:'Market', tools:'Tools', live:'Live', calculators:'Calculators', live_overlay:'Live / Overlay', system:'System',
    overview:'Overview', resources:'Resources', bags:'Bags', weapons:'Weapons', armor:'Armor', offhand:'Off-hand', capes:'Capes', potions:'Potions', food:'Food', mounts:'Mounts',
    search_item:'Search item...', market_title:'Market', market_sub:'Prices, spread and opportunities by city. AODP data (local cache).',
    opportunities:'Opportunities', best_net_profit:'highest net profit', no_items:'No items found.', loading_prices:'Loading prices...',
    best_ask:'Best ask', best_bid:'Best bid', spread:'Spread', cities_ask:'Cities w/ ask', cities_bid:'Cities w/ bid', updated:'Updated',
    sell_orders:'sell orders', buy_orders:'buy orders', chart_price:'Price chart', city_book:'City book', ask_bid:'ask / bid',
    volume:'Volume', volume_main:'Volume (main city)', points:'focus points', no_history:'No history available.',
    market_item:'Market / Item', back:'Back', silver:'silver', selected_period:'selected period', period:'window', city:'City', age:'Age',
    tools_title:'Market tools', tools_sub:'Calculator, gold, top market and watchlist. Everything in one system.',
    gold:'Gold', tax:'Tax', setup:'Setup', mode:'Mode', local:'local', calc_local:'local harness calculation',
    flip_calc:'Flip calculator', net_profit:'net profit', buy_price:'Buy price', sell_price:'Sell price', tax_pct:'Tax %', setup_pct:'Setup %',
    calculate:'Calculate', calculating:'Calculating...', profit:'Profit', load:'Load', loading:'Loading...', no_result:'No result yet.',
    silver_per_gold:'silver / gold', load_history:'Load to see history.', top_market_item:'Top market by item', open_item:'Open item',
    lowest_asks:'Lowest asks', highest_bids:'Highest bids', search_item_hint:'Search an item to see best orders.',
    watchlist:'Watchlist', refresh:'Refresh', item:'Item', type:'Type', target_price:'Target price', add:'Add', remove:'remove',
    alerts:'Watchlist alerts', check:'Check', no_alerts:'No alerts triggered.', click_check:'Click check.',
    player_intel:'Player intel', player_name:'Player name', consult_intel:'Check intel', clear:'Clear',
    chat_assistant:'Chat / assistant', question:'Question', send:'Send', ask_hint:'Ask about price, route, flip, black market, farming, crafting, transport.',
    live_title:'Live / Overlay', live_sub:'Real-time state sent by the Windows overlay.', status:'Status', detected:'detected', ocr_lines:'OCR lines', last_capture:'last capture',
    current_state:'Current state', player:'player', guild:'guild', map:'map', ui_open:'UI open', ip:'IP', loot:'loot', no_lines:'No lines yet.',
    price:'Price', sell_now:'sell now', buy_now:'buy now', lang:'Language'
  },
  pt: {
    app_sub: 'TERMINAL DE MERCADO WEST', home:'Home', market:'Mercado', tools:'Ferramentas', live:'Live', calculators:'Calculadoras', live_overlay:'Live / Overlay', system:'Sistema',
    overview:'Visão geral', resources:'Recursos', bags:'Bolsas', weapons:'Armas', armor:'Armaduras', offhand:'Mão secundária', capes:'Capas', potions:'Poções', food:'Comida', mounts:'Montarias',
    search_item:'Buscar item...', market_title:'Mercado', market_sub:'Preços, spread e oportunidades por cidade. Dados AODP (cache local).',
    opportunities:'Oportunidades', best_net_profit:'maior lucro líquido', no_items:'Nenhum item encontrado.', loading_prices:'Carregando preços...',
    best_ask:'Melhor ask', best_bid:'Melhor bid', spread:'Spread', cities_ask:'Cidades c/ ask', cities_bid:'Cidades c/ bid', updated:'Atualização',
    sell_orders:'ordens de venda', buy_orders:'ordens de compra', chart_price:'Gráfico de preço', city_book:'Livro por cidade', ask_bid:'ask / bid',
    volume:'Volume', volume_main:'Volume (cidade principal)', points:'pts foco', no_history:'Sem histórico disponível.',
    market_item:'Mercado / Item', back:'Voltar', silver:'prata', selected_period:'período selecionado', period:'janela', city:'Cidade', age:'Idade',
    tools_title:'Ferramentas de mercado', tools_sub:'Calculadora, ouro, top de mercado e watchlist. Tudo no mesmo sistema.',
    gold:'Ouro', tax:'Taxa', setup:'Setup', mode:'Modo', local:'Local', calc_local:'cálculo no harness',
    flip_calc:'Calculadora de flip', net_profit:'lucro líquido', buy_price:'Preço de compra', sell_price:'Preço de venda', tax_pct:'Taxa %', setup_pct:'Setup %',
    calculate:'Calcular', calculating:'Calculando...', profit:'Lucro', load:'Carregar', loading:'Carregando...', no_result:'Sem resultado ainda.',
    silver_per_gold:'silver / ouro', load_history:'Carregue para ver histórico.', top_market_item:'Top mercado por item', open_item:'Abrir item',
    lowest_asks:'Menores asks', highest_bids:'Maiores bids', search_item_hint:'Busque um item para ver melhores ordens.',
    watchlist:'Watchlist', refresh:'Atualizar', item:'Item', type:'Tipo', target_price:'Preço alvo', add:'Adicionar', remove:'remover',
    alerts:'Alertas de watchlist', check:'Verificar', no_alerts:'Nenhum alerta disparado.', click_check:'Clique em verificar.',
    player_intel:'Intel do jogador', player_name:'Nome do jogador', consult_intel:'Consultar intel', clear:'Limpar',
    chat_assistant:'Chat / assistente', question:'Pergunta', send:'Enviar', ask_hint:'Pergunte sobre preço, rota, flip, black market, farming, crafting, transporte.',
    live_title:'Live / Overlay', live_sub:'Estado em tempo real enviado pelo overlay do Windows.', status:'Status', detected:'detectada', ocr_lines:'Linhas OCR', last_capture:'última captura',
    current_state:'Estado atual', player:'jogador', guild:'guilda', map:'mapa', ui_open:'UI aberta', ip:'IP', loot:'loot', no_lines:'Sem linhas ainda.',
    price:'Preço', sell_now:'venda agora', buy_now:'compra agora', lang:'Idioma'
  },
  es: {
    app_sub: 'TERMINAL DE MERCADO WEST', home:'Inicio', market:'Mercado', tools:'Herramientas', live:'En vivo', calculators:'Calculadoras', live_overlay:'En vivo / Overlay', system:'Sistema',
    overview:'General', resources:'Recursos', bags:'Bolsas', weapons:'Armas', armor:'Armaduras', offhand:'Mano secundaria', capes:'Capas', potions:'Pociones', food:'Comida', mounts:'Monturas',
    search_item:'Buscar objeto...', market_title:'Mercado', market_sub:'Precios, spread y oportunidades por ciudad. Datos AODP (caché local).',
    opportunities:'Oportunidades', best_net_profit:'mayor ganancia neta', no_items:'No se encontraron objetos.', loading_prices:'Cargando precios...',
    best_ask:'Mejor ask', best_bid:'Mejor bid', spread:'Spread', cities_ask:'Ciudades c/ ask', cities_bid:'Ciudades c/ bid', updated:'Actualización',
    sell_orders:'órdenes de venta', buy_orders:'órdenes de compra', chart_price:'Gráfico de precio', city_book:'Libro por ciudad', ask_bid:'ask / bid',
    volume:'Volumen', volume_main:'Volumen (ciudad principal)', points:'pts foco', no_history:'Sin historial disponible.',
    market_item:'Mercado / Objeto', back:'Volver', silver:'plata', selected_period:'período seleccionado', period:'ventana', city:'Ciudad', age:'Edad',
    tools_title:'Herramientas de mercado', tools_sub:'Calculadora, oro, top de mercado y watchlist. Todo en un sistema.',
    gold:'Oro', tax:'Tasa', setup:'Setup', mode:'Modo', local:'Local', calc_local:'cálculo local del harness',
    flip_calc:'Calculadora de flip', net_profit:'ganancia neta', buy_price:'Precio de compra', sell_price:'Precio de venta', tax_pct:'Tasa %', setup_pct:'Setup %',
    calculate:'Calcular', calculating:'Calculando...', profit:'Ganancia', load:'Cargar', loading:'Cargando...', no_result:'Sin resultado aún.',
    silver_per_gold:'plata / oro', load_history:'Carga para ver historial.', top_market_item:'Top mercado por objeto', open_item:'Abrir objeto',
    lowest_asks:'Asks más bajos', highest_bids:'Bids más altos', search_item_hint:'Busca un objeto para ver mejores órdenes.',
    watchlist:'Watchlist', refresh:'Actualizar', item:'Objeto', type:'Tipo', target_price:'Precio objetivo', add:'Agregar', remove:'quitar',
    alerts:'Alertas de watchlist', check:'Verificar', no_alerts:'Ninguna alerta activada.', click_check:'Haz clic en verificar.',
    player_intel:'Intel del jugador', player_name:'Nombre del jugador', consult_intel:'Consultar intel', clear:'Limpiar',
    chat_assistant:'Chat / asistente', question:'Pregunta', send:'Enviar', ask_hint:'Pregunta sobre precio, ruta, flip, black market, farming, crafting, transporte.',
    live_title:'En vivo / Overlay', live_sub:'Estado en tiempo real enviado por el overlay de Windows.', status:'Estado', detected:'detectada', ocr_lines:'Líneas OCR', last_capture:'última captura',
    current_state:'Estado actual', player:'jugador', guild:'gremio', map:'mapa', ui_open:'UI abierta', ip:'IP', loot:'botín', no_lines:'Aún no hay líneas.',
    price:'Precio', sell_now:'vender ahora', buy_now:'comprar ahora', lang:'Idioma'
  }
}

const Ctx = createContext(null)
const norm = (l) => (l||'').toLowerCase().startsWith('pt') ? 'pt' : (l||'').toLowerCase().startsWith('es') ? 'es' : 'en'

export function I18nProvider({ children }) {
  const [lang, setLang] = useState(() => localStorage.getItem('harness_lang') || norm(navigator.language))
  useEffect(()=>{ localStorage.setItem('harness_lang', lang); document.documentElement.lang = lang }, [lang])
  const t = useMemo(()=> (k)=> (DICT[lang] && DICT[lang][k]) || DICT.en[k] || k, [lang])
  return <Ctx.Provider value={{lang,setLang,t}}>{children}</Ctx.Provider>
}
export function useI18n(){ return useContext(Ctx) }
