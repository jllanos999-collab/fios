// Configuración del panel. No contiene secretos: la clave anon de Supabase es pública por diseño
// (los datos los protege el Worker + RLS). Publicado, el Worker responde este archivo con los valores reales y la versión.
window.DESPACHO_CONFIG = {
  api: '',               // vacío = mismo origen (servidor local o Worker)
  supabaseUrl: '',       // vacío = entrar con el token del servidor local
  supabaseAnonKey: '',
};
