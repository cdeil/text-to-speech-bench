package dev.ttsbench.probe;

import android.app.Activity;
import android.media.AudioFormat;
import android.os.Bundle;
import android.os.Handler;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.webkit.WebView;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

public final class AndroidProbe extends Activity {
  private TextToSpeech tts;
  private final Handler handler = new Handler(android.os.Looper.getMainLooper());
  private final JSONArray rows = new JSONArray();
  private final List<JSONObject> prompts = new ArrayList<>();
  private final String[] tags = {"en-GB", "de-DE", "fr-FR", "es-ES"};
  private int index;
  private JSONObject row;
  private String active = "";
  private long start, first, bytes;
  private int channels, rate, bytesPerSample;
  private boolean signal;
  private File output;
  private final Runnable timeout = () -> finishRow("timeout");

  @Override
  public void onCreate(Bundle ignored) {
    super.onCreate(ignored);
    if ("web".equals(getIntent().getStringExtra("mode"))) {
      WebView view = new WebView(this);
      setContentView(view);
      view.getSettings().setJavaScriptEnabled(true);
      view.getSettings().setDomStorageEnabled(true);
      view.loadUrl("http://127.0.0.1:5391/probe?device=android-webview");
      return;
    }
    try (java.io.InputStream in = getAssets().open("corpus.json");
        java.util.Scanner scanner = new java.util.Scanner(in, "UTF-8").useDelimiter("\\A")) {
      JSONArray corpus = new JSONArray(scanner.next());
      for (int i = 0; i < corpus.length(); i++) {
        JSONObject prompt = corpus.getJSONObject(i);
        if ("radius".equals(prompt.getString("id")) || "shadow".equals(prompt.getString("id")))
          prompts.add(prompt);
      }
    } catch (Exception error) {
      throw new RuntimeException(error);
    }
    tts = new TextToSpeech(this, status -> handler.post(() -> {
      if (status != TextToSpeech.SUCCESS) {
        row = new JSONObject();
        put("status", "init-error");
        rows.put(row);
        save();
        return;
      }
      tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
        @Override
        public void onStart(String id) {}
        @Override
        public void onDone(String id) {
          handler.post(() -> {
            if (active.equals(id))
              finishRow(signal && bytes > 0 ? "ok" : "no-nonzero-audio");
          });
        }
        @Override
        public void onError(String id) {
          handler.post(() -> {
            if (active.equals(id))
              finishRow("engine-error");
          });
        }
        @Override
        public void onBeginSynthesis(String id, int sampleRate, int encoding, int channelCount) {
          handler.post(() -> {
            if (active.equals(id)) {
              rate = sampleRate;
              channels = channelCount;
              bytesPerSample = encoding == AudioFormat.ENCODING_PCM_16BIT ? 2
                  : encoding == AudioFormat.ENCODING_PCM_8BIT             ? 1
                  : encoding == AudioFormat.ENCODING_PCM_FLOAT            ? 4
                                                                          : 0;
            }
          });
        }
        @Override
        public void onAudioAvailable(String id, byte[] chunk) {
          long when = SystemClock.elapsedRealtime();
          handler.post(() -> {
            if (active.equals(id) && chunk.length > 0) {
              if (first == 0)
                first = when;
              bytes += chunk.length;
              if (!signal)
                for (byte value : chunk) {
                  if (value != 0) {
                    signal = true;
                    break;
                  }
                }
            }
          });
        }
      });
      next();
    }));
  }
  private void put(String key, Object value) {
    try {
      row.put(key, value);
    } catch (Exception error) {
      throw new RuntimeException(error);
    }
  }
  private void save() {
    try (FileOutputStream out = openFileOutput("native.json", MODE_PRIVATE)) {
      out.write(rows.toString().getBytes(StandardCharsets.UTF_8));
    } catch (Exception error) {
      throw new RuntimeException(error);
    }
  }
  private void next() {
    if (index >= tags.length * prompts.size()) {
      tts.shutdown();
      return;
    }
    try {
      Locale locale = Locale.forLanguageTag(tags[index % tags.length]);
      JSONObject prompt = prompts.get(index / tags.length);
      String language = locale.getLanguage(),
             text = prompt.getJSONObject("text").getString(language);
      row = new JSONObject();
      put("prompt", prompt.getString("id"));
      put("lang", language);
      put("engine", tts.getDefaultEngine());
      Set<Voice> voices = tts.getVoices();
      List<Voice> matches = new ArrayList<>();
      for (Voice v : voices) {
        if (v.getLocale().getLanguage().equals(language) && !v.isNetworkConnectionRequired()
            && !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED))
          matches.add(v);
      }
      put("installedLocalVoices", matches.size());
      first = bytes = 0;
      rate = channels = bytesPerSample = 0;
      signal = false;
      start = SystemClock.elapsedRealtime();
      if (matches.isEmpty()) {
        finishRow("no-installed-local-voice");
        return;
      }
      matches.sort(Comparator.<Voice, Boolean>comparing(v -> !v.getLocale().equals(locale))
              .thenComparing(Comparator.comparingInt(Voice::getQuality).reversed())
              .thenComparing(Voice::getName));
      Voice voice = matches.get(0);
      put("voice", voice.getName());
      put("voiceLocale", voice.getLocale().toLanguageTag());
      if (tts.setVoice(voice) != TextToSpeech.SUCCESS) {
        finishRow("set-voice-error");
        return;
      }
      active = "utterance-" + index;
      output = new File(getCacheDir(), active + ".wav");
      start = SystemClock.elapsedRealtime();
      if (tts.synthesizeToFile(text, new Bundle(), output, active) != TextToSpeech.SUCCESS) {
        finishRow("queue-error");
        return;
      }
      handler.postDelayed(timeout, 15000);
    } catch (Exception error) {
      throw new RuntimeException(error);
    }
  }
  private void finishRow(String status) {
    handler.removeCallbacks(timeout);
    active = "";
    put("status", status);
    if (bytes > 0) {
      put("firstBufferSeconds", (first - start) / 1000.0);
      put("totalSeconds", (SystemClock.elapsedRealtime() - start) / 1000.0);
      put("pcmBytes", bytes);
      put("sampleRate", rate);
      if (rate * channels * bytesPerSample > 0)
        put("duration", (double) bytes / (rate * channels * bytesPerSample));
    }
    rows.put(row);
    save();
    if (output != null) {
      output.delete();
      output = null;
    }
    index++;
    handler.post(this::next);
  }
}
