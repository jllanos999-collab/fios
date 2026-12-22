package app.fios.demo;

import android.app.job.JobInfo;
import android.app.job.JobScheduler;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Copia de las alarmas activas en el teléfono, para revisarlas con la app cerrada. */
final class AlarmStore {
    static final int JOB = 7101;
    static final Object LOCK = new Object();

    private AlarmStore() {}

    static SharedPreferences sp(Context c) {
        return c.getSharedPreferences("fios_alarm", Context.MODE_PRIVATE);
    }

    static JSONArray list(Context c, String key) {
        try {
            return new JSONArray(sp(c).getString(key, "[]"));
        } catch (JSONException e) {
            return new JSONArray();
        }
    }

    /** Recibe la lista de la app. No revive las que ya sonaron ni retrocede lo ya revisado. */
    static void sync(Context c, JSONArray in, String url, String fid, String title) throws JSONException {
        synchronized (LOCK) {
            Set<Integer> done = new HashSet<>();
            JSONArray f = list(c, "fired"), old = list(c, "al"), out = new JSONArray();
            for (int i = 0; i < f.length(); i++) done.add(f.getJSONObject(i).getInt("id"));
            Map<Integer, Long> ck = new HashMap<>();
            for (int i = 0; i < old.length(); i++) ck.put(old.getJSONObject(i).getInt("id"), old.getJSONObject(i).getLong("ck"));
            for (int i = 0; i < in.length(); i++) {
                JSONObject a = in.getJSONObject(i);
                int id = a.getInt("id");
                if (done.contains(id)) continue;
                Long k = ck.get(id);
                if (k != null && k > a.getLong("ck")) a.put("ck", k);
                out.put(a);
            }
            sp(c).edit().putString("al", out.toString()).putString("url", url).putString("fid", fid).putString("title", title).apply();
            schedule(c, out.length() > 0);
        }
    }

    static JSONArray drain(Context c) {
        synchronized (LOCK) {
            JSONArray f = list(c, "fired");
            sp(c).edit().remove("fired").apply();
            return f;
        }
    }

    static void schedule(Context c, boolean on) {
        JobScheduler js = (JobScheduler) c.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        if (js == null) return;
        if (!on) {
            js.cancel(JOB);
            return;
        }
        if (js.getPendingJob(JOB) != null) return;
        js.schedule(new JobInfo.Builder(JOB, new ComponentName(c, AlarmJob.class))
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
            .setPeriodic(15 * 60 * 1000L)
            .setPersisted(true)
            .build());
    }
}
