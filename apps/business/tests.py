"""
apps/business/tests.py

Comprehensive automated test suite for Phase 4:
- Digital Business Profile creation & unique slugs
- vCard 3.0 generation
- Products and Services catalog CRUD
- Business QR code generation & customization
- Printable tabletop standee PDF and PNG downloads
- Public digital business card view (/b/<slug>/) and vCard (.vcf) download
- Django REST Framework APIs for mobile & external integrations
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.business.models import Business, BusinessService, BusinessBooking
from apps.qrcodes.models import QRCode
from apps.qrcodes.services import generate_or_update_business_qr, generate_business_qr_pdf

User = get_user_model()


class BusinessModelTests(TestCase):
    """Test suite for Business and BusinessService models and vCard generation."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='bizowner@example.com',
            email='bizowner@example.com',
            password='TestPassword@123',
            first_name='Ananya',
            last_name='Deshmukh'
        )

    def test_business_creation_and_slug(self):
        """Test business creation, unique slug generation and QR code trigger."""
        biz = Business.objects.create(
            owner=self.user,
            name='Elegance Bridal Boutique',
            tagline='Designer lehengas & bridal wear',
            category='retail',
            phone='+91 98765 00001',
            whatsapp='+91 98765 00001',
            email='info@eleganceboutique.com',
            website='https://eleganceboutique.example.com',
            address='12 MG Road',
            city='Pune',
            state='Maharashtra',
            pincode='411001',
            maps_url='https://maps.google.com/?q=Pune+MG+Road'
        )
        self.assertTrue(biz.slug.startswith('elegance-bridal-boutique'))
        self.assertEqual(biz.full_address, '12 MG Road, Pune, Maharashtra, 411001')
        self.assertTrue('wa.me/919876500001' in biz.whatsapp_url)
        self.assertEqual(biz.phone_url, 'tel:+919876500001')

    def test_vcard_generation(self):
        """Test vCard 3.0 string formatting."""
        biz = Business.objects.create(
            owner=self.user,
            name='Vertex Tech Solutions',
            tagline='Custom Cloud & AI Engineering',
            category='tech',
            phone='+91 98765 99999',
            whatsapp='+91 98765 88888',
            email='contact@vertextech.example.com',
            website='https://vertextech.example.com',
            address='Cyber Park Tower B',
            city='Hyderabad',
            state='Telangana',
            pincode='500081',
            description='Enterprise software development.'
        )
        vcard = biz.generate_vcard_string()
        self.assertIn('BEGIN:VCARD', vcard)
        self.assertIn('VERSION:3.0', vcard)
        self.assertIn('FN:Vertex Tech Solutions', vcard)
        self.assertIn('TITLE:Custom Cloud & AI Engineering', vcard)
        self.assertIn('TEL;TYPE=WORK,VOICE:+91 98765 99999', vcard)
        self.assertIn('TEL;TYPE=CELL,WHATSAPP:+91 98765 88888', vcard)
        self.assertIn('EMAIL;TYPE=PREF,INTERNET:contact@vertextech.example.com', vcard)
        self.assertIn('URL:https://vertextech.example.com', vcard)
        self.assertIn('END:VCARD', vcard)

    def test_services_catalog_and_price_display(self):
        """Test adding products/services and checking display price logic."""
        biz = Business.objects.create(
            owner=self.user,
            name='Gourmet Catering Co',
            category='food'
        )
        s1 = BusinessService.objects.create(
            business=biz,
            name='Silver Dining Buffet',
            price=850.00,
            price_type='starting',
            order=1
        )
        s2 = BusinessService.objects.create(
            business=biz,
            name='Custom Menu Tasting',
            price=None,
            price_type='contact',
            order=2
        )
        s3 = BusinessService.objects.create(
            business=biz,
            name='Live BBQ Station',
            price=15000.00,
            price_type='fixed',
            order=3
        )

        self.assertIn('From ₹850.00', s1.price_display)
        self.assertEqual(s2.price_display, 'Price on Request')
        self.assertIn('₹15,000.00', s3.price_display)
        self.assertEqual(biz.get_active_services().count(), 3)


