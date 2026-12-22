package app.fios.demo;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobParameters;
import android.app.job.JobService;
import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.os.Build;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Revisa las alarmas de precio con la app cerrada (Android lo despierta cada 15 minutos aproximadamente). */
public class AlarmJob extends JobService {
    static final String CH = "alarmas";
    private static final String TAG = "FiosAlarm";
    private static final String[] BN = { "https://api.binance.com", "https://data-api.binance.vision" };
    private volatile boolean stop;

    @Override
    public boolean onStartJob(final JobParameters p) {
        if (FiosAlarmPlugin.active) return false; /* con la app abierta suenan ahí */
        stop = false;
        new Thread(() -> {
            try {
                check();
            } catch (Exception e) {
                Log.w(TAG, "revisión: " + e);
            }
            jobFinished(p, false);
        }).start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters p) {
        stop = true;
        return false;
    }

    private void check() throws JSONException {
        JSONArray al = AlarmStore.list(this, "al");
        long now = System.currentTimeMillis() / 1000;
        Map<String, Long> from = new HashMap<>();
        Set<String> syms = new LinkedHashSet<>();
        Map<String, Boolean> crypto = new HashMap<>();
        for (int i = 0; i < al.length(); i++) {
            JSONObject a = al.getJSONObject(i);
            String s = a.getString("s");
            syms.add(s);
            crypto.put(s, "bn".equals(a.optString("src")));
            Long f = from.get(s);
            if (f == null || a.getLong("ck") < f) from.put(s, a.getLong("ck"));
        }
        for (String s : syms) {
            if (stop) return;
            boolean c = Boolean.TRUE.equals(crypto.get(s));
            if (!AlarmRules.due(c, now, AlarmStore.sp(this).getLong("run_" + s, 0))) continue;
            try {
                double[][] bars = bars(s, c, from.get(s), now);
                AlarmStore.sp(this).edit().putLong("run_" + s, now).apply();
                apply(s, bars);
            } catch (IOException | JSONException e) {
                Log.w(TAG, s + ": " + e);
            }
        }
    }

    /** Velas reales [hora, máximo, mínimo] desde la última revisión. */
    private double[][] bars(String s, boolean c, long from, long now) throws IOException, JSONException {
        int step = AlarmRules.step(c, now - from);
        String iv = AlarmRules.interval(c, step);
        if (c) {
            IOException last = null;
            for (String h : BN) {
                try {
                    JSONArray k = new JSONArray(get(h + "/api/v3/klines?symbol=" + s + "&interval=" + iv + "&startTime=" + from * 1000 + "&limit=1000"));
                    double[][] o = new double[k.length()][];
                    for (int i = 0; i < o.length; i++) {
                        JSONArray b = k.getJSONArray(i);
                        o[i] = new double[] { b.getLong(0) / 1000.0, Double.parseDouble(b.getString(2)), Double.parseDouble(b.getString(3)) };
                    }
                    return o;
                } catch (IOException e) {
                    last = e;
                }
            }
            throw last;
        }
        long n = Math.min(1000, (now - from) / step + 10);
        String url = AlarmStore.sp(this).getString("url", "");
        JSONArray k = new JSONObject(get(url + "market/candles?s=" + URLEncoder.encode(s, "UTF-8") + "&i=" + iv + "&n=" + n + "&fid=" + URLEncoder.encode(AlarmStore.sp(this).getString("fid", ""), "UTF-8"))).getJSONArray("bars");
        double[][] o = new double[k.length()][];
        for (int i = 0; i < o.length; i++) {
            JSONObject b = k.getJSONObject(i);
            o[i] = new double[] { b.getLong("time"), b.getDouble("high"), b.getDouble("low") };
        }
        return o;
    }

    private void apply(String s, double[][] bars) throws JSONException {
        if (bars.length == 0) return;
        synchronized (AlarmStore.LOCK) {
            /* se vuelve a leer: la app pudo cambiar la lista mientras se consultaba el precio */
            JSONArray al = AlarmStore.list(this, "al"), keep = new JSONArray(), fired = AlarmStore.list(this, "fired");
            for (int i = 0; i < al.length(); i++) {
                JSONObject a = al.getJSONObject(i);
                long at = 0;
                if (a.getString("s").equals(s)) {
                    for (double[] b : bars) {
                        if (AlarmRules.hit(a.getString("d"), a.getDouble("p"), a.getLong("ck"), (long) b[0], b[1], b[2])) {
                            at = (long) b[0];
                            break;
                        }
                    }
                    if (at == 0) a.put("ck", Math.max(a.getLong("ck"), (long) bars[bars.length - 1][0]));
                }
                if (at == 0) {
                    keep.put(a);
                } else {
                    fired.put(new JSONObject().put("id", a.getInt("id")).put("t", at));
                    show(this, a.getInt("id"), AlarmStore.sp(this).getString("title", "Fi.OS"), a.getString("tx"));
                }
            }
            AlarmStore.sp(this).edit().putString("al", keep.toString()).putString("fired", fired.toString()).apply();
            if (keep.length() == 0) AlarmStore.schedule(this, false);
        }
    }

    static void show(Context c, int id, String title, String text) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(CH, "Alarmas de precio", NotificationManager.IMPORTANCE_HIGH);
            ch.enableVibration(true);
            ch.setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION), new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION_EVENT).build());
            nm.createNotificationChannel(ch);
            b = new Notification.Builder(c, CH);
        } else {
            b = new Notification.Builder(c).setPriority(Notification.PRIORITY_HIGH).setDefaults(Notification.DEFAULT_ALL);
        }
        Intent i = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        nm.notify("alarma", id, b.setSmallIcon(R.drawable.ic_stat_fios).setColor(0xFF2F6BFF).setContentTitle(title).setContentText(text)
            .setStyle(new Notification.BigTextStyle().bigText(text)).setAutoCancel(true)
            .setContentIntent(PendingIntent.getActivity(c, 0, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT)).build());
    }

    private static String get(String u) throws IOException {
        HttpURLConnection h = (HttpURLConnection) new URL(u).openConnection();
        h.setConnectTimeout(12000);
        h.setReadTimeout(15000);
        try {
            if (h.getResponseCode() != 200) throw new IOException("http " + h.getResponseCode());
            InputStream in = h.getInputStream();
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[8192];
            for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n);
            return o.toString("UTF-8");
        } finally {
            h.disconnect();
        }
    }
}
