package app.fios.demo;

import android.Manifest;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;
import android.util.Log;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;
import org.json.JSONException;

/** Puente entre las alarmas de la app (trading.js) y el revisor en segundo plano. */
@CapacitorPlugin(name = "FiosAlarm", permissions = @Permission(alias = "avisos", strings = { Manifest.permission.POST_NOTIFICATIONS }))
public class FiosAlarmPlugin extends Plugin {
    static volatile boolean active;

    @Override
    protected void handleOnResume() {
        active = true;
    }

    @Override
    protected void handleOnPause() {
        active = false;
    }

    @Override
    protected void handleOnDestroy() {
        active = false;
    }

    @PluginMethod
    public void sync(PluginCall call) {
        try {
            AlarmStore.sync(getContext(), call.getArray("al", new JSArray()), call.getString("url", ""), call.getString("fid", ""), call.getString("title", "Fi.OS"));
            call.resolve();
        } catch (JSONException | RuntimeException e) { /* un fallo aquí nunca debe cerrar la app */
            Log.w("FiosAlarm", "sync: " + e);
            call.reject("alarmas");
        }
    }

    @PluginMethod
    public void fired(PluginCall call) {
        call.resolve(new JSObject().put("l", AlarmStore.drain(getContext())));
    }

    @PluginMethod
    public void permiso(PluginCall call) {
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("avisos") != PermissionState.GRANTED) requestPermissionForAlias("avisos", call, "listo");
        else listo(call);
    }

    @PermissionCallback
    private void listo(PluginCall call) {
        NotificationManager nm = (NotificationManager) getContext().getSystemService(Context.NOTIFICATION_SERVICE);
        call.resolve(new JSObject().put("ok", nm.areNotificationsEnabled()));
    }
}
