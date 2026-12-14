"""The operational guide must never be exposed as a public static document."""
import unittest
import test_admin_autonomy as autonomy


class AdminGuideTests(unittest.TestCase):
    setUp = autonomy.AdminAutonomyTests.setUp
    tearDown = autonomy.AdminAutonomyTests.tearDown
    login = autonomy.AdminAutonomyTests.login

    def test_guide_and_pdf_require_full_administrator(self):
        for path in ('/admin/guide','/admin/guide/pdf','/admin/guide/pdf?download=1'):
            self.assertEqual(self.client.get(path).status_code,302)
        for role in ('checkin','customer_service'):
            self.login(role=role)
            for path in ('/admin/guide','/admin/guide/pdf','/admin/guide/pdf?download=1'):
                response=self.client.get(path)
                self.assertEqual(response.status_code,302 if role=='checkin' else 403)
                if role=='checkin':
                    self.assertIn('/checkin/scan',response.location)
        self.login(role='admin')
        page=self.client.get('/admin/guide')
        self.assertEqual(page.status_code,200)
        self.assertIn('páginas 6 a 9',page.get_data(as_text=True))
        self.assertIn('/admin/guide/pdf?download=1',page.get_data(as_text=True))
        for suffix,disposition in (('', 'inline'),('?download=1','attachment')):
            response=self.client.get('/admin/guide/pdf'+suffix)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.mimetype,'application/pdf')
            self.assertTrue(response.data.startswith(b'%PDF-'))
            self.assertIn(disposition,response.headers['Content-Disposition'])
            self.assertIn('no-store',response.headers['Cache-Control'])
            response.close()
        self.assertEqual(self.client.get('/static/private_docs/himdub-guia-equipa.pdf').status_code,404)
        self.assertEqual(self.client.get('/private_docs/himdub-guia-equipa.pdf').status_code,404)
