// Solo para pruebas: como si lo hablado con ese número, y sus pedidos, hubiera sido hace esas horas
export async function pasaElTiempo(pool, wa, horas) {
  const v = [wa, `${horas} hours`];
  await pool.query('update messages m set created_at = m.created_at - $2::interval from conversations c where c.id = m.conversation_id and c.wa_id = $1', v);
  await pool.query('update conversations set last_inbound_at = last_inbound_at - $2::interval where wa_id = $1', v);
  await pool.query('update orders o set created_at = o.created_at - $2::interval, updated_at = o.updated_at - $2::interval from customers c where c.id = o.customer_id and c.wa_id = $1', v);
}
