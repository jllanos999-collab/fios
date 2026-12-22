// Antes de publicar: con la clave real del Worker, ¿se puede leer lo que usan el panel y el bot? (solo lectura)
const { SB_URL, KEY } = process.env;
const h = { apikey: KEY, Authorization: 'Bearer ' + KEY, 'Content-Type': 'application/json' };
const pide = async (ruta, body) => {
  const r = await fetch(`${SB_URL}/rest/v1/${ruta}`, { method: body ? 'POST' : 'GET', headers: h, body: body && JSON.stringify(body) });
  if (!r.ok) throw new Error(`${ruta}: ${r.status} ${(await r.text()).slice(0, 200)}`);
  await r.arrayBuffer();
};
const TABLAS = ['merchants', 'merchant_menus', 'catalog_items', 'orders', 'riders', 'customers', 'conversations', 'partners'];
await Promise.all([...TABLAS.map((t) => pide(`${t}?select=*&limit=1`)), pide('rpc/fn_search_all', { p_query: 'pizza' }), pide('rpc/fn_list_merchants', {})]);
console.log(`datos OK (${TABLAS.length} tablas, buscador y comercios)`);
