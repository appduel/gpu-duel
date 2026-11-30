package pe.gpuduelo;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Insets;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

public final class MainActivity extends Activity {
    private static final int BACKGROUND = 0xff0b0d0f;
    private static final String PAGES_HOST = "cesarleo2906.github.io";
    private static final String ONLINE_URL = "https://cesarleo2906.github.io/gpu-duel/";
    private WebView web;
    private boolean showingOffline;
    private boolean fallbackStarted;

    @Override
    public void onCreate(Bundle savedState) {
        super.onCreate(savedState);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(BACKGROUND);
        if (Build.VERSION.SDK_INT >= 35) {
            root.setOnApplyWindowInsetsListener((view, insets) -> {
                Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return insets;
            });
        } else {
            getWindow().setStatusBarColor(BACKGROUND);
            getWindow().setNavigationBarColor(BACKGROUND);
        }

        web = new WebView(this);
        web.setBackgroundColor(BACKGROUND);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(false);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme();
                if ("https".equals(scheme) && PAGES_HOST.equalsIgnoreCase(uri.getHost())) return false;
                if ("file".equals(scheme) && uri.getPath() != null && uri.getPath().startsWith("/android_asset/")) return false;
                if ("mailto".equals(scheme) || "https".equals(scheme) || "http".equals(scheme)) {
                    openExternal(uri, "mailto".equals(scheme));
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (!request.isForMainFrame() && !isAppBase(request.getUrl())) return;
                if (!showingOffline && !fallbackStarted) loadOffline();
            }

            @Override
            public void onReceivedHttpError(WebView view, WebResourceRequest request, android.webkit.WebResourceResponse response) {
                if ((!request.isForMainFrame() && !isAppBase(request.getUrl())) || response.getStatusCode() < 400) return;
                if (!showingOffline && !fallbackStarted) loadOffline();
            }
        });
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        if (hasInternet()) loadOnline(); else loadOffline();
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0, this::handleBack);
    }

    private boolean isAppBase(Uri uri) {
        return PAGES_HOST.equalsIgnoreCase(uri.getHost()) && uri.getPath() != null && uri.getPath().endsWith("/app-base.html");
    }

    private boolean hasInternet() {
        ConnectivityManager manager = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        if (manager == null) return false;
        Network network = manager.getActiveNetwork();
        NetworkCapabilities caps = network == null ? null : manager.getNetworkCapabilities(network);
        return caps != null && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED);
    }

    private void loadOnline() {
        showingOffline = false;
        fallbackStarted = false;
        web.loadUrl(ONLINE_URL + "?refresh=" + System.currentTimeMillis());
    }

    private void loadOffline() {
        fallbackStarted = true;
        showingOffline = true;
        web.loadUrl("file:///android_asset/index.html");
    }

    private void openExternal(Uri uri, boolean email) {
        try {
            startActivity(new Intent(email ? Intent.ACTION_SENDTO : Intent.ACTION_VIEW, uri));
        } catch (ActivityNotFoundException missingHandler) {
            Toast.makeText(this, email ? "No hay una aplicación de correo disponible." : "No hay un navegador disponible.", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    public void onBackPressed() { handleBack(); }

    private void handleBack() {
        web.evaluateJavascript("typeof window.dueloBack === 'function' && window.dueloBack()", handled -> {
            if (!"true".equals(handled)) finish();
        });
    }
}
