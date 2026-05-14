import os
from datetime import datetime
from logging import getLogger
import hashlib
from Crypto.PublicKey import RSA # type: ignore
from Crypto.Cipher import PKCS1_v1_5 # type: ignore
import base64
import requests
import urllib.request
import urllib.parse
import hashlib
import binascii
import os  
import json
import io
import firebase_admin # type: ignore
from firebase_admin import credentials # type: ignore
from firebase_admin import messaging # type: ignore
from rest_framework.response import Response
from apps.utility.enums import *
from django.core.files.uploadedfile import InMemoryUploadedFile
import logging
import random
import string
from django.db.models import Q
from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import render, redirect
from django.db import connection
from apps.tenantsidemenu.models import *
from apps.console.models import *
from django.conf import settings
from apps.tenants.models import *
from apps.tenants.serializers import *
from django.utils import timezone
from django_tenants.utils import schema_context
from apps.notifications.models import *
from tenant_users.permissions.models import UserTenantPermissions


logger = logging.getLogger(__name__)

def sendResponseScreen(request, subdomain, pagePath, pageData):

    # If accessed via tenant subdomain → block (main admin only on public domain)
    if subdomain:
        return render(request, '404.html', status=404)

    # If no menu data → likely invalid session → redirect to login
    if not pageData.get('currentMenu'):
        return redirect('mainadmin/')

    # Extract menu list and permission flag
    hasPermissionForCurrPage = pageData['currentMenu']['hasPermissionForCurrPage']
    pageData['currentMenu'] = pageData['currentMenu']['menuList']

    # Set admin type
    # pageData['admin_console'] = 'MAIN_ADMIN'

    if hasPermissionForCurrPage:
        return render(request, pagePath, {'pageData': pageData})
    else:
        return render(request, 'base/noPermission.html', {'pageData': pageData})



