package us.ninosh.sleepwheel;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/** "If I go to bed now" card: wake-up times for 5 and 6 cycles. */
public final class SleepWidget extends AppWidgetProvider {
    private static final String ACTION_TICK = "us.ninosh.sleepwheel.TICK";
    private static final long STEP_MS = 5 * 60_000L;
    private static final DateTimeFormatter HM = DateTimeFormatter.ofPattern("HH:mm");

    private static final int[] CYCLES = {5, 6};
    private static final int[] ROW_N = {R.id.r1_n, R.id.r2_n};
    private static final int[] ROW_TIME = {R.id.r1_time, R.id.r2_time};
    private static final int[] ROW_NEXT = {R.id.r1_next, R.id.r2_next};
    private static final int[] ROW_DUR = {R.id.r1_dur, R.id.r2_dur};
    private static final int[] ROW_ALARM = {R.id.r1_alarm, R.id.r2_alarm};

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        render(ctx, mgr, ids);
        scheduleNext(ctx);
    }

    @Override
    public void onReceive(Context ctx, Intent intent) {
        if (ACTION_TICK.equals(intent.getAction())) refresh(ctx);
        else super.onReceive(ctx, intent);
    }

    @Override
    public void onDisabled(Context ctx) {
        alarms(ctx).cancel(tickIntent(ctx));
    }

    /** Re-renders every placed widget, e.g. after the latency setting changed. */
    static void refresh(Context ctx) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, SleepWidget.class));
        if (ids.length == 0) return;
        render(ctx, mgr, ids);
        scheduleNext(ctx);
    }

    private static void render(Context ctx, AppWidgetManager mgr, int[] ids) {
        LocalDateTime now = LocalDateTime.now();
        int latency = WheelCore.latency(ctx);

        RemoteViews views = new RemoteViews(ctx.getPackageName(), R.layout.widget);
        views.setTextViewText(R.id.title, ctx.getString(R.string.widget_title, now.format(HM)));
        for (int i = 0; i < CYCLES.length; i++) {
            LocalDateTime wake = WheelCore.wake(now, latency, CYCLES[i]);
            String next = wake.toLocalDate().isAfter(now.toLocalDate()) ? "+1" : "";
            views.setTextViewText(ROW_N[i], "x" + CYCLES[i]);
            views.setTextViewText(ROW_TIME[i], wake.format(HM));
            views.setTextViewText(ROW_NEXT[i], next);
            views.setTextViewText(ROW_DUR[i], WheelCore.duration(CYCLES[i] * WheelCore.CYCLE_MIN));
            views.setOnClickPendingIntent(ROW_ALARM[i], PendingIntent.getActivity(ctx, 10 + i,
                    WheelCore.alarmIntent(wake.getHour(), wake.getMinute()),
                    PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
        }

        PendingIntent open = PendingIntent.getActivity(ctx, 0, new Intent(ctx, MainActivity.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        views.setOnClickPendingIntent(R.id.root, open);

        for (int id : ids) mgr.updateAppWidget(id, views);
    }

    /** Inexact alarm: no exact-alarm permission, and a few minutes of drift is fine for a bedtime hint. */
    private static void scheduleNext(Context ctx) {
        long next = (System.currentTimeMillis() / STEP_MS + 1) * STEP_MS;
        alarms(ctx).setAndAllowWhileIdle(AlarmManager.RTC, next, tickIntent(ctx));
    }

    private static PendingIntent tickIntent(Context ctx) {
        Intent intent = new Intent(ctx, SleepWidget.class).setAction(ACTION_TICK);
        return PendingIntent.getBroadcast(ctx, 0, intent,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private static AlarmManager alarms(Context ctx) {
        return ctx.getSystemService(AlarmManager.class);
    }
}
