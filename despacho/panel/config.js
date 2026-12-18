// Configuración del panel. No contiene secretos: la clave anon de Supabase es pública por diseño
// (los datos los protege el Worker + RLS). Para el APK, el workflow reescribe este archivo.
window.DESPACHO_CONFIG = {
  api: '',               // vacío = mismo origen (servidor local o Worker). En el APK: 'https://despacho.TU-CUENTA.workers.dev'
  supabaseUrl: '',       // vacío = entrar con el token del servidor local
  supabaseAnonKey: '',
};
