// La IA a veces manda null en lo que no aplica, o textos largos: se ordena antes de validar, sin inventar nada.
export function normalizarMenu(s) {
  if (!s || typeof s !== 'object') return s;
  const corto = (v, n) => (typeof v === 'string' ? v.trim().slice(0, n) : '');
  if (s.title == null || typeof s.title === 'string') s.title = corto(s.title, 60);
  if (s.summary == null || typeof s.summary === 'string') s.summary = corto(s.summary, 300);
  if (s.items == null) s.items = [];
  if (Array.isArray(s.items)) s.items = s.items.filter((i) => typeof i?.name === 'string' && i.name.trim()).slice(0, 150).map((i) => {
    const o = { name: corto(i.name, 100) }, sec = corto(i.section, 60), det = corto(i.detail, 200);
    if (sec) o.section = sec;
    if (det) o.detail = det;
    return o;
  });
  return s;
}
