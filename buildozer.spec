# include plyer and jnius
requirements = python3,kivy,plyer,pyjnius

# include the android java sources
android.add_src = android-src

# include xml resources (Buildozer will include files under android/ by default if placed correctly)
# ensure you copy android-src/res/xml/accessibility_service_config.xml to android/res/xml/ or android-src/res/xml
# Alternatively place your xml in android/res/xml and set android.add_src accordingly.

# optionally set package name to match Java package
package.name = applocker
package.domain = org.kivy
