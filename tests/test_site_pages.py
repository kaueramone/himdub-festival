"""Publishing, private previews and navigation tested without production data."""
import unittest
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
