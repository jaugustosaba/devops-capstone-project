"""
Account API Service Test Suite

Test cases can be run with the following:
  nosetests -v --with-spec --spec-color
  coverage report -m
"""
import os
import logging
from unittest import TestCase
from tests.factories import AccountFactory
from service.common import status  # HTTP Status Codes
from service.models import db, Account, init_db
from service.routes import app
from service import talisman

DATABASE_URI = os.getenv(
    "DATABASE_URI", "postgresql://postgres:postgres@localhost:5432/postgres"
)

BASE_URL = "/accounts"
HTTPS_ENVIRON = {'wsgi.url_scheme': 'https'}


######################################################################
#  T E S T   C A S E S
######################################################################
class TestAccountService(TestCase):
    """Account Service Tests"""

    @classmethod
    def setUpClass(cls):
        """Run once before all tests"""
        app.config["TESTING"] = True
        app.config["DEBUG"] = False
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
        app.logger.setLevel(logging.CRITICAL)
        init_db(app)
        talisman.force_https = False

    @classmethod
    def tearDownClass(cls):
        """Runs once before test suite"""

    def setUp(self):
        """Runs before each test"""
        db.session.query(Account).delete()  # clean up the last tests
        db.session.commit()

        self.client = app.test_client()

    def tearDown(self):
        """Runs once after each test case"""
        db.session.remove()

    ######################################################################
    #  H E L P E R   M E T H O D S
    ######################################################################

    def _create_accounts(self, count):
        """Factory method to create accounts in bulk"""
        accounts = []
        for _ in range(count):
            account = AccountFactory()
            response = self.client.post(BASE_URL, json=account.serialize())
            self.assertEqual(
                response.status_code,
                status.HTTP_201_CREATED,
                "Could not create test Account",
            )
            new_account = response.get_json()
            account.id = new_account["id"]
            accounts.append(account)
        return accounts

    ######################################################################
    #  A C C O U N T   T E S T   C A S E S
    ######################################################################

    def test_index(self):
        """It should get 200_OK from the Home Page"""
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_health(self):
        """It should be healthy"""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "OK")

    def test_create_account(self):
        """It should Create a new Account"""
        account = AccountFactory()
        response = self.client.post(
            BASE_URL,
            json=account.serialize(),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Make sure location header is set
        location = response.headers.get("Location", None)
        self.assertIsNotNone(location)

        # Check the data is correct
        new_account = response.get_json()
        self.assertEqual(new_account["name"], account.name)
        self.assertEqual(new_account["email"], account.email)
        self.assertEqual(new_account["address"], account.address)
        self.assertEqual(new_account["phone_number"], account.phone_number)
        self.assertEqual(new_account["date_joined"], str(account.date_joined))

    def test_bad_request(self):
        """It should not Create an Account when sending the wrong data"""
        response = self.client.post(BASE_URL, json={"name": "not enough data"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unsupported_media_type(self):
        """It should not Create an Account when sending the wrong media type"""
        account = AccountFactory()
        response = self.client.post(
            BASE_URL,
            json=account.serialize(),
            content_type="test/html"
        )
        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)

    def test_list_all(self):
        """It should list all accounts"""
        accounts = self._create_accounts(10)
        response = self.client.get(BASE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        all_accounts = response.get_json()
        self.assertEqual(len(all_accounts), len(accounts))
        for i in range(len(accounts)):
            self.assertEqual(all_accounts[i]["id"], accounts[i].id)
            self.assertEqual(all_accounts[i]["name"], accounts[i].name)
            self.assertEqual(all_accounts[i]["email"], accounts[i].email)
            self.assertEqual(all_accounts[i]["address"], accounts[i].address)
            self.assertEqual(all_accounts[i]["phone_number"], accounts[i].phone_number)
            self.assertEqual(all_accounts[i]["date_joined"], str(accounts[i].date_joined))
    
    def test_list_empty(self):
        """It should return 200 not 404 on zero accounts"""
        response = self.client.get(BASE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        all_accounts = response.get_json()
        self.assertEqual(len(all_accounts), 0)

    def test_read_ok(self):
        """It should return existents accounts"""
        accounts = self._create_accounts(2)
        for account in accounts:
            response = self.client.get(f'{BASE_URL}/{account.id}')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            read_account = response.get_json()
            self.assertEqual(read_account["id"], account.id)
            self.assertEqual(read_account["name"], account.name)
            self.assertEqual(read_account["email"], account.email)
            self.assertEqual(read_account["address"], account.address)
            self.assertEqual(read_account["phone_number"], account.phone_number)
            self.assertEqual(read_account["date_joined"], str(account.date_joined))
    
    def test_read_not_found(self):
        """It should return 404 for inexistent accounts"""
        response = self.client.get(f'{BASE_URL}/1')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        
    def test_update_ok(self):
        """It should update an existent account"""
        accounts = self._create_accounts(1)
        account = accounts[0]
        update = {
            'name': 'A',
            'email': 'a@b.com',
            'address': 'Av. X of Y',
            'phone_number': '123123',
        }
        response = self.client.put(f'{BASE_URL}/{account.id}', json=update)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        updated = response.get_json()
        self.assertEqual(updated['id'], account.id)
        self.assertEqual(updated["name"], update['name'])
        self.assertEqual(updated["email"], update['email'])
        self.assertEqual(updated["address"], update['address'])
        self.assertEqual(updated["phone_number"], update['phone_number'])
        self.assertEqual(updated["date_joined"], str(account.date_joined))
        updated_account = Account.find(account.id)
        self.assertEqual(updated_account.name, update['name'])
        self.assertEqual(updated_account.email, update['email'])
        self.assertEqual(updated_account.address, update['address'])
        self.assertEqual(updated_account.phone_number, update['phone_number'])
    
    def test_update_not_found(self):
        """It should return 404 on inexistent accounts"""
        response = self.client.put(f'{BASE_URL}/1', json={
            'name': 'A',
            'email': 'a@b.com',
            'address': 'Av. X of Y',
            'phone_number': '123123',
        })
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete(self):
        """It should delete an existent account"""
        accounts = self._create_accounts(10)
        account = accounts[0]
        response = self.client.delete(f'{BASE_URL}/{account.id}')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertIsNone(Account.find(account.id))

    def test_delete_not_found(self):
        """It should return 404 on delete for inexistent account"""
        response = self.client.delete(f'{BASE_URL}/1')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_security_headers(self):
        """It should return security headers"""
        response = self.client.get('/', environ_overrides=HTTPS_ENVIRON)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        headers = {
            'X-Frame-Options': 'SAMEORIGIN',
            'X-Content-Type-Options': 'nosniff',
            'Content-Security-Policy': 'default-src \'self\'; object-src \'none\'',
            'Referrer-Policy': 'strict-origin-when-cross-origin'
        }
        for key, value in headers.items():
            self.assertEqual(response.headers.get(key), value)

    def test_cors_security(self):
        """It should return a CORS header"""
        response = self.client.get('/', environ_overrides=HTTPS_ENVIRON)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Check for the CORS header
        self.assertEqual(response.headers.get('Access-Control-Allow-Origin'), '*')
