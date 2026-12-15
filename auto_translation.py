"""Read prebuilt public translations; no translation engine runs on Render.

GitHub Actions builds this website's translated editorial assets with the
open-source LibreTranslate engine. No visitor data enters the translation task.
"""
import json
import os
from pathlib import Path
import threading
import requests
from flask import current_app, g, has_request_context
from flask_babel import force_locale, gettext as babel_gettext, ngettext as babel_ngettext
from translation_terms import is_fixed
from translation_codec import TARGETS, cache_key, validate_translation, glossary_version

TRANSLATIONS_URL = 'https://raw.githubusercontent.com/kaueramone/himdub-festival/site-translations/translations.json'
MAX_TRANSLATIONS_BYTES = 4000000


def cached_text(source, language):
    state = current_app.extensions['public_translations']['values']
    if has_request_context():
        state = g.setdefault('_translation_snapshot', state)
    return state.get(cache_key(source, language))


def _translate_public(source, language=None, *, legacy=''):
    from i18n import current_lang
    source = source or ''
    language = language or current_lang()
    if not source or language == 'pt' or is_fixed(source):
        return source
    if language not in TARGETS:
        language = 'en'
    # Keep reviewed interface wording. Machine translation of isolated buttons
    # can be ambiguous; editable content still translates by its current source.
    with force_locale(language):
        translated = babel_gettext(source)
    if translated != source:
        return translated
    translated = cached_text(source, language)
    if translated:
        return translated
    if legacy:
        return legacy
    if language != 'en':
        translated = cached_text(source, 'en')
        if translated:
            return translated
        with force_locale('en'):
            return babel_gettext(source)
    return source


def translate_public(source, language=None, *, legacy=''):
    from support_contact import public_contact_text
    return public_contact_text(_translate_public(source, language, legacy=legacy))


def gettext(source, **variables):
    # Interpolate locally: names, email addresses and private URLs never enter
    # the public translation asset or the translation engine.
    text = translate_public(source)
    return text % variables if variables else text


def public_sources():
    """Explicit allowlist of public editorial sources, not rendered HTML."""
    from babel.messages.pofile import read_po
    from models import NativeContent, PageBlock, Product, GalleryAlbum, SitePage
    from content_catalog import DEFAULT_CONTENT
    from ambassadors import AMBASSADORS_SLUG, translation_sources as ambassador_sources
    from legal_content import LEGAL_DEFAULT_CONTENT, LEGAL_PAGES, legal_text_lines
    from native_content import page_items
    from support_contact import public_contact_text
    path = Path(current_app.root_path) / 'translations/en/LC_MESSAGES/messages.po'
    with path.open('rb') as stream:
        catalogue = read_po(stream)
    sources = {entry.id for entry in catalogue if isinstance(entry.id, str)}
    sources.update(ambassador_sources())
    sources.update(('Momentos junto ao rio. Escolhe um álbum e volta a viver o festival.',
                    'Todos os álbuns', 'As memórias da próxima edição chegam em breve.',
                    'Fotografia ampliada', 'Fechar fotografia', 'Fotografia anterior',
                    'Fotografia seguinte'))
    originals = {item['key']: dict(item) for items in DEFAULT_CONTENT.values() for item in items}
    for row in NativeContent.query.filter(NativeContent.page_key.notin_(LEGAL_PAGES)).all():
        originals.setdefault(row.key, {}).update(json.loads(row.payload))
    for item in originals.values():
        if item.get('published', True):
            sources.update(item.get(field, '') for field in ('title', 'text', 'link_label'))
    for page in LEGAL_DEFAULT_CONTENT:
        for item in page_items(page, admin=True):
            if item.get('published'):
                sources.add(public_contact_text(item.get('title')))
                sources.update(legal_text_lines(public_contact_text(item.get('text'))))
    for block in PageBlock.query.filter_by(published=True):
        sources.update((block.title, block.text, block.link_label))
    for page in SitePage.query.filter_by(published=True).filter(SitePage.slug != AMBASSADORS_SLUG):
        sources.update((page.title, page.body, page.nav_label, page.link_label if page.link_url else ''))
        for card in page.cards:
            sources.update((card['title'], card['text'], card.get('image_alt', '')))
    for product in Product.query.filter_by(is_active=True):
        sources.update((product.name, product.short_description, product.description))
    for album in GalleryAlbum.query.filter_by(published=True,deleted_at=None):
        sources.update((album.title, album.description))
        sources.update(photo.caption for photo in album.photos)
    from highlights import highlight_settings
    highlight = highlight_settings()
    if highlight['enabled']:
        sources.update((highlight['title'], highlight['text']))
    from lineup import lineup_data
    lineup = lineup_data()
    for artist in lineup['lineup_artists']:
        sources.add(artist.biography)
    for phase in lineup['lineup_phases']:
        sources.update((phase.title,phase.description))
    for stage in lineup['lineup_stages']:
        sources.add(stage.description)
    return sorted(text for text in sources if text and not is_fixed(text))


