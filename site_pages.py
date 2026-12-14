"""Structured public pages; drafts and previews are restricted to administrators."""
import re
import unicodedata
from flask import flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError
from werkzeug.exceptions import HTTPException
from extensions import db
from models import SitePage
from ambassadors import AMBASSADORS_SLUG, init_ambassadors

MAX_CARDS = 24
CARD_TITLE_LIMIT = 120
CARD_TEXT_LIMIT = 3000
CARD_ALT_LIMIT = 180


def card_image_fields(stored_cards, sources, descriptions):
    images = {str(index): card['image_url'] for index, card in enumerate(stored_cards)
              if card.get('image_url')}
    return [{'image_source': source, 'image_url': images.get(source, ''),
             'image_alt': description.strip()}
            for source, description in zip(sources, descriptions)]


def navigation_context():
    if request.blueprint not in ('main', 'shop', 'customer', 'gallery_public') and request.endpoint != 'admin.page_preview':
        return {}
    # One query per render, shared by desktop, mobile and footer; no stale menu cache.
    return {'site_navigation': SitePage.query.filter_by(published=True).filter(
        SitePage.slug != AMBASSADORS_SLUG).order_by(
        SitePage.sort_order, SitePage.id).all()}


def init_pages(admin_bp, main_bp, admin_required):
    from cms import audit, image_input, safe_url, upload_image
    init_ambassadors(main_bp)

    @main_bp.get('/pages/<slug>')
    def custom_page(slug):
        page = SitePage.query.filter_by(slug=slug, published=True).first_or_404()
        return page_response(page)

    @admin_bp.get('/pages')
    @admin_required
    def pages():
        return render_template('admin/pages.html', pages=SitePage.query.order_by(
            SitePage.sort_order, SitePage.id).all(), ambassadors_slug=AMBASSADORS_SLUG)

    @admin_bp.route('/pages/new', methods=['GET', 'POST'])
    @admin_bp.route('/pages/<int:page_id>/edit', methods=['GET', 'POST'])
    @admin_required
    def edit_page(page_id=None):
        page = db.get_or_404(SitePage, page_id) if page_id else None
        if page and page.slug == AMBASSADORS_SLUG:
            return redirect(url_for('admin.page_preview', page_id=page.id))
        values = request.form if request.method == 'POST' else (
            {column.name: getattr(page, column.name) for column in SitePage.__table__.columns}
            if page else {})
        if request.method == 'GET':
            values['status'] = 'published' if page and page.published else 'draft'
        stored_cards = page.cards if page else []
        cards = [{**card, 'image_source': str(index) if card.get('image_url') else ''}
                 for index, card in enumerate(stored_cards)]
        editing_cards = request.method == 'POST' and 'cards_editor' in request.form
        editing_images = editing_cards and 'card_images_editor' in request.form
        if editing_cards:
            titles = request.form.getlist('card_title')
            texts = request.form.getlist('card_text')
            cards = [{'title': title.strip(), 'text': text.strip()}
                     for title, text in zip(titles, texts)]
        if editing_images:
            images = card_image_fields(stored_cards, request.form.getlist('card_image_source'),
                                       request.form.getlist('card_image_alt'))
            files = request.files.getlist('card_image')
            for card, image_fields in zip(cards, images):
                card.update(image_fields)

        def editor(error='', status=200):
            return render_template('admin/edit_page.html', page=page,
                                   values=values, error=error, cards=cards,
                                   max_cards=MAX_CARDS, card_title_limit=CARD_TITLE_LIMIT,
                                   card_text_limit=CARD_TEXT_LIMIT,
                                   card_alt_limit=CARD_ALT_LIMIT), status

        if request.method == 'GET':
            return editor()
        if page and request.form.get('version', type=int) != page.version:
            return editor('Esta página foi alterada noutro separador. Reabre-a antes de guardar. Os teus textos continuam neste formulário.', 409)
        if editing_cards:
            if len(titles) != len(texts) or len(cards) > MAX_CARDS:
                return editor(f'Confirma os campos dos cartões. Podes adicionar até {MAX_CARDS}.', 400)
            if any(len(card['title']) > CARD_TITLE_LIMIT or len(card['text']) > CARD_TEXT_LIMIT
                   for card in cards):
                return editor('Um dos cartões ultrapassa o limite indicado. Revê o texto.', 400)
            if not editing_images and any(card.get('image_url') for card in stored_cards):
                return editor('Reabre o editor para atualizar os cartões com imagens.', 409)
            if editing_images:
                if len(images) != len(cards) or len(files) != len(cards):
                    return editor('Confirma os campos de imagem dos cartões e volta a escolher os ficheiros.', 400)
                if any(len(card['image_alt']) > CARD_ALT_LIMIT for card in cards):
                    return editor('As descrições de imagem podem ter até 180 caracteres.', 400)
                if any((card.get('image_url') or file.filename) and not card['title']
                       for card, file in zip(cards, files)):
                    return editor('Dá um título a cada cartão com imagem.', 400)
            if any(card['text'] and not card['title'] for card in cards):
                return editor('Dá um título a cada cartão com texto.', 400)
        title = request.form.get('title', '').strip()
        if not title or len(title) > 180:
            return editor('Indica um título com até 180 caracteres.', 400)
        slug = page.slug if page else request.form.get('slug', '').strip()
        if not slug:
            slug = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode().lower()
            slug = re.sub(r'[^a-z0-9]+', '-', slug).strip('-')[:80].rstrip('-')
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or len(slug) > 80:
            return editor('No endereço, usa letras minúsculas sem acentos, números e hífen (até 80 caracteres).', 400)
        if slug == AMBASSADORS_SLUG:
            return editor('O endereço embaixadores já tem uma página própria. Escolhe outro.', 400)
        duplicate = SitePage.query.filter_by(slug=slug).first()
        if duplicate and (not page or duplicate.id != page.id):
            return editor('Já existe uma página com esse endereço. Escolhe outro.', 400)
        limits = {'body': 20000, 'nav_label': 60, 'link_label': 80}
        fields = {name: request.form.get(name, '').strip() for name in limits}
        if any(len(fields[name]) > limit for name, limit in limits.items()):
            return editor('Um dos campos ultrapassa o limite indicado. Revê o texto.', 400)
        mode = request.form.get('mode', 'original')
        colors = [request.form.get(name, '') for name in ('color_start', 'color_end')]
        if mode not in ('original', 'image', 'color', 'gradient') or not all(
                re.fullmatch(r'#[0-9a-fA-F]{6}', color) for color in colors):
            return editor('Escolhe um fundo e cores válidos.', 400)
        status = request.form.get('status', 'draft')
        if status not in ('draft', 'published'):
            return editor('Escolhe Rascunho ou Publicada.', 400)
        # All local validation precedes uploads. Never accept executable HTML/CSS.
        link = safe_url(request.form.get('link_url', ''))
        image = image_input()
        background = image_input('background_image', 'background')
        if mode == 'image' and not background:
            return editor('Carrega uma imagem para o fundo ou escolhe outro tipo de fundo.', 400)
        if editing_cards:
            new_cards = [{'title': card['title'], 'text': card['text']} for card in cards]
            if editing_images:
                for index, (card, file) in enumerate(zip(cards, files)):
                    try:
                        image_url = upload_image(file) or card['image_url']
                    except HTTPException as error:
                        return editor(f'Cartão {index + 1}. {error.description} Volta a selecionar as imagens por carregar.', error.code)
                    if image_url:
                        new_cards[index].update(image_url=image_url, image_alt=card['image_alt'])
        page = page or SitePage(slug=slug)
        page.title = title
        if editing_cards:
            page.cards = [card for card in new_cards if card['title']]
        for field, value in fields.items():
            setattr(page, field, value)
        page.image_url, page.background_image, page.link_url = image, background, link
        page.mode = mode
        page.color_start, page.color_end = colors
        page.published = status == 'published'
        for field in ('in_header', 'in_infos', 'in_footer'):
            setattr(page, field, request.form.get(field) == 'on')
        page.sort_order = max(-10000, min(10000, request.form.get('sort_order', 0, type=int)))
        db.session.add(page)
        try:
            db.session.flush()
            audit('page_published' if page.published else 'page_draft_saved', page.id)
            db.session.commit()
        except (IntegrityError, StaleDataError):
            db.session.rollback()
            return editor('Não foi possível guardar: o endereço já existe ou a página foi alterada por outra pessoa. Reabre a página e revê as alterações.', 409)
        flash('Página publicada.' if page.published else 'Rascunho guardado. Só a equipa pode pré-visualizar.', 'success')
        return redirect(url_for('admin.page_preview' if request.form.get('action') == 'preview'
                                else 'admin.edit_page', page_id=page.id))

    @admin_bp.get('/pages/<int:page_id>/preview')
    @admin_required
    def page_preview(page_id):
        return page_response(db.get_or_404(SitePage, page_id), preview=True)


def page_response(page, preview=False):
    response = render_template('custom_page.html', page=page, preview=preview,
        archived=page.slug == AMBASSADORS_SLUG,
        page_settings={'mode': page.mode, 'image_url': page.background_image,
                       'color_start': page.color_start, 'color_end': page.color_end})
    from flask import make_response
    response = make_response(response)
    response.headers['Cache-Control'] = 'private, no-store'
    if preview:
        response.headers['X-Robots-Tag'] = 'noindex, nofollow, noarchive'
        response.headers['Referrer-Policy'] = 'no-referrer'
    return response