class BusinessViewsWebTests(TestCase):
    """Test suite for web dashboard views, forms, and public card."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='user1@example.com',
            email='user1@example.com',
            password='TestPassword@123',
            first_name='Rohan',
            last_name='Verma'
        )
        self.other_user = User.objects.create_user(
            username='user2@example.com',
            email='user2@example.com',
            password='TestPassword@123',
            first_name='Pooja',
            last_name='Singh'
        )
        self.biz = Business.objects.create(
            owner=self.user,
            name='Rohan Events Decor',
            category='event_services',
            city='Delhi',
            phone='+91 98111 22233'
        )
        generate_or_update_business_qr(self.biz)

    def test_business_list_public(self):
        """Unauthenticated user can view the public business directory."""
        response = self.client.get(reverse('business_list'))
        self.assertEqual(response.status_code, 200)

    def test_business_create_requires_login(self):
        """Unauthenticated user is redirected to login when trying to create a business."""
        response = self.client.get(reverse('business_create'))
        self.assertEqual(response.status_code, 302)

    def test_business_list_authenticated(self):
        """Owner sees their own businesses in the list."""
        self.client.login(username='user1@example.com', password='TestPassword@123')
        response = self.client.get(reverse('business_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rohan Events Decor')

    def test_business_detail_and_ownership(self):
        """Owner can view business dashboard; other user receives 404."""
        self.client.login(username='user1@example.com', password='TestPassword@123')
        response = self.client.get(reverse('business_detail', kwargs={'pk': self.biz.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rohan Events Decor')
        self.assertContains(response, 'Products & Services Catalog')

        # Other user attempt
        self.client.login(username='user2@example.com', password='TestPassword@123')
        response2 = self.client.get(reverse('business_detail', kwargs={'pk': self.biz.pk}))
        self.assertEqual(response2.status_code, 404)

    def test_business_create_post(self):
        """Test creating a new business profile via web form."""
        self.client.login(username='user1@example.com', password='TestPassword@123')
        post_data = {
            'name': 'Sparkle Cleaners',
            'category': 'other',
            'phone': '+91 98222 33344',
            'city': 'Mumbai',
            'state': 'Maharashtra',
            'is_active': True,
        }
        response = self.client.post(reverse('business_create'), post_data)
        self.assertEqual(response.status_code, 302)
        created_biz = Business.objects.filter(name='Sparkle Cleaners').first()
        self.assertIsNotNone(created_biz)
        self.assertEqual(created_biz.owner, self.user)
        self.assertIsNotNone(created_biz.qr_code)

    def test_public_business_card(self):
        """Public mini-website (/b/<slug>/) is accessible to guests without login."""
        response = self.client.get(reverse('business_public', kwargs={'slug': self.biz.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rohan Events Decor')
        self.assertContains(response, 'Event Planning &amp; Decoration')
        self.assertContains(response, 'Save Contact')

    def test_vcard_download(self):
        """Test /b/<slug>/contact.vcf returns valid vCard file."""
        response = self.client.get(reverse('business_vcard', kwargs={'slug': self.biz.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/vcard; charset=utf-8')
        self.assertIn('attachment; filename="rohan-events-decor.vcf"', response['Content-Disposition'])
        self.assertIn(b'BEGIN:VCARD', response.content)
        self.assertIn(b'FN:Rohan Events Decor', response.content)

    def test_qr_downloads(self):
        """Test downloading Business QR code PNG and printable PDF standee."""
        qr = self.biz.qr_code
        self.assertIsNotNone(qr)

        # PNG download
        png_resp = self.client.get(reverse('qr_download_png', kwargs={'qr_uuid': qr.uuid}))
        self.assertEqual(png_resp.status_code, 200)
        self.assertEqual(png_resp['Content-Type'], 'image/png')

        # PDF standee download
        pdf_resp = self.client.get(reverse('qr_download_pdf', kwargs={'qr_uuid': qr.uuid}))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')
        self.assertIn(b'%PDF', pdf_resp.content[:10])

    def test_web_booking_creation_and_duplicate_prevention(self):
        """Test public web booking endpoint and duplicate prevention."""
        book_url = reverse('business_public_book', kwargs={'slug': self.biz.slug})
        post_data = {
            'name': 'Rahul Sharma',
            'phone': '+91 98765 43210',
            'date': '2026-12-25',
            'time_slot': '07:00 PM',
            'guests': 4,
            'notes': 'Quiet corner table for anniversary dinner',
        }
        resp = self.client.post(book_url, post_data)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        self.assertTrue(data['booking_code'].startswith('QX-BK'))
        self.assertIn('https://wa.me/', data['whatsapp_url'])

        # Check DB
        booking = BusinessBooking.objects.get(booking_code=data['booking_code'])
        self.assertEqual(booking.customer_name, 'Rahul Sharma')
        self.assertEqual(booking.guests_count, 4)
        self.assertEqual(booking.status, 'confirmed')

        # Test duplicate booking prevention
        dup_resp = self.client.post(book_url, post_data)
        self.assertEqual(dup_resp.status_code, 400)
        dup_data = dup_resp.json()
        self.assertFalse(dup_data['success'])
        self.assertIn('already have an active reservation', dup_data['error'])



class BusinessAPITests(TestCase):
    """Test suite for Business Profile REST API endpoints."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='apiuser@example.com',
            email='apiuser@example.com',
            password='TestPassword@123'
        )
        self.client.force_authenticate(user=self.user)
        self.biz = Business.objects.create(
            owner=self.user,
            name='Apex Design Studio',
            tagline='Creative Architecture & Interiors',
            category='real_estate',
            phone='+91 99000 11223',
            city='Chandigarh',
            is_active=True
        )
        generate_or_update_business_qr(self.biz)

    def test_api_business_list(self):
        """GET /api/business/ lists authenticated user's business profiles."""
        url = reverse('api_business_list_create')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Handle paginated response
        results = response.data.get('results', response.data)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['name'], 'Apex Design Studio')

    def test_api_business_create(self):
        """POST /api/business/ creates a new business profile."""
        url = reverse('api_business_list_create')
        payload = {
            'name': 'Lumina Lighting Lab',
            'category': 'retail',
            'tagline': 'Smart lighting solutions',
            'phone': '+91 99111 22334',
            'city': 'Jaipur',
            'is_active': True,
        }
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'Lumina Lighting Lab')
        self.assertEqual(response.data['category'], 'retail')
        self.assertTrue(Business.objects.filter(name='Lumina Lighting Lab').exists())

    def test_api_business_public_detail(self):
        """GET /api/business/public/<slug>/ returns public profile for mobile scanner."""
        self.client.logout()  # Unauthenticated public request
        url = reverse('api_business_public', kwargs={'slug': self.biz.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Apex Design Studio')
        self.assertIn('services', response.data)

    def test_api_service_list_and_create(self):
        """GET and POST for products/services catalog via REST API."""
        url = reverse('api_service_list_create', kwargs={'business_pk': self.biz.pk})

        # Add a service
        post_resp = self.client.post(url, {
            'name': 'Interior Space Consultation',
            'description': '2-hour onsite assessment with 3D moodboard.',
            'price': '4999.00',
            'price_type': 'fixed',
            'order': 1,
            'is_available': True,
        })
        self.assertEqual(post_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(post_resp.data['name'], 'Interior Space Consultation')

        # List services
        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        results = get_resp.data.get('results', get_resp.data)
        self.assertEqual(len(results), 1)

    def test_api_booking_lifecycle(self):
        """Test full booking lifecycle via REST API: create, duplicate check, user query, cancel, vendor status."""
        url = reverse('api_business_bookings', kwargs={'business_pk': self.biz.pk})

        # 1. Create booking via API
        payload = {
            'business': self.biz.pk,
            'customer_name': 'Sneha Patel',
            'customer_phone': '+91 91234 56789',
            'customer_email': 'sneha@example.com',
            'date': '2026-11-28',
            'time_slot': '08:00 PM',
            'guests_count': 3,
            'special_requests': 'Outdoor seating',
        }
        create_resp = self.client.post(url, payload, format='json')
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        booking_code = create_resp.data['id']
        self.assertTrue(booking_code.startswith('QX-BK'))
        self.assertEqual(create_resp.data['customer_name'], 'Sneha Patel')

        # 2. Duplicate booking prevention check via API
        dup_resp = self.client.post(url, payload, format='json')
        self.assertEqual(dup_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. User Bookings query
        user_url = reverse('api_user_bookings') + '?phone=%2B91%2091234%2056789'
        user_resp = self.client.get(user_url)
        self.assertEqual(user_resp.status_code, status.HTTP_200_OK)
        bookings = user_resp.data.get('results', user_resp.data)
        self.assertEqual(len(bookings), 1)
        self.assertEqual(bookings[0]['id'], booking_code)

        # 4. Vendor status update
        status_url = reverse('api_vendor_booking_status', kwargs={'business_pk': self.biz.pk, 'booking_code': booking_code})
        status_resp = self.client.post(status_url, {'status': 'completed'}, format='json')
        self.assertEqual(status_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(status_resp.data['booking']['status'], 'completed')

        # 5. Cancel booking
        cancel_url = reverse('api_booking_cancel', kwargs={'booking_code': booking_code})
        cancel_resp = self.client.post(cancel_url, {'phone': '+91 91234 56789'}, format='json')
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_resp.data['booking']['status'], 'cancelled')


class BusinessAdvertiserPhase3Tests(TestCase):
    """Phase 3 tests: Advertiser Dashboard, Business Plans, Verification & Anti-spoofing."""

    def setUp(self):
        from apps.subscriptions.services import seed_default_plans
        seed_default_plans()
        self.user = User.objects.create_user(
            username='advertiser@example.com',
            email='advertiser@example.com',
            password='TestPassword@123',
            city='Hyderabad',
        )
        self.biz = Business.objects.create(
            owner=self.user,
            name='Banjara Hills Bistro',
            category='food',
            city='Hyderabad',
            state='Telangana',
            verification_status='unverified',
            is_verified=False,
        )
        self.api = APIClient()
        self.web = Client()

    def test_advertiser_dashboard_web(self):
        self.web.force_login(self.user)
        resp = self.web.get(reverse('advertiser_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Banjara Hills Bistro')
        self.assertContains(resp, 'Starter')
        self.assertContains(resp, 'Growth')
        self.assertContains(resp, 'Pro')
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_business)

    def test_advertiser_dashboard_api(self):
        self.api.force_authenticate(user=self.user)
        resp = self.api.get(reverse('api_advertiser_dashboard'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['stats']['business_count'], 1)
        self.assertEqual(len(resp.data['plans']), 3)

    def test_request_verification_and_block_spoofing(self):
        self.api.force_authenticate(user=self.user)
        # Attempt to spoof is_verified / is_featured via PATCH
        patch_resp = self.api.patch(
            reverse('api_business_detail', kwargs={'pk': self.biz.pk}),
            {'is_verified': True, 'verification_status': 'verified', 'is_featured': True, 'gst_number': '36ABCDE1234F1Z5'},
            format='json',
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.biz.refresh_from_db()
        self.assertFalse(self.biz.is_verified)
        self.assertEqual(self.biz.verification_status, 'unverified')
        self.assertFalse(self.biz.is_featured)
        self.assertEqual(self.biz.gst_number, '36ABCDE1234F1Z5')

        # Proper verification request sets pending
        vr = self.api.post(reverse('api_business_request_verification', kwargs={'pk': self.biz.pk}))
        self.assertEqual(vr.status_code, status.HTTP_200_OK)
        self.biz.refresh_from_db()
        self.assertEqual(self.biz.verification_status, 'pending')


