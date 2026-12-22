package app.fios.demo;

/** Reglas de las alarmas, sin nada de Android para poder probarlas solas. */
final class AlarmRules {
    private AlarmRules() {}

    /** ¿La vela tocó el precio? d: "up" (sube a) o "dn" (baja a). Solo cuentan velas que empiezan después de ck. */
    static boolean hit(String d, double price, long ck, long time, double high, double low) {
        if (time < ck || !(price > 0)) return false;
        return "up".equals(d) ? high >= price : low > 0 && low <= price;
    }

    /** Segundos por vela según cuánto tiempo hay que revisar (máximo 1000 velas por consulta). */
    static int step(boolean crypto, long gap) {
        if (crypto) return gap < 950 * 60 ? 60 : gap < 950 * 900 ? 900 : 14400;
        return gap < 950 * 300 ? 300 : 3600;
    }

    static String interval(boolean crypto, int step) {
        if (crypto) return step == 60 ? "1m" : step == 900 ? "15m" : "4h";
        return step == 300 ? "5min" : "1h";
    }

    /** Divisas, oro y acciones pasan por el plan gratis de Twelve Data: se revisan como mucho cada 25 minutos. */
    static boolean due(boolean crypto, long now, long lastRun) {
        return now - lastRun >= (crypto ? 60 : 25 * 60);
    }
}