def translation_values(document):
    if document.get('version') != 1 or document.get('glossary') != glossary_version():
        raise ValueError('Translation glossary mismatch')
    values = {}
    for entry in document['entries']:
        source = entry['source']
        if not isinstance(source, str) or len(source) > 20000:
            raise ValueError('Invalid translation source')
        for language, text in entry['translations'].items():
            if language not in TARGETS:
                raise ValueError('Invalid translation language')
            validate_translation(source, text)
            values[cache_key(source, language)] = text
    return values


def load_translations(app, document, *, origin='automatic'):
    """Keep the bundled legal translations ahead of generated suggestions."""
    state = app.extensions['public_translations']
    values = translation_values(document)
    state['values'] = {**values, **state.get('legal', {})}
    state['origin'] = origin
    return len(values)


def refresh_translations(app):
    with requests.get(TRANSLATIONS_URL, timeout=(3, 15), stream=True,
                      allow_redirects=False) as response:
        response.raise_for_status()
        chunks, size = [], 0
        for chunk in response.iter_content(65536):
            size += len(chunk)
            if size > MAX_TRANSLATIONS_BYTES:
                raise ValueError('Translation asset too large')
            chunks.append(chunk)
    document = json.loads(b''.join(chunks))
    return load_translations(app, document)


def init_translations(app):
    translation_dir = Path(app.root_path) / 'translations'
    legal = translation_dir / 'legal.json'
    legal_values = translation_values(json.loads(legal.read_text(encoding='utf-8'))) if legal.is_file() else {}
    app.extensions['public_translations'] = {'values': legal_values, 'legal': legal_values}
    bundled = translation_dir / 'generated.json'
    if bundled.is_file():
        load_translations(app, json.loads(bundled.read_text(encoding='utf-8')), origin='bundled')
    app.jinja_env.install_gettext_callables(gettext, babel_ngettext, newstyle=True)
    app.jinja_env.globals['translate_public'] = translate_public

    @app.get('/i18n/sources.json')
    def translation_sources():
        # Drafts, users, orders, tokens, buyer emails and admin forms excluded.
        return {'version': 1, 'glossary': glossary_version(), 'sources': public_sources()}, 200, {
            'Cache-Control': 'public, max-age=60', 'X-Robots-Tag': 'noindex'}

    @app.get('/i18n/status.json')
    def translation_status():
        state = app.extensions['public_translations']
        return {'ready': bool(state['values']), 'count': len(state['values']),
                'origin': state.get('origin', 'pending'), 'glossary': glossary_version()}, 200, {
                    'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex'}

    @app.cli.command('translations-refresh')
    def refresh():
        """Fetch and validate this website's generated language assets."""
        import click
        click.echo(f'{refresh_translations(app)} translations loaded.')

    # Gunicorn can preload the app in its master. Threads do not survive a
    # fork, and updates to master memory never reach request-serving workers.
    if not os.environ.get('HIMDUB_GUNICORN_WORKER_HOOKS'):
        start_translation_worker(app)


def start_translation_worker(app):
    if app.testing or not app.config.get('TRANSLATION_WORKER_ENABLED'):
        return
    state = app.extensions['public_translations']
    process_id = os.getpid()
    if state.get('worker_pid') == process_id:
        return
    state['worker_pid'] = process_id

    def consume():
        stop = threading.Event()
        while not stop.wait(5):
            try:
                with app.app_context():
                    refresh_translations(app)
            except Exception as error:
                app.logger.warning('Language assets temporarily unavailable (%s); keeping previous translations', type(error).__name__)
            if stop.wait(295):
                break
    threading.Thread(target=consume, name='public-translations', daemon=True).start()
