package ir.yalda.app;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.view.View;
import android.graphics.Color;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;

public class MainActivity extends Activity {
  private WebView web;
  public final class YaldaBridge {
    @JavascriptInterface
    public String getHafezData() {
      try (InputStream in = getAssets().open("hafez.json");
           ByteArrayOutputStream out = new ByteArrayOutputStream()) {
        byte[] buffer = new byte[8192];
        int n;
        while ((n = in.read(buffer)) != -1) out.write(buffer, 0, n);
        return out.toString("UTF-8");
      } catch (Exception e) {
        return "{\"poems\":[],\"error\":\"Hafez data unavailable\"}";
      }
    }
  }
  public final class YaldaBridgeExtra {
    @JavascriptInterface
    public String getChelsoroData() {
      try (InputStream in = getAssets().open("chelsoro.json"); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
        byte[] buffer = new byte[8192]; int n;
        while ((n = in.read(buffer)) != -1) out.write(buffer, 0, n);
        return out.toString("UTF-8");
      } catch (Exception e) { return "{\\\"poems\\\":[],\\\"error\\\":\\\"Chelsoro data unavailable\\\"}"; }
    }
  }
  @Override public void onCreate(Bundle state) {
    super.onCreate(state);
    getWindow().setStatusBarColor(Color.rgb(35,8,20));
    getWindow().setNavigationBarColor(Color.rgb(35,8,20));
    web = new WebView(this);
    web.setBackgroundColor(Color.rgb(35,8,20));
    web.getSettings().setJavaScriptEnabled(true);
    web.getSettings().setDomStorageEnabled(true);
    web.getSettings().setAllowFileAccess(true);
    web.addJavascriptInterface(new YaldaBridge(), "YaldaBridge");
    web.addJavascriptInterface(new YaldaBridgeExtra(), "YaldaBridgeExtra");
    web.setWebViewClient(new WebViewClient());
    web.setWebChromeClient(new WebChromeClient());
    setContentView(web);
    web.loadUrl("file:///android_asset/index.html");
  }
  @Override public void onBackPressed() {
    if (web != null && web.canGoBack()) web.goBack(); else super.onBackPressed();
  }
}