class Utility():
    #===========================================================================
    # User wise console options(TANENT)
    #===========================================================================
    def get_sidemenu_items_list(self):
        try:
            
            preferences = TenantSideMenuItem.objects.filter(
                # copt_category=category,
                item_status='AC'
            ).values(
                'item_id', 'item_name',
                'item_category__cat_id', 'item_category__cat_name',
                'item_category__cat_parent__cat_id', 'item_category__cat_parent__cat_name'
            )

            result_array = []
            parent_categories_dict = {}

            for preference in preferences:
                parent_category_id = preference['item_category__cat_parent__cat_id'] or 0
                parent_category_name = preference['item_category__cat_parent__cat_name'] or None

                if parent_category_id not in parent_categories_dict:
                    parent_categories_dict[parent_category_id] = {
                        'id': parent_category_id,
                        'title': parent_category_name,
                        'categories': {}
                    }

                category_id = preference['item_category__cat_id'] or 0
                category_name = preference['item_category__cat_name'] or None

                if category_id not in parent_categories_dict[parent_category_id]['categories']:
                    parent_categories_dict[parent_category_id]['categories'][category_id] = {
                        'id': category_id,
                        'title': category_name,
                        'preferences': []
                    }

                preference_obj = {
                    'id': preference['item_id'],
                    'title': preference['item_name']
                }
                parent_categories_dict[parent_category_id]['categories'][category_id]['preferences'].append(preference_obj)

            result_array = list(parent_categories_dict.values())
            return result_array

        except Exception as err:
            logger.error('An error occurred in sidemen items list: %s', str(err), exc_info=True)
            return []
    
    #===========================================================================
    # User wise console options(ADMIN)
    #===========================================================================
    def get_admin_sidemenu_items_list(self):
        try:
            preferences = SideMenuItem.objects.filter(
                smnu_item_status='AC'
            ).values(
                'smnu_item_id', 'smnu_item_name',
                'smnu_item_cat__smnu_cat_id', 'smnu_item_cat__smnu_cat_name',
                'smnu_item_cat__smnu_cat_parent__smnu_cat_id', 'smnu_item_cat__smnu_cat_parent__smnu_cat_name'
            )

            result_array = []
            parent_categories_dict = {}

            for preference in preferences:
                parent_category_id = preference['smnu_item_cat__smnu_cat_parent__smnu_cat_id'] or 0
                parent_category_name = preference['smnu_item_cat__smnu_cat_parent__smnu_cat_name'] or None

                if parent_category_id not in parent_categories_dict:
                    parent_categories_dict[parent_category_id] = {
                        'id': parent_category_id,
                        'title': parent_category_name,
                        'categories': {}
                    }

                category_id = preference['smnu_item_cat__smnu_cat_id'] or 0
                category_name = preference['smnu_item_cat__smnu_cat_name'] or None

                if category_id not in parent_categories_dict[parent_category_id]['categories']:
                    parent_categories_dict[parent_category_id]['categories'][category_id] = {
                        'id': category_id,
                        'title': category_name,
                        'preferences': []
                    }

                preference_obj = {
                    'id': preference['smnu_item_id'],
                    'title': preference['smnu_item_name']
                }
                parent_categories_dict[parent_category_id]['categories'][category_id]['preferences'].append(preference_obj)

            result_array = list(parent_categories_dict.values())
            return result_array

        except Exception as err:
            logger.error('An error occurred in sidemen items list: %s', str(err), exc_info=True)
            return []
    
    #=======================================================================================================
    #    Get Payment Gateway Config details
    #=======================================================================================================
    
    def generateRSAKeys(self):
        key = RSA.generate(1024)
        publickey = key.publickey().exportKey('PEM')
        privatekey = key.exportKey('PEM')
        # print(publickey)
        # print(privatekey)
        return {}
    
    def generateRSAShow(self):
        key = b'-----BEGIN PUBLIC KEY-----\nMIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC9ITaISnuVTdhWW0008bVKqwMF\nEkxBB4dA0svzCuQMmRXCZ9EFP8PL4VVqsju3lNdcpgRa8MzwCPRJ932+M7d6WNPz\nfHoF/nK85//sVQdHCj0rF5PDfvTGOnDeYvN/cdI/cnqQCsSb5ThqO/lr5w+hPuPq\nri1okYc3yE2cWaYHSQIDAQAB\n-----END PUBLIC KEY-----'
        key2 = b'-----BEGIN RSA PRIVATE KEY-----\nMIICXQIBAAKBgQC9ITaISnuVTdhWW0008bVKqwMFEkxBB4dA0svzCuQMmRXCZ9EF\nP8PL4VVqsju3lNdcpgRa8MzwCPRJ932+M7d6WNPzfHoF/nK85//sVQdHCj0rF5PD\nfvTGOnDeYvN/cdI/cnqQCsSb5ThqO/lr5w+hPuPqri1okYc3yE2cWaYHSQIDAQAB\nAoGAFp4ptNvfcqgIFq+9iHbdfOv9pPYeu2ookSaEcHDde+o00XZz50JMao3slqFx\nBc/df311KOECSTRw7oWT+pKZvunAN95ncJpgKdrcprSGM9dMv/Ak9Hsn2Anu6lJ4\nQHTCEIsfWPmS6R/Mk8+lJCrjxWgvVBDevMBz78YK8+DzWo8CQQDSJWijKKsyd3nU\nX1/dZWLBQqMpqMnyzS8rZ/2rmm5j1veDRRucBZmeDiGepUZVtQXrqIxTMLolSxKD\nNIsVAXtXAkEA5mXYjSLwjG0N1ZlYHk0A9qno5PSKhU0Qp+KJ8w3pDtBVwuNV7W9m\nywE0qo8YF9TbP72Ol8e62FQc+Vw542mOXwJBAIdKLiNce1ryMCzZeg4+x2VEUWbw\nk5MNJeD8AgQIWClOq+qHA09fC5cF4f8QyEdFU5pz2GN2a2C3BCQUH7ZWTeECQQCZ\nJbvDXSU+gsL+Z7beNVtdmuWXQ0HMh8R5hCkkaeuwECXhrNGSSUmvyTZj5UgjlzbB\n8NOW6om1gHvd+UL1elXLAkBGjYLMm1D8H3fHtFWcFQQMIMuO7YT+VheeWE7yIWxs\nPKOScBsWAyoQL90ypYlIMtkg29WQgI9HCsIEWciNinlh\n-----END RSA PRIVATE KEY-----'
        
        publickey = RSA.importKey(key)
        privatekey = RSA.importKey(key2)
        
        encryptor = PKCS1_v1_5.new(publickey)
        decryptor = PKCS1_v1_5.new(privatekey)
        
        ciphertext = encryptor.encrypt('encrypt this message'.encode('utf8'))
        encryptedStr = base64.b64encode(ciphertext).decode('ascii')
        # print(encryptedStr)
        
        ciphertext = base64.b64decode(encryptedStr.encode('ascii'))
        plaintext = decryptor.decrypt(ciphertext, b'DECRYPTION FAILED')
        decryptedStr = plaintext.decode('utf8')
        # print(decryptedStr)
    
    def encryptToRSAString(self, reqStr):
        public_key = b'-----BEGIN PUBLIC KEY-----\nMIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC9ITaISnuVTdhWW0008bVKqwMF\nEkxBB4dA0svzCuQMmRXCZ9EFP8PL4VVqsju3lNdcpgRa8MzwCPRJ932+M7d6WNPz\nfHoF/nK85//sVQdHCj0rF5PDfvTGOnDeYvN/cdI/cnqQCsSb5ThqO/lr5w+hPuPq\nri1okYc3yE2cWaYHSQIDAQAB\n-----END PUBLIC KEY-----'
        
        publickey = RSA.importKey(public_key)
        
        encryptor = PKCS1_v1_5.new(publickey)
        ciphertext = encryptor.encrypt(reqStr.encode("utf-8"))
        
        return base64.b64encode(ciphertext).decode('ascii')
    
    def decryptRSAString(self, reqStr):
        try:
            private_key = b'-----BEGIN RSA PRIVATE KEY-----\nMIICXQIBAAKBgQC9ITaISnuVTdhWW0008bVKqwMFEkxBB4dA0svzCuQMmRXCZ9EF\nP8PL4VVqsju3lNdcpgRa8MzwCPRJ932+M7d6WNPzfHoF/nK85//sVQdHCj0rF5PD\nfvTGOnDeYvN/cdI/cnqQCsSb5ThqO/lr5w+hPuPqri1okYc3yE2cWaYHSQIDAQAB\nAoGAFp4ptNvfcqgIFq+9iHbdfOv9pPYeu2ookSaEcHDde+o00XZz50JMao3slqFx\nBc/df311KOECSTRw7oWT+pKZvunAN95ncJpgKdrcprSGM9dMv/Ak9Hsn2Anu6lJ4\nQHTCEIsfWPmS6R/Mk8+lJCrjxWgvVBDevMBz78YK8+DzWo8CQQDSJWijKKsyd3nU\nX1/dZWLBQqMpqMnyzS8rZ/2rmm5j1veDRRucBZmeDiGepUZVtQXrqIxTMLolSxKD\nNIsVAXtXAkEA5mXYjSLwjG0N1ZlYHk0A9qno5PSKhU0Qp+KJ8w3pDtBVwuNV7W9m\nywE0qo8YF9TbP72Ol8e62FQc+Vw542mOXwJBAIdKLiNce1ryMCzZeg4+x2VEUWbw\nk5MNJeD8AgQIWClOq+qHA09fC5cF4f8QyEdFU5pz2GN2a2C3BCQUH7ZWTeECQQCZ\nJbvDXSU+gsL+Z7beNVtdmuWXQ0HMh8R5hCkkaeuwECXhrNGSSUmvyTZj5UgjlzbB\n8NOW6om1gHvd+UL1elXLAkBGjYLMm1D8H3fHtFWcFQQMIMuO7YT+VheeWE7yIWxs\nPKOScBsWAyoQL90ypYlIMtkg29WQgI9HCsIEWciNinlh\n-----END RSA PRIVATE KEY-----'

            privatekey = RSA.importKey(private_key)
            decryptor = PKCS1_v1_5.new(privatekey)
            ciphertext = base64.b64decode(reqStr.encode('ascii'))
            plaintext = decryptor.decrypt(ciphertext, b'DECRYPTION FAILED')
            result = plaintext.decode('utf8')
            # If decryption produced the sentinel, fall back to raw string
            if result == 'DECRYPTION FAILED':
                logger.warning("RSA decryption produced sentinel — returning raw password string")
                return reqStr
            return result
        except Exception as e:
            # Not a valid RSA ciphertext (e.g. plain-text password in dev) — use as-is
            logger.warning(f"RSA decryption failed ({e}), using raw value")
            return reqStr


    def hash_pass(self, password):
        """
        Return the sha256 hash of the password+salt
        """
        # Generate a random salt
        salt = binascii.hexlify(os.urandom(16)).decode()
        
        # Combine password and salt
        salted_password = password + salt

        # Hash the salted password using SHA-256
        hashed_password = hashlib.sha256(salted_password.encode()).hexdigest()

        # Store the salt and hashed password in the model or return it
        # Depending on your use case, you might want to store it in your model
        # or return it to the calling code
        return hashed_password

    def check_password(self, password):
        """
        Check if the provided password matches the stored hashed password
        """
        # Combine provided password with stored salt
        salted_password = password + self.salt

        # Hash the salted password using SHA-256
        hashed_password = hashlib.sha256(salted_password.encode()).hexdigest()

        # Compare with the stored hashed password
        return hashed_password == self.hashed_password

    #===========================================================================
    # This will Return the SHA1 hash of the Given String
    #===========================================================================
    def hash_SHA1(self, word):
        """
        Return the SHA1 hash of the Given String
        """
        h = hashlib.sha1(word.encode())
        return h.hexdigest()
    
    #===========================================================================
    # This will Return the SHA512 hash of the Given String
    #===========================================================================
    def hash_SHA512(self,word):
        
        """
        Return the SHA512 hash of the Given String
        """
        h = hashlib.sha512(word.encode())
        return h.hexdigest()
        

    #===========================================================================
    # This will Return Base64 String of image from given URL
    #===========================================================================
    def get_base64_from(self, url):
        return base64.b64encode(requests.get(url).content)
    
    #===========================================================================
    # This will Return get logistic types
    #===========================================================================
    
    def send_textlocal_sms_transport(self,transport_user_details):
        try:
         
            
            # textlocal_username=sreedhar@evomomentscareers.com
            # TEXTLOCAL_APIKEY=Y4bbuDG2L7A-zrXzT6GjCV9IYFEeX1CZi3ZCJPsKzy
            # TEXTLOCAL_HASH=85059c0baf836ec1c4ad16751fdd45d79ea2ceab4968adfaadd29c52b7acd2e2
            # TEXTLOCAL_SENDER=NIDEMO
            # TEXTLOCAL_COUNTRY=IN
                        
            sms_sender_id = 'NIMFRZ'
            # sms_sender_id = 'NIDEMO'
            sms_api_key = 'NGE3MjU0NDY3OTU1NmE0YTZkNzgzNzQ3NTI1Mjc0MzQ='
            # sms_api_key = 'Y4bbuDG2L7A-zrXzT6GjCV9IYFEeX1CZi3ZCJPsKzy'
            api_key = sms_api_key
            sender_id = sms_sender_id
            base_url = settings.TXTLCL_BASE_URL  # Use the base URL from settings
            message = self.composeSMSText_transport(transport_user_details)
            # message = self.composeSMSTextRegister()

            data = urllib.parse.urlencode({
                'apikey': api_key,
                'numbers': transport_user_details['mobile'],  # Update with actual numbers
                'message': message,
                'sender': sender_id,
                'test': False
            }).encode('utf-8')

            txtlcl_request = urllib.request.Request(base_url)
            f = urllib.request.urlopen(txtlcl_request, data)
            fr = f.read()
            fr = json.loads(fr.decode('utf-8'))

            return Response(fr)

        except Exception as e:
            logger.error('An error occurred in send_textlocal_sms: %s', str(e), exc_info=True)
            return Response({'error': str(e)}, status=500)

    
    #=======================================================================================================
    # Order Delivery Otp
    #=======================================================================================================
    
    def generateSecureFileNameAndSave(self, path, file):
        """ Generate a unique file name and save the file """
        # Combine the MEDIA_ROOT with the provided path
        full_path = os.path.join(settings.MEDIA_ROOT, path)
        # Ensure the directory exists
        os.makedirs(full_path, exist_ok=True)
        # Generate a unique filename
        filename = self.generateUniqueFilename(full_path, file.name)
        # Save the file
        file_path = os.path.join(full_path, filename)
        
        with open(file_path, "wb+") as destination:
            for chunk in file.chunks():
                destination.write(chunk)

        return filename

    def generateUniqueFilename(self, base_path, filename, index=0):
        """ Generate a unique filename by appending a number if the file exists """
        name, ext = os.path.splitext(filename)
        new_filename = f"{name}_{index}{ext}" if index else filename

        if os.path.exists(os.path.join(base_path, new_filename)):
            return self.generateUniqueFilename(base_path, filename, index + 1)
        return new_filename
    
    def generate_otp(self, length=6):
        """Generate a numeric OTP of given length."""
        return ''.join(random.choices(string.digits, k=length))
    
    def send_msg91_sms(self, mobile, otp, template_id ,name="User"):
        try:
            
            base_url = settings.MSG91_BASE_URL
            auth_key = settings.MSG91_AUTH_KEY
            template_id = template_id
            
            payload = json.dumps({
                "OTP": otp,
                "NAME": name
            })

            query_params = urllib.parse.urlencode({
                'template_id': template_id,
                'mobile': mobile,
                'authkey': auth_key
            })

            full_url = f"{base_url}?{query_params}"
            
            headers = {
                'Content-Type': 'application/json'
            }

            req = urllib.request.Request(full_url, data=payload.encode('utf-8'), headers=headers)
            response = urllib.request.urlopen(req)
            response_data = response.read().decode('utf-8')
            
            return Response(json.loads(response_data))

        except Exception as e:
            logger.error('An error occurred in send_msg91_sms: %s', str(e), exc_info=True)
            return Response({'error': str(e)}, status=500)
            
    def amount_in_words(self, amount):
        # Ensure amount is Decimal
        amount = Decimal(amount)
        # Separate Rupees and Paise
        rupees = int(amount)
        paise = int((amount - rupees) * 100)

        if paise > 0:
            words = f"{num2words(rupees, lang='en_IN').title()} Rupees And {num2words(paise, lang='en_IN').title()} Paise Only"
        else:
            words = f"{num2words(rupees, lang='en_IN').title()} Rupees Only"

        return words
    
    def bytes_to_gb(self, value):
        return round(value / (1024 ** 3), 2)
    
    def get_tenant_from_subdomain(self,request):
        host = request.get_host().split(":")[0]  
        tenant = host.split(".")[0]
        return tenant
    
    def get_features(self):
        try:
            
            features = Feature.objects.filter(fetr_status='AC')
            serializer = FeatureSerializer(features, many=True)
            
            result_list = []
            
            for item in serializer.data:
                result_list.append(dict(item))
            return result_list

        except Exception as e:
            return {'error': str(e)}
    
    def get_notifications_count(self, request):
        try:
            user = request.user
            count = Notification.objects.filter(
                notif_global_user=user,
                notif_status__in=[NotificationStatus.PENDING, NotificationStatus.SENT]
            ).count()
            return count
        except Exception as e:
            return 0
    
    def get_tenant_admins(self, tenant):
        """
        For django-tenant-users architecture.
        Returns global users with admin rights for the tenant.
        """
        with schema_context(tenant.schema_name):
            perms = UserTenantPermissions.objects.select_related('profile')

            # Extract global User instances
            users = [perm.profile for perm in perms if perm.profile.is_active]

            return users
        
    def get_packages(self):
        try:
            package = Package.objects.all()
            serializer = gePackageSerializer(package, many=True)
            result_list = []
            
            for item in serializer.data:
                clean_item = {k: v for k, v in item.items() if v is not None}
                result_list.append(clean_item)
                
            return result_list

        except Exception as e:
            return {'error': str(e)}
        
    def check_tenant_user_limit(self, request):
        tenant = request.tenant
       
        with schema_context("public"):
            subscription = (
                TenantSubscription.objects
                .filter(
                    tenant=tenant,
                    status="ACTIVE",
                    start_date__lte=timezone.now(),
                    end_date__gte=timezone.now()
                )
                .select_related("snapshot")
                .first()
            )

        if not subscription:
            return False, "No active subscription."

        snapshot = subscription.snapshot
        max_users = snapshot.max_users_per_event

        if max_users:
            from apps.events.models import EventUser
            current_users = EventUser.objects.filter(is_active=True).count()

            if current_users >= max_users:
                return False, "User limit reached for this package."

        return True, None