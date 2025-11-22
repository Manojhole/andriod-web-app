package org.kivy.applocker;

import android.accessibilityservice.AccessibilityService;
import android.content.Intent;
import android.view.accessibility.AccessibilityEvent;
import android.util.Log;

public class MyAccessibilityService extends AccessibilityService {
    private static final String TAG = "MyAccessibilityService";
    private String lastPackage = "";

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null) return;

        final int eventType = event.getEventType();
        // we listen to window state changes (activity switches)
        if (eventType == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED ||
            eventType == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED) {

            CharSequence p = event.getPackageName();
            if (p == null) return;

            final String packageName = p.toString();

            // avoid reacting to our own package or repeated events
            String myPackage = getApplication().getPackageName();
            if (packageName.equals(myPackage)) {
                lastPackage = packageName;
                return;
            }

            if (packageName.equals(lastPackage)) {
                return;
            }
            lastPackage = packageName;

            try {
                // build an intent to start PythonActivity (Kivy app) with package info
                Intent i = new Intent(getApplicationContext(), org.kivy.android.PythonActivity.class);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
                i.putExtra("target_package", packageName);
                // optional: include a short description
                i.putExtra("source", "MyAccessibilityService");
                startActivity(i);
            } catch (Exception ex) {
                Log.e(TAG, "Failed to start PythonActivity: " + ex.getMessage());
            }
        }
    }

    @Override
    public void onInterrupt() {
        // required override
    }
}
