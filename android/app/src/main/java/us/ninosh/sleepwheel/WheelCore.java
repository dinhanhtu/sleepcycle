package us.ninosh.sleepwheel;

import android.content.Context;
import android.content.SharedPreferences;

import java.time.LocalDateTime;
import java.util.Locale;

/** Same arithmetic as web/core.js and sleepcycle/core.py: wake = bed + latency + 90 * n minutes. */
final class WheelCore {
    static final int CYCLE_MIN = 90;
    static final int DEFAULT_LATENCY = 15;
    private static final String PREFS = "wheel";
    private static final String KEY_LATENCY = "latency";

    private WheelCore() {}

    static LocalDateTime wake(LocalDateTime bed, int latencyMin, int cycles) {
        return bed.plusMinutes(latencyMin + (long) cycles * CYCLE_MIN);
    }

    static int latency(Context ctx) {
        return prefs(ctx).getInt(KEY_LATENCY, DEFAULT_LATENCY);
    }

    /** Clamped like the web app, because the value arrives from page JavaScript. */
    static void saveLatency(Context ctx, int minutes) {
        prefs(ctx).edit().putInt(KEY_LATENCY, Math.max(0, Math.min(120, minutes))).apply();
    }

    /** 90 -> "1h30", like the web table. */
    static String duration(int minutes) {
        return (minutes / 60) + "h" + String.format(Locale.ROOT, "%02d", minutes % 60);
    }

    private static SharedPreferences prefs(Context ctx) {
        return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }
}
