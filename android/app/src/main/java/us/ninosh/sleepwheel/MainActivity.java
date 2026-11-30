package us.ninosh.sleepwheel;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.window.OnBackInvokedDispatcher;

/** Thin shell around the hosted web app; the widget is the native part. */
public final class MainActivity extends Activity {
    private static final String HOST = "sleep.ninosh.us";
    private static final String HOME = "https://" + HOST + "/";
    private static final int BACKGROUND = 0xFF150D22;

    private WebView web;

    @Override
    @SuppressLint("SetJavaScriptEnabled") // the app is only a shell for our own site; navigation is host-checked below
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        web = new WebView(this);
        web.setBackgroundColor(BACKGROUND);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true); // settings live in localStorage
        web.addJavascriptInterface(new Bridge(getApplicationContext()), "SleepWheelNative");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                if (HOST.equals(request.getUrl().getHost())) return false;
                // Keep the JS bridge on our own origin: everything else opens in the browser.
                startActivity(new Intent(Intent.ACTION_VIEW, request.getUrl()));
                return true;
            }
        });

        // Targeting API 35+ draws edge to edge, so keep the page clear of the system bars.
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(BACKGROUND);
        root.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            int top;
            int bottom;
            int left;
            int right;
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets bars = insets.getInsets(
                        android.view.WindowInsets.Type.systemBars() | android.view.WindowInsets.Type.ime());
                top = bars.top;
                bottom = bars.bottom;
                left = bars.left;
                right = bars.right;
            } else {
                top = insets.getSystemWindowInsetTop();
                bottom = insets.getSystemWindowInsetBottom();
                left = insets.getSystemWindowInsetLeft();
                right = insets.getSystemWindowInsetRight();
            }
            v.setPadding(left, top, right, bottom);
            return insets;
        });
        setContentView(root);

        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::goBackOrFinish);
        }

        if (state != null) web.restoreState(state);
        else web.loadUrl(HOME);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    // Before API 33 the system calls this; from 33 the registered callback above handles back.
    @Override
    @SuppressWarnings("deprecation")
    @SuppressLint("GestureBackNavigation") // API 33+ goes through the registered callback instead
    public void onBackPressed() {
        goBackOrFinish();
    }

    private void goBackOrFinish() {
        if (web.canGoBack()) web.goBack();
        else finish();
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }

    /** Called from the page: the widget cannot read the web app's localStorage. */
    private static final class Bridge {
        private final Context ctx;

        Bridge(Context ctx) {
            this.ctx = ctx;
        }

        @JavascriptInterface
        public void setLatency(int minutes) {
            WheelCore.saveLatency(ctx, minutes);
            SleepWidget.refresh(ctx);
        }

        /** Opens the clock app with a new alarm filled in; the clock shows it, so the user sees it was set. */
        @JavascriptInterface
        public void setAlarm(int hour, int minute) {
            if (hour < 0 || hour > 23 || minute < 0 || minute > 59) return;
            new Handler(Looper.getMainLooper()).post(() -> {
                try {
                    ctx.startActivity(WheelCore.alarmIntent(hour, minute));
                } catch (ActivityNotFoundException e) {
                    Toast.makeText(ctx, R.string.no_clock_app, Toast.LENGTH_LONG).show();
                }
            });
        }
    }
}
