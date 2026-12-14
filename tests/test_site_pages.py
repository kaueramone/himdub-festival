"""Publishing, private previews and navigation tested without production data."""
import io
import os
import unittest
from unittest.mock import Mock, patch
from PIL import Image
import test_admin_autonomy as autonomy
from extensions import db
from models import SitePage


class SitePagesTests(unittest.TestCase):
    setUp = autonomy.AdminAutonomyTests.setUp
    tearDown = autonomy.AdminAutonomyTests.tearDown
    login = autonomy.AdminAutonomyTests.login
    post = autonomy.AdminAutonomyTests.post

    def fields(self, **changes):
        return dict(title='Como chegar', body='Chega de comboio.', slug='como-chegar',
                    color_start='#171f22', color_end='#071d16', mode='original',
                    status='draft', **changes)

    def test_new_page_defaults_to_private_draft_and_preview_requires_admin(self):
        self.login()
        self.assertEqual(self.post('/admin/pages/new', self.fields()).status_code, 302)
        page = SitePage.query.one()
        self.assertFalse(page.published)
        public = self.app.test_client()
        self.assertEqual(public.get('/pages/como-chegar').status_code, 404)
        self.assertEqual(public.get(f'/admin/pages/{page.id}/preview').status_code, 302)
        response = self.client.get(f'/admin/pages/{page.id}/preview')
        self.assertEqual(response.status_code, 200)
        self.assertIn('noindex', response.headers['X-Robots-Tag'])
        self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertIn('Como chegar', response.get_data(as_text=True))
        self.assertNotIn('/pages/como-chegar', public.get('/tickets').get_data(as_text=True))

    def test_publication_links_desktop_infos_mobile_footer_and_unpublication(self):
        self.login()
        self.post('/admin/pages/new', {**self.fields(), 'status':'published',
                  'in_header':'on','in_infos':'on','in_footer':'on'})
        page = SitePage.query.one()
        html = self.client.get('/tickets').get_data(as_text=True)
        self.assertEqual(html.count('href="/pages/como-chegar"'), 4)
        self.assertEqual(self.client.get('/pages/como-chegar').status_code, 200)
        self.assertEqual(self.post(f'/admin/pages/{page.id}/edit',
            {**self.fields(), 'version':page.version, 'in_header':'on'}).status_code,302)
        self.assertEqual(self.client.get('/pages/como-chegar').status_code,404)
        self.assertNotIn('href="/pages/como-chegar"',self.client.get('/tickets').get_data(as_text=True))

    def test_published_unlisted_page_is_accessible_and_published_text_is_translated(self):
        self.login()
        self.post('/admin/pages/new', {**self.fields(), 'status':'published'})
        self.assertEqual(self.client.get('/es/pages/como-chegar').status_code,200)
        self.assertNotIn('href="/pages/como-chegar"',self.client.get('/tickets').get_data(as_text=True))
        from auto_translation import public_sources
        self.assertIn('Chega de comboio.',public_sources())
        db.session.add(SitePage(slug='private',title='Private unpublished title',body='Private unpublished body'))
        db.session.commit()
        self.assertNotIn('Private unpublished body',public_sources())

    def test_existing_page_cards_preview_publish_and_save_in_order(self):
        from auto_translation import public_sources

        self.login()
        self.post('/admin/pages/new', self.fields())
        page = SitePage.query.one()
        path = f'/admin/pages/{page.id}/edit'
        fields = {**self.fields(), 'version': page.version, 'cards_editor': '1',
                  'card_title': ['Comboios', 'Estacionamento'],
                  'card_text': ['Estação mais próxima.', 'Parque junto à entrada.']}
        response = self.post(path, {**fields, 'action': 'preview'})
        self.assertEqual(response.status_code, 302)
        preview = self.client.get(response.location).get_data(as_text=True)
        self.assertEqual(preview.count('<article class="eco-card">'), 2)
        self.assertLess(preview.index('Chega de comboio.'), preview.index('Comboios'))
        self.assertLess(preview.index('Comboios'), preview.index('Estacionamento'))
        self.assertNotIn('Estação mais próxima.', public_sources())
        self.assertEqual(self.post(path, fields).status_code, 409)

        db.session.refresh(page)
        published = {**fields, 'version': page.version, 'status': 'published',
                     'card_title': ['Estacionamento', 'Comboios'],
                     'card_text': ['Parque junto à entrada.', 'Estação mais próxima.']}
        self.assertEqual(self.post(path, published).status_code, 302)
        public = self.client.get('/pages/como-chegar').get_data(as_text=True)
        self.assertLess(public.index('Estacionamento'), public.index('Comboios'))
        self.assertIn('Estação mais próxima.', public_sources())

        db.session.refresh(page)
        self.assertEqual(self.post(path, {**self.fields(), 'version': page.version,
                         'cards_editor': '1', 'status': 'published'}).status_code, 302)
        public = self.client.get('/pages/como-chegar').get_data(as_text=True)
        self.assertNotIn('<article class="eco-card">', public)
        self.assertIn('Chega de comboio.', public)

    def test_existing_paths_are_not_replaced_and_duplicate_slug_keeps_form(self):
        self.login()
        self.post('/admin/pages/new',self.fields())
        response=self.post('/admin/pages/new',self.fields())
        self.assertEqual(response.status_code,400)
        self.assertIn('Já existe',response.get_data(as_text=True))
        self.assertEqual(SitePage.query.count(),1)
        self.assertEqual(self.client.get('/tickets').status_code,200)
        self.assertEqual(self.post('/admin/pages/new',{**self.fields(),'slug':'../admin'}).status_code,400)

    def test_card_image_can_be_uploaded_kept_after_reorder_and_removed(self):
        image = io.BytesIO()
        Image.new('RGB', (16, 16), 'green').save(image, format='PNG')
        image.seek(0)
        self.login()
        fields = {**self.fields(), 'cards_editor': '1', 'card_images_editor': '1',
                  'card_title': ['Comboios', 'Autocarros'], 'card_text': ['', ''],
                  'card_image_source': ['', ''], 'card_image_alt': ['Estação de comboios', '']}
        storage = {'BUNNY_STORAGE_ZONE': 'synthetic-zone', 'BUNNY_STORAGE_PASSWORD': 'test-only'}
        with patch.dict(os.environ, storage), patch.dict(
                self.app.config, {'CDN_BASE_URL': 'https://synthetic.b-cdn.net'}), patch(
                'requests.put', return_value=Mock(status_code=201)) as upload:
            response = self.post('/admin/pages/new', {**fields,
                'card_image': [(image, 'station.png'), (io.BytesIO(), '')]})
            self.assertEqual(response.status_code, 302)
            upload.assert_called_once()
            self.assertTrue(upload.call_args.kwargs['data'].startswith(b'RIFF'))
        page = SitePage.query.one()
        image_url = page.cards[0]['image_url']
        path = f'/admin/pages/{page.id}/edit'
        preview = self.client.get(f'/admin/pages/{page.id}/preview').get_data(as_text=True)
        self.assertIn(f'src="{image_url}" alt="Estação de comboios"', preview)

        reordered = {**fields, 'version': page.version, 'status': 'published',
                     'card_title': ['Autocarros', 'Comboios'],
                     'card_image_source': ['', '0'], 'card_image_alt': ['', 'Estação de comboios'],
                     'card_image': [(io.BytesIO(), ''), (io.BytesIO(), '')]}
        self.assertEqual(self.post(path, reordered).status_code, 302)
        db.session.refresh(page)
        self.assertFalse(page.cards[0].get('image_url'))
        self.assertEqual(page.cards[1]['image_url'], image_url)
        from auto_translation import public_sources
        self.assertIn('Estação de comboios', public_sources())

        removal = {**reordered, 'version': page.version, 'card_image_source': ['', ''],
                   'card_image_alt': ['', ''], 'card_image': [(io.BytesIO(), ''), (io.BytesIO(), '')]}
        self.assertEqual(self.post(path, removal).status_code, 302)
        public = self.client.get('/pages/como-chegar').get_data(as_text=True)
        self.assertNotIn(image_url, public)
        self.assertIn('Comboios', public)

    def test_authorization_csrf_and_stale_edits(self):
        self.login(role='customer_service')
        self.assertEqual(self.client.get('/admin/pages').status_code,403)
        self.assertEqual(self.post('/admin/pages/new',self.fields()).status_code,403)
        self.login(role='admin')
        self.assertEqual(self.client.post('/admin/pages/new',data=self.fields()).status_code,400)
        self.post('/admin/pages/new',self.fields())
        page=SitePage.query.one()
        self.assertEqual(self.post(f'/admin/pages/{page.id}/edit',
            {**self.fields(),'version':0,'status':'published'}).status_code,409)
        self.assertFalse(page.published)

    def test_background_validation_and_escaped_content(self):
        self.login()
        self.assertEqual(self.post('/admin/pages/new',{**self.fields(),'mode':'image'}).status_code,400)
        self.assertEqual(self.post('/admin/pages/new',{**self.fields(),'mode':'script'}).status_code,400)
        self.assertEqual(self.post('/admin/pages/new',{**self.fields(),'link_url':'javascript:alert(1)'}).status_code,400)
        self.post('/admin/pages/new',{**self.fields(),'status':'published','body':'<script>alert(1)</script>',
                  'mode':'gradient','in_footer':'on'})
        response=self.client.get('/pages/como-chegar')
        html=response.get_data(as_text=True)
        self.assertNotIn('<script>alert(1)</script>',html)
        self.assertIn('&lt;script&gt;',html)
        self.assertIn('linear-gradient(135deg,#171f22,#071d16)',html)
        self.assertIn('href="/en/pages/como-chegar"',self.client.get('/en/tickets').get_data(as_text=True))

    def test_autogenerated_slug_preserves_existing_address_and_preview_save(self):
        self.login()
        response=self.post('/admin/pages/new',{**self.fields(),'slug':'','action':'preview'})
        page=SitePage.query.one()
        self.assertIn(f'/admin/pages/{page.id}/preview',response.location)
        self.assertEqual(page.slug,'como-chegar')
        self.post(f'/admin/pages/{page.id}/edit',{**self.fields(),'version':page.version,'slug':'changed'})
        self.assertEqual(page.slug,'como-chegar')
        self.assertEqual(self.client.get(f'/admin/pages/{page.id}/edit').status_code,200)

    def test_upcoming_applications_are_localized_without_opening_forms(self):
        expected={'pt':'Inscrições em breve','en':'Applications opening soon',
                  'fr':'Ouverture des inscriptions prochainement','es':'Inscripciones próximamente'}
        for language,label in expected.items():
            response=self.client.get(('/'+language if language!='pt' else '')+'/participate')
            self.assertIn(label,response.get_data(as_text=True))

    def test_existing_database_upgrade_is_additive_and_image_background_is_supported(self):
        order=autonomy.AdminAutonomyTests.order(self,status='paid')
        order_id=order.id
        SitePage.__table__.drop(db.engine)
        runner=self.app.test_cli_runner()
        self.assertEqual(runner.invoke(args=['db-upgrade']).exit_code,0)
        self.assertEqual(runner.invoke(args=['db-upgrade']).exit_code,0)
        from models import Order
        self.assertEqual(db.session.get(Order,order_id).status,'paid')
        self.login()
        self.post('/admin/pages/new',{**self.fields(),'status':'published',
            'mode':'image','background_image':'/static/img/experience-areas.jpg'})
        self.assertIn('url("/static/img/experience-areas.jpg")',
            self.client.get('/pages/como-chegar').get_data(as_text=True))

    def test_ambassadors_replaces_old_public_content_and_preserves_private_draft(self):
        page = SitePage(slug='embaixadores', title='Old private draft', body='Archive-only copy',
                        in_infos=True)
        db.session.add(page)
        db.session.commit()
        landing = self.client.get('/pages/embaixadores')
        self.assertEqual(landing.status_code, 200)
        html = landing.get_data(as_text=True)
        self.assertNotIn('Archive-only copy', html)
        self.assertEqual(html.count('href="/pages/embaixadores"'), 2)
        self.assertIn('mailto:tickets@himdubfestival.com', html)
        for country in ('burkina-faso', 'ireland', 'argentina'):
            self.assertIn(f'href="/pages/embaixadores/{country}"', html)
            self.assertEqual(self.client.get(f'/pages/embaixadores/{country}').status_code, 200)
        self.assertEqual(self.client.get('/pages/embaixadores/unknown').status_code, 404)
        self.assertEqual(self.client.get('/fr/ambassadors').location, '/fr/pages/embaixadores')
        self.assertEqual(self.client.get(f'/admin/pages/{page.id}/preview').status_code, 302)
        self.login()
        self.assertIn('Archive-only copy', self.client.get(
            f'/admin/pages/{page.id}/preview').get_data(as_text=True))
        self.assertEqual(self.post('/admin/pages/new', {**self.fields(), 'slug': 'embaixadores'}).status_code, 400)

    def test_ambassador_editorial_content_is_localized_and_available_to_translation(self):
        from auto_translation import public_sources

        pages = {'en': ('ireland', 'Gaelic cultural revival'),
                 'fr': ('burkina-faso', 'royaumes mossis'),
                 'es': ('argentina', 'Madres de Plaza de Mayo')}
        for language, (nation, phrase) in pages.items():
            path = f'/{language}/pages/embaixadores'
            html = self.client.get(f'{path}/{nation}').get_data(as_text=True)
            self.assertIn(phrase, html)
            self.assertIn(f'href="{path}"', html)
            self.assertIn('mailto:tickets@himdubfestival.com', html)
        self.assertIn('A Irlanda e Portugal', public_sources())
