// Crea (o recrea) una base local con el stub de Supabase, 001, 002 y la semilla demo.
// Uso: node dev/preparar-db.mjs [nombre]   (PGHOST/PGPORT/PGUSER del entorno)
import pg from 'pg';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const aqui = (p) => fileURLToPath(new URL(p, import.meta.url));
export const ARCHIVOS = ['../../db/tests/00_supabase_stub.sql', '../../db/001_schema.sql', '../../db/002_orquestador.sql', '../../db/003_endurecer.sql', '../../db/004_zona_socios.sql', '../../db/005_finanzas.sql', '../../db/006_fotos.sql', '../../db/007_menus.sql', '../../db/008_prioridad.sql', '../../db/009_provincias.sql', './semilla.sql'];

export function configPg(database) {
  return { host: process.env.PGHOST ?? '/var/tmp/pgdesp', port: Number(process.env.PGPORT ?? 5499),
    user: process.env.PGUSER ?? 'postgres', password: process.env.PGPASSWORD, database };
}

export async function prepararDb(nombre = 'despacho_local', { recrear = true } = {}) {
  if (!/^[a-z_][a-z0-9_]*$/.test(nombre)) throw new Error('nombre inválido');
  const admin = new pg.Client(configPg('postgres'));
  await admin.connect();
  const existe = (await admin.query('select 1 from pg_database where datname = $1', [nombre])).rowCount > 0;
  if (recrear && existe) await admin.query(`drop database ${nombre} with (force)`);
  if (recrear || !existe) await admin.query(`create database ${nombre}`);
  await admin.end();
  if (!recrear && existe) return configPg(nombre);
  const c = new pg.Client(configPg(nombre));
  await c.connect();
  for (const f of ARCHIVOS) {
    const sql = readFileSync(aqui(f), 'utf8').replace(/^\\.*$/gm, '');   // quita metacomandos de psql
    await c.query(sql);
  }
  await c.end();
  return configPg(nombre);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const cfg = await prepararDb(process.argv[2] ?? 'despacho_local');
  console.log('lista:', cfg.database);
}
