import unittest
import os
import json
from app import create_app
from database.database import db
from database.models import User, VerificationHistory

class TestVerificationApp(unittest.TestCase):

    def setUp(self):
        self.app = create_app('testing')
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_user_authentication_model(self):
        user = User(username='testanalyst', email='test@verify.local', role='analyst')
        user.set_password('SecretPassword@123')
        db.session.add(user)
        db.session.commit()

        self.assertTrue(user.check_password('SecretPassword@123'))
        self.assertFalse(user.check_password('WrongPassword'))

    def test_api_dashboard_endpoint(self):
        response = self.client.get('/api/dashboard')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('summary', data)
        self.assertIn('status_distribution', data)
        self.assertIn('document_types', data)

    def test_api_model_status_endpoint(self):
        response = self.client.get('/api/model-status')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('artifacts_exist', data)

    def test_public_pages(self):
        res_home = self.client.get('/')
        self.assertEqual(res_home.status_code, 200)

        res_upload = self.client.get('/upload')
        self.assertEqual(res_upload.status_code, 200)

        res_dash = self.client.get('/dashboard')
        self.assertEqual(res_dash.status_code, 200)

    def test_end_to_end_verification_engine(self):
        from verification.verification_engine import DocumentVerificationEngine
        engine = DocumentVerificationEngine(
            upload_dir=self.app.config['UPLOAD_FOLDER'],
            reports_dir=self.app.config['REPORT_FOLDER'],
            provider_mode='mock'
        )
        sample_path = os.path.join('datasets', 'authentic', 'auth_pan_001.jpg')
        if os.path.exists(sample_path):
            result = engine.verify(sample_path, document_type_hint='PAN')
            self.assertIn(result.status, ['VERIFIED', 'LIKELY_AUTHENTIC'])
            self.assertGreaterEqual(result.authenticity_score, 70.0)
            self.assertIn(result.risk_level, ['LOW', 'MODERATE'])
            self.assertIn('why_authentic', result.explainability)
            self.assertIsNotNone(result.composite_report_image)

if __name__ == '__main__':
    unittest.main()
