"""Tests for offline IP-based language detection."""

from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .geoip import get_client_ip, is_iran_ip, is_iranian_request


class GeoIPDataTests(TestCase):
    def test_known_iranian_ip(self):
        self.assertTrue(is_iran_ip('2.144.0.1'))

    def test_non_iranian_ip(self):
        self.assertFalse(is_iran_ip('8.8.8.8'))

    def test_private_ip_is_treated_as_iranian(self):
        request = RequestFactory().get('/', REMOTE_ADDR='192.168.1.10')
        self.assertTrue(is_iranian_request(request))

    def test_forwarded_header_is_used(self):
        request = RequestFactory().get(
            '/',
            REMOTE_ADDR='127.0.0.1',
            HTTP_X_FORWARDED_FOR='8.8.8.8, 10.0.0.1',
        )
        self.assertEqual(get_client_ip(request), '8.8.8.8')
        self.assertFalse(is_iranian_request(request))

    def test_ipv6_mapped_address_is_normalized(self):
        self.assertTrue(is_iran_ip('::ffff:2.144.0.1'))
        self.assertFalse(is_iran_ip('::ffff:8.8.8.8'))


@override_settings(GEO_LANGUAGE_DETECTION=True)
class LanguageDetectionTests(TestCase):
    def test_iranian_visitor_gets_persian_default(self):
        response = self.client.get(
            reverse('apartment:login'),
            REMOTE_ADDR='2.144.0.1',
            HTTP_ACCEPT_LANGUAGE='en-US,en;q=0.9',
        )
        self.assertContains(response, 'data-active-language="fa"')

    def test_non_iranian_visitor_gets_english(self):
        response = self.client.get(
            reverse('apartment:login'),
            REMOTE_ADDR='8.8.8.8',
        )
        self.assertContains(response, 'data-active-language="en"')
        self.assertContains(response, 'Enter your username')
        self.assertContains(response, 'Sign in to the management panel')

    def test_explicit_language_cookie_wins(self):
        self.client.cookies['django_language'] = 'en'
        response = self.client.get(
            reverse('apartment:login'),
            REMOTE_ADDR='2.144.0.1',
        )
        self.assertContains(response, 'data-active-language="en"')
