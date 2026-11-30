"""External galleries, public guides, documents, contacts and safe announcements."""
import unittest,json
from unittest.mock import patch
import test_admin_autonomy as autonomy
from extensions import db
from models import GalleryAlbum,GalleryPhoto,GalleryImport,NativeContent,Setting,Order
from public_guides import COPY
from highlights import COPY as HIGHLIGHT_COPY

class PublicUpdatesTests(unittest.TestCase):
    setUp=autonomy.AdminAutonomyTests.setUp
    tearDown=autonomy.AdminAutonomyTests.tearDown
    login=autonomy.AdminAutonomyTests.login
    post=autonomy.AdminAutonomyTests.post

    def test_guide_is_public_in_four_languages_with_download_and_footer_link(self):
        for lang in ('pt','en','fr','es'):
            path=('' if lang=='pt' else '/'+lang)+'/infos/ticket-transfer'
            response=self.client.get(path)
            self.assertEqual(response.status_code,200)
            body=response.get_data(as_text=True)
            self.assertIn(COPY[lang]['title'],body)
            self.assertIn('himdub-guia-troca-titular.pdf',body)
            self.assertEqual(body.count('class="transfer-guide__number"'),6)
            self.assertNotIn('decibelcostume@gmail.com',body)
        for file in ('himdub-guia-troca-titular.pdf','himdub-2027-autorizacao-menores.pdf'):
            response=self.client.get('/static/docs/'+file)
            self.assertEqual(response.status_code,200)
            self.assertTrue(response.data.startswith(b'%PDF'))
            self.assertIn('application/pdf',response.content_type)
        for path in ('/infos/rules','/infos/faq'):
            self.assertIn(b'himdub-2027-autorizacao-menores.pdf',self.client.get(path).data)

    def test_published_cms_old_email_is_replaced_without_touching_account_data(self):
        db.session.add(NativeContent(key='rules:0',page_key='rules',payload=json.dumps({
            'title':'Contactos','text':'Contacta DECIBELCOSTUME@gmail.com','published':True})))
        db.session.add(Order(name='Buyer',email='decibelcostume@gmail.com',status='paid',total_cents=0))
        db.session.commit()
        body=self.client.get('/infos/rules').get_data(as_text=True)
        self.assertIn('tickets@himdubfestival.com',body)
        self.assertNotIn('decibelcostume@gmail.com',body.lower())
        from public_presentation_migration import run
        run();run()
        self.assertIn('tickets@himdubfestival.com',NativeContent.query.one().payload)
        self.assertEqual(Order.query.one().email,'decibelcostume@gmail.com')

    def test_external_gallery_publishes_without_photos_and_rejects_unsafe_urls(self):
        self.login()
        self.post('/admin/gallery',{'title':'Event','source_url':'https://photographer.example/event/'})
        album=GalleryAlbum.query.one()
        fields={'title':'Event','photographer':'Artist','event_date':'Agosto 2026',
                'source_url':'https://photographer.example/event/','cover_url':'/static/img/experience-areas.jpg','published':'on'}
        self.assertEqual(self.post('/admin/gallery/'+str(album.id),fields).status_code,302)
        self.assertTrue(album.published)
        self.assertEqual(GalleryPhoto.query.count(),0)
        self.assertEqual(GalleryImport.query.count(),0)
        body=self.client.get('/gallery').get_data(as_text=True)
        self.assertIn('href="https://photographer.example/event/"',body)
        self.assertIn('Artist',body);self.assertIn('Agosto 2026',body)
        self.assertNotIn('data-gallery-image',body)
        self.assertEqual(self.client.get('/gallery/'+str(album.id)).location,album.source_url)
        for url in ('javascript:alert(1)','//evil.invalid','http://unsafe.example','/internal'):
            self.assertEqual(self.post('/admin/gallery/'+str(album.id),{**fields,'source_url':url}).status_code,400)
        self.assertEqual(self.post('/admin/gallery/'+str(album.id)+'/import',{'source_url':'https://example.pixieset.com/event/'}).status_code,410)

    def test_legacy_gallery_dates_are_migrated_without_overwriting_edits(self):
        albums=[GalleryAlbum(title='Poet Pirate',photographer='@poet.pirate'),
                GalleryAlbum(title='Viktorija',photographer='@sh1mmer1a'),
                GalleryAlbum(title='Another',photographer='Other'),
                GalleryAlbum(title='Edited',photographer='@poet.pirate',event_date='2027')]
        db.session.add_all(albums);db.session.commit()
        from public_presentation_migration import run
        run();run()
        self.assertEqual([a.event_date for a in albums],['2026','2026','','2027'])

    def test_default_announcement_is_localised_and_only_appears_on_home(self):
        for lang in ('pt','en','fr','es'):
            body=self.client.get('/' if lang=='pt' else '/'+lang+'/').get_data(as_text=True)
            self.assertIn(HIGHLIGHT_COPY[lang][0],body)
            self.assertIn('data-festival-highlight',body)
            self.assertIn('/static/img/highlight-KIHkW9-NQ-I.webp',body)
            self.assertNotIn('i.ytimg.com',body)
            self.assertIn('https://www.youtube.com/watch?v=KIHkW9-NQ-I',body)
        self.assertNotIn(b'data-festival-highlight',self.client.get('/infos/faq').data)
        from models import Setting
        db.session.add(Setting(key='site_highlight',value=json.dumps({'enabled':True,'url':'https://example.com/'})))
        db.session.commit()
        self.assertNotIn(b'highlight-KIHkW9-NQ-I.webp',self.client.get('/').data)

    def test_admin_can_toggle_announcement_with_csrf_and_staff_cannot_edit(self):
        self.assertEqual(self.client.get('/admin/highlight').status_code,302)
        self.login()
        form={'title':'Novidades','text':'','url':'https://www.youtube.com/watch?v=KIHkW9-NQ-I'}
        self.assertEqual(self.client.post('/admin/highlight',data=form).status_code,400)
        self.assertEqual(self.post('/admin/highlight',form).status_code,302)
        self.assertNotIn(b'data-festival-highlight',self.client.get('/').data)
        self.assertEqual(self.post('/admin/highlight',{**form,'enabled':'on','url':'javascript:alert(1)'}).status_code,400)
        self.assertEqual(self.post('/admin/highlight',{**form,'enabled':'on'}).status_code,302)
        self.assertIn(b'data-festival-highlight',self.client.get('/').data)
        stranger=self.app.test_client();self.login(stranger,role='customer_service')
        self.assertEqual(stranger.get('/admin/highlight').status_code,403)
        self.assertEqual(self.post('/admin/highlight',form,stranger).status_code,403)
