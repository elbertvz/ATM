# ==========================================================================================
# File Name    : src/utils/i18n.py
# Project      : Audio-to-Minutes
# Module       : Internationalization Manager (canonical location)
# ==========================================================================================

import yaml
import os
from flask import session


class I18nManager:
    def __init__(self, app=None):
        self.translations = {}
        self.default_locale = 'en'
        self.supported_locales = ['en', 'es']
        if app:
            self.init_app(app)

    def init_app(self, app):
        self.load_translations(app.root_path)
        app.context_processor(self.inject_i18n)

    def load_translations(self, root_path):
        locales_dir = os.path.join(root_path, 'locales')
        for locale in self.supported_locales:
            file_path = os.path.join(locales_dir, f'{locale}.yaml')
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.translations[locale] = yaml.safe_load(f)

    def get_locale(self):
        if 'locale' in session:
            return session['locale']
        return self.default_locale

    def t(self, key, *args, **kwargs):
        """Translate a key using the current session locale."""
        locale = self.get_locale()
        text = self.translations.get(locale, {}).get(key, key)
        if text == key and locale != self.default_locale:
            text = self.translations.get(self.default_locale, {}).get(key, key)
        try:
            if kwargs:
                return text.format(**kwargs)
            if args:
                return text.format(*args)
            return text
        except Exception:
            return text

    def t_raw(self, key, locale, *args, **kwargs):
        """Translate a key for a specific locale (for background threads)."""
        text = self.translations.get(locale, {}).get(key, key)
        try:
            if kwargs:
                return text.format(**kwargs)
            if args:
                return text.format(*args)
            return text
        except Exception:
            return text

    def inject_i18n(self):
        return dict(t=self.t, current_locale=self.get_locale())


i18n = I18nManager()
