import yaml
import os
from flask import session, g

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
        # Check if explicitly set in session
        if 'locale' in session:
            return session['locale']
        # Fallback to default
        return self.default_locale

    def t(self, key, **kwargs):
        """
        Translates a key based on the current session locale.
        Supports formatting like "Hello {}" -> t('hello', 'World')
        """
        locale = self.get_locale()
        # Navigate nested keys if necessary, though our YAML is flat currently
        text = self.translations.get(locale, {}).get(key, key)
        
        # If the key is not found in the target locale, try default locale
        if text == key and locale != self.default_locale:
             text = self.translations.get(self.default_locale, {}).get(key, key)

        try:
            if kwargs:
                return text.format(**kwargs)
            return text.format(*kwargs.values()) if not kwargs else text
        except Exception:
            return text

    def t_raw(self, key, locale, **kwargs):
        """
        Translates a key for a specific locale (used for background threads).
        """
        text = self.translations.get(locale, {}).get(key, key)
        try:
            if kwargs:
                return text.format(**kwargs)
            return text.format(*kwargs.values()) if not kwargs else text
        except Exception:
            return text

    def inject_i18n(self):
        return dict(t=self.t, current_locale=self.get_locale())

i18n = I18nManager()
