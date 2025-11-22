# main.py
import os
import json
import shutil
from functools import partial
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.image import AsyncImage
from kivy.uix.popup import Popup
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.storage.jsonstore import JsonStore

# Android check + jnius activity binding
ANDROID = False
try:
    import android
    from jnius import autoclass
    from android import activity
    ANDROID = True
except Exception:
    ANDROID = False

# Files and storage
IMAGES_DIR = "images"
Path(IMAGES_DIR).mkdir(exist_ok=True)

USERS_JSON = "users.json"
APPLOCKER_STORE_JSON = "applocker_store.json"
IMAGE_PWD_JSON = "image_password.json"

store = JsonStore(USERS_JSON)
applocker_store = JsonStore(APPLOCKER_STORE_JSON)

def popup(title, msg):
    Popup(title=title, content=Label(text=str(msg)), size_hint=(0.85, 0.45)).open()

# Simple Lock Screen (called when a protected app launches)
class LockScreen(Screen):
    def __init__(self, target_pkg="", **kwargs):
        super().__init__(**kwargs)
        self.target_pkg = target_pkg
        box = BoxLayout(orientation="vertical", padding=20, spacing=12)
        box.add_widget(Label(text=f"App locked: {self.target_pkg}", font_size=20))
        box.add_widget(Label(text="Enter your app password (or verify image password)", font_size=16))
        btn_img = Button(text="Verify Image Password", size_hint_y=None, height=48)
        btn_img.bind(on_release=self.go_verify)
        box.add_widget(btn_img)
        btn_close = Button(text="Close", size_hint_y=None, height=48)
        btn_close.bind(on_release=self.close_lock)
        box.add_widget(btn_close)
        self.add_widget(box)

    def go_verify(self, *a):
        self.manager.current = "verify"

    def close_lock(self, *a):
        # simply go back to main (or minimize)
        self.manager.current = "main"

# (Re-use your existing Upload/Set/Verify screens — simplified versions included here)
# For brevity, the file below uses simplified versions of the screens you already had.
# ... (You can paste your current UploadImagesScreen, SetImagePasswordScreen, VerifyImagePasswordScreen here)
# For this response we keep minimal main screens demonstrating intent handling.

class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        box = BoxLayout(orientation="vertical", padding=12, spacing=10)
        box.add_widget(Label(text="AppLocker (Android)", font_size=24))
        box.add_widget(Label(text="This app will be brought to foreground by AccessibilityService when protected apps open.", font_size=14))
        btn_manage = Button(text="Manage Protected Apps", size_hint_y=None, height=48)
        btn_manage.bind(on_release=self.manage_apps)
        box.add_widget(btn_manage)
        self.add_widget(box)

    def manage_apps(self, *a):
        # simple flow to add one protected package for demo (replace with your proper UI)
        def save_pkg(inst):
            pkg = text.text.strip()
            if not pkg:
                popup("Error", "Enter package name")
                return
            pkgs = applocker_store.get('protected').get('pkgs', []) if applocker_store.exists('protected') else []
            if pkg not in pkgs:
                pkgs.append(pkg)
                applocker_store.put('protected', pkgs=pkgs)
            popup("Saved", f"{pkg} added")
            self.manager.current = "main"
        from kivy.uix.popup import Popup
        from kivy.uix.textinput import TextInput
        layout = BoxLayout(orientation="vertical", padding=10, spacing=8)
        layout.add_widget(Label(text="Enter package to protect (ex: com.instagram.android)"))
        text = TextInput(hint_text="com.instagram.android", size_hint_y=None, height=40)
        layout.add_widget(text)
        btn = Button(text="Save", size_hint_y=None, height=44)
        btn.bind(on_release=save_pkg)
        layout.add_widget(btn)
        btn2 = Button(text="Cancel", size_hint_y=None, height=44)
        btn2.bind(on_release=lambda x: popup_inst.dismiss())
        layout.add_widget(btn2)
        popup_inst = Popup(title="Add Protected App", content=layout, size_hint=(0.9, 0.6))
        popup_inst.open()

# Minimal Login/Register screens not explicitly shown — use your existing app screens
class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        box = BoxLayout(orientation="vertical", padding=20)
        box.add_widget(Label(text="(Login screen placeholder)"))
        self.add_widget(box)

# A small function to check if package is protected
def is_protected(pkg):
    if not applocker_store.exists('protected'):
        return False
    pkgs = applocker_store.get('protected').get('pkgs', [])
    return pkg in pkgs

# Build the screen manager and wiring for intents
class AppLockerApp(App):
    def build(self):
        self.sm = ScreenManager()
        # add your real Login/Register/Main/Upload/Set/Verify screens here
        self.sm.add_widget(LoginScreen(name="login"))
        self.sm.add_widget(MainScreen(name="main"))
        # Lock screen - single instance; will set .target_pkg when invoked
        self.lock_screen = LockScreen(name="lock")
        self.sm.add_widget(self.lock_screen)
        # placeholder verify screen - you should use your app's verify screen
        verify = Screen(name="verify")
        verify.add_widget(Label(text="(Image verify placeholder)"))
        self.sm.add_widget(verify)
        # default
        self.sm.current = "login"
        # Android intent wiring
        if ANDROID:
            # bind to receive new intents while app runs
            activity.bind(on_new_intent=self.on_new_intent)
            # check initial intent on start after UI built
            Clock.schedule_once(lambda dt: self.check_initial_intent(), 0.5)
        return self.sm

    def check_initial_intent(self):
        if not ANDROID:
            return
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Intent = autoclass('android.content.Intent')
        String = autoclass('java.lang.String')
        intent = PythonActivity.mActivity.getIntent()
        if intent and intent.hasExtra(String('target_package')):
            pkg = intent.getStringExtra(String('target_package'))
            self.handle_foreground_app(pkg)

    def on_new_intent(self, activity, intent):
        # called when activity receives a new intent while running
        if not ANDROID:
            return
        try:
            String = autoclass('java.lang.String')
            if intent and intent.hasExtra(String('target_package')):
                pkg = intent.getStringExtra(String('target_package'))
                self.handle_foreground_app(pkg)
        except Exception as e:
            print("on_new_intent error:", e)

    def handle_foreground_app(self, pkg):
        # This is the main decision point: decide if to show lock screen
        if not pkg:
            return
        # if the opened package is protected -> show lock screen
        if is_protected(pkg):
            # set lock screen package attribute and present it
            self.lock_screen.target_pkg = pkg
            self.sm.current = "lock"
        else:
            # optionally, you can ignore or log
            print("foreground package not protected:", pkg)

if __name__ == '__main__':
    # For jnius/class access
    if ANDROID:
        from jnius import autoclass
    AppLockerApp().run()
