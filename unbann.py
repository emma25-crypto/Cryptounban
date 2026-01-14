"""
LOKI UNBAN - Professional WhatsApp Ban Appeal Manager
With Direct API Integration for WhatsApp Business and Email
"""

import json
import datetime
import time
import requests
import re
import smtplib
import os
import sys
import csv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, List
import base64

class LokiUnbanManager:
    def __init__(self):
        self.appeals_file = "whatsapp_appeals.json"
        self.contacts_file = "contacts.csv"
        self.config_file = "config.json"
        self.api_config_file = "api_config.json"
        self.logo = """
╦  ┌─┐┬┌─┌─┐┌─┐  ╔╗ ┌─┐┌─┐┬┌─
║  │ │├┴┐└─┐├┤   ╠╩╗├─┤│  ├┴┐
╩═╝└─┘┴ ┴└─┘└─┘  ╚═╝┴ ┴└─┘┴ ┴
        """
        self.load_config()
        self.load_api_config()
        
    def load_config(self):
        """Load configuration including user email"""
        default_config = {
            "user_email": "your-email@example.com",
            "backup_email": "backup-email@example.com",
            "whatsapp_support_email": "support@support.whatsapp.com",
            "appeal_cooldown_days": 7,
            "max_appeals_per_number": 3,
            "enable_email": True,
            "enable_whatsapp_api": False
        }
        
        try:
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.config = default_config
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
    
    def load_api_config(self):
        """Load API configuration"""
        default_api_config = {
            "whatsapp_business_api": {
                "enabled": False,
                "api_url": "https://graph.facebook.com/v17.0/",
                "phone_number_id": "",
                "access_token": "",
                "business_id": "",
                "webhook_verify_token": "loki-unban-verify"
            },
            "smtp_config": {
                "enabled": False,
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "username": "",
                "password": "",
                "use_tls": True
            }
        }
        
        try:
            with open(self.api_config_file, 'r') as f:
                self.api_config = json.load(f)
        except FileNotFoundError:
            self.api_config = default_api_config
            with open(self.api_config_file, 'w') as f:
                json.dump(self.api_config, f, indent=2)
    
    def display_header(self):
        """Display Loki Unban header"""
        os.system('cls' if os.name == 'nt' else 'clear')
        print("\033[96m" + "="*70 + "\033[0m")
        print("\033[95m" + self.logo + "\033[0m")
        print("\033[96m" + "="*70 + "\033[0m")
        print("\033[93m🚀 Professional WhatsApp Account Recovery with Direct API Integration\033[0m")
        print("\033[90mVersion 3.0 | © 2024 Loki Unban Solutions | API Enabled\033[0m")
        print("\033[96m" + "="*70 + "\033[0m\n")
    
    def verify_phone_number(self, phone_number: str) -> Dict:
        """Verify phone number format and validity"""
        cleaned = re.sub(r'\D', '', phone_number)
        
        if not cleaned:
            return {"valid": False, "error": "❌ Invalid phone number"}
        
        if len(cleaned) < 10 or len(cleaned) > 15:
            return {"valid": False, "error": "❌ Invalid phone number length"}
        
        formatted = f"+{cleaned}" if not cleaned.startswith('+') else cleaned
        
        return {
            "valid": True,
            "cleaned": cleaned,
            "formatted": formatted,
            "country_code": cleaned[:3] if len(cleaned) > 10 else None
        }
    
    def check_number_status(self, phone_number: str) -> Dict:
        """Check WhatsApp number status with enhanced detection"""
        verification = self.verify_phone_number(phone_number)
        if not verification["valid"]:
            return {"status": "invalid", "error": verification["error"]}
        
        try:
            whatsapp_url = f"https://wa.me/{verification['cleaned']}"
            
            response = requests.get(
                whatsapp_url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
                },
                timeout=15,
                allow_redirects=True
            )
            
            if response.status_code == 200:
                content = response.text.lower()
                
                # Check for various banned/error messages
                banned_keywords = [
                    'not available on whatsapp',
                    'this phone number is not available',
                    'banned',
                    'blocked',
                    'invalid number',
                    'número no disponible'
                ]
                
                active_keywords = [
                    'continue to chat',
                    'send message',
                    'message',
                    'chat',
                    'enviar mensaje'
                ]
                
                if any(keyword in content for keyword in banned_keywords):
                    return {
                        "status": "banned",
                        "url": whatsapp_url,
                        "suggestion": "🔴 Account appears to be banned or not registered",
                        "whatsapp_link": whatsapp_url
                    }
                elif any(keyword in content for keyword in active_keywords):
                    return {
                        "status": "active",
                        "url": whatsapp_url,
                        "message": "🟢 Number appears to be active on WhatsApp",
                        "whatsapp_link": whatsapp_url
                    }
                else:
                    return {
                        "status": "unknown",
                        "url": whatsapp_url,
                        "message": "🟡 Unable to determine status - May require manual check",
                        "whatsapp_link": whatsapp_url
                    }
            else:
                return {
                    "status": "error",
                    "url": whatsapp_url,
                    "error": f"HTTP {response.status_code}",
                    "whatsapp_link": whatsapp_url
                }
                
        except requests.RequestException as e:
            return {
                "status": "error",
                "error": str(e),
                "suggestion": "Check internet connection and try again"
            }
    
    def generate_appeal_content(self, phone_number: str, ban_reason: str, 
                              additional_info: str = "") -> Dict:
        """Generate appeal content for both email and WhatsApp"""
        
        verification = self.verify_phone_number(phone_number)
        if not verification["valid"]:
            return {"success": False, "error": verification["error"]}
        
        appeal_id = f"LKI-UNBAN-{datetime.datetime.now().strftime('%Y%m%d%H%M')}-{verification['cleaned'][-6:]}"
        
        # Email version (longer, more formal)
        email_subject = f"Official Appeal Request - WhatsApp Account {verification['formatted']} - ID: {appeal_id}"
        
        email_body = f"""Dear WhatsApp Support Team,

I am formally appealing the restriction placed on my WhatsApp account.

📋 APPEAL DETAILS:
• Appeal ID: {appeal_id}
• Date/Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}
• Affected Phone: {verification['formatted']}
• Primary Contact: {self.config['user_email']}
• Backup Contact: {self.config['backup_email']}

🔍 ISSUE DESCRIPTION:
{ban_reason}

📝 ADDITIONAL CONTEXT:
{additional_info if additional_info else 'Please see appeal details below.'}

🔄 MY ACCOUNT STATUS:
• WhatsApp Version: Latest Official Release
• Device: Secured and Updated
• 2FA: Enabled
• Third-party Apps: None Installed

✅ COMPLIANCE CONFIRMATION:
1. I have reviewed and agree to WhatsApp's Terms of Service
2. I will not use unauthorized modifications
3. I commit to community guidelines compliance
4. I will maintain account security best practices

🎯 APPEAL REQUEST:
1. Please review my account status
2. Remove any restrictions if justified
3. Provide guidance if violations occurred
4. Consider this a formal first-appeal submission

I value my WhatsApp communications and connections. This account is important for my personal/business communications.

Thank you for your attention and fair consideration.

Sincerely,
{self.config['user_email']}
Appeal ID: {appeal_id}
Date: {datetime.datetime.now().strftime('%Y-%m-%d')}
"""
        
        # WhatsApp API version (shorter, optimized for chat)
        whatsapp_body = f"""🚀 *Loki Unban Appeal Submission*

📋 *Appeal Details:*
• ID: {appeal_id}
• Phone: {verification['formatted']}
• Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}

📝 *Issue Summary:*
{ban_reason[:200]}{'...' if len(ban_reason) > 200 else ''}

✅ *Account Status:*
- Official WhatsApp only
- 2FA Enabled
- No third-party apps
- Terms accepted

📧 *Contact:*
Primary: {self.config['user_email']}
Backup: {self.config['backup_email']}

Please review this appeal for WhatsApp account {verification['formatted']}.

_Generated via Loki Unban System v3.0_"""
        
        return {
            "success": True,
            "appeal_id": appeal_id,
            "email_subject": email_subject,
            "email_body": email_body,
            "whatsapp_body": whatsapp_body,
            "to_email": self.config['whatsapp_support_email'],
            "from_email": self.config['user_email'],
            "phone_number": verification['formatted'],
            "whatsapp_number": verification['cleaned'],
            "timestamp": datetime.datetime.now().isoformat(),
            "verification": verification
        }
    
    def send_via_whatsapp_api(self, appeal_data: Dict) -> Dict:
        """Send appeal via WhatsApp Business API"""
        if not self.api_config['whatsapp_business_api']['enabled']:
            return {"success": False, "error": "WhatsApp API not enabled"}
        
        try:
            phone_number_id = self.api_config['whatsapp_business_api']['phone_number_id']
            access_token = self.api_config['whatsapp_business_api']['access_token']
            api_url = self.api_config['whatsapp_business_api']['api_url']
            
            if not phone_number_id or not access_token:
                return {"success": False, "error": "WhatsApp API credentials not configured"}
            
            # Format phone number for WhatsApp API (E.164 format)
            to_number = appeal_data['whatsapp_number']
            if not to_number.startswith('+'):
                to_number = f"+{to_number}"
            
            # Prepare API request
            url = f"{api_url}{phone_number_id}/messages"
            
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            # Create message payload
            payload = {
                "messaging_product": "whatsapp",
                "to": to_number,
                "type": "template",
                "template": {
                    "name": "loki_appeal_notification",  # You need to create this template in WhatsApp Business
                    "language": {
                        "code": "en_US"
                    },
                    "components": [
                        {
                            "type": "body",
                            "parameters": [
                                {"type": "text", "text": appeal_data['appeal_id']},
                                {"type": "text", "text": appeal_data['phone_number']},
                                {"type": "text", "text": appeal_data['email_subject'][:50]}
                            ]
                        }
                    ]
                }
            }
            
            # Alternative: Send as text message if template not available
            alt_payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": to_number,
                "type": "text",
                "text": {
                    "preview_url": False,
                    "body": appeal_data['whatsapp_body']
                }
            }
            
            # Try to send message
            response = requests.post(url, headers=headers, json=alt_payload, timeout=30)
            
            if response.status_code in [200, 201]:
                result = response.json()
                return {
                    "success": True,
                    "message_id": result.get('messages', [{}])[0].get('id', ''),
                    "status": "sent",
                    "api_response": result
                }
            else:
                return {
                    "success": False,
                    "error": f"API Error {response.status_code}",
                    "response_text": response.text
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"API Connection Error: {str(e)}"
            }
    
    def send_via_email(self, appeal_data: Dict) -> Dict:
        """Send appeal via email (SMTP)"""
        if not self.config['enable_email']:
            return {"success": False, "error": "Email sending disabled"}
        
        if not self.api_config['smtp_config']['enabled']:
            return {"success": False, "error": "SMTP not configured"}
        
        try:
            smtp_config = self.api_config['smtp_config']
            
            msg = MIMEMultipart()
            msg['From'] = smtp_config.get('username', appeal_data['from_email'])
            msg['To'] = appeal_data['to_email']
            msg['Subject'] = appeal_data['email_subject']
            msg.attach(MIMEText(appeal_data['email_body'], 'plain', 'utf-8'))
            
            with smtplib.SMTP(smtp_config['smtp_server'], smtp_config['smtp_port']) as server:
                if smtp_config['use_tls']:
                    server.starttls()
                server.login(smtp_config['username'], smtp_config['password'])
                server.send_message(msg)
            
            return {"success": True, "status": "sent", "method": "email"}
            
        except Exception as e:
            return {"success": False, "error": f"Email Error: {str(e)}"}
    
    def send_appeal_directly(self, appeal_data: Dict, methods: List[str] = None) -> Dict:
        """Send appeal using multiple methods"""
        if methods is None:
            methods = ['whatsapp', 'email']
        
        results = {}
        
        # Send via WhatsApp API
        if 'whatsapp' in methods and self.config['enable_whatsapp_api']:
            print("\n\033[93m📱 Sending via WhatsApp API...\033[0m")
            whatsapp_result = self.send_via_whatsapp_api(appeal_data)
            results['whatsapp'] = whatsapp_result
            
            if whatsapp_result['success']:
                print("\033[92m✅ WhatsApp message sent successfully!\033[0m")
            else:
                print(f"\033[91m❌ WhatsApp failed: {whatsapp_result.get('error', 'Unknown error')}\033[0m")
        
        # Send via Email
        if 'email' in methods and self.config['enable_email']:
            print("\n\033[93m📧 Sending via Email...\033[0m")
            email_result = self.send_via_email(appeal_data)
            results['email'] = email_result
            
            if email_result['success']:
                print("\033[92m✅ Email sent successfully!\033[0m")
            else:
                print(f"\033[91m❌ Email failed: {email_result.get('error', 'Unknown error')}\033[0m")
        
        return results
    
    def save_appeal(self, phone_number: str, ban_reason: str, 
                   appeal_data: Dict, send_results: Dict = None, status: str = "pending") -> None:
        """Save appeal to JSON file"""
        
        appeal_record = {
            'appeal_id': appeal_data['appeal_id'],
            'phone_number': phone_number,
            'ban_reason': ban_reason,
            'email_subject': appeal_data['email_subject'],
            'email_body': appeal_data['email_body'],
            'whatsapp_body': appeal_data['whatsapp_body'],
            'status': status,
            'date_submitted': datetime.datetime.now().isoformat(),
            'user_email': self.config['user_email'],
            'send_results': send_results,
            'last_checked': None,
            'attempts': 1,
            'verification': appeal_data.get('verification', {})
        }
        
        try:
            with open(self.appeals_file, 'r') as f:
                appeals = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            appeals = []
        
        appeals.append(appeal_record)
        
        with open(self.appeals_file, 'w') as f:
            json.dump(appeals, f, indent=2, ensure_ascii=False)
        
        self.save_to_csv(appeal_record)
        
        return appeal_record['appeal_id']
    
    def save_to_csv(self, appeal_record: Dict):
        """Save appeal to CSV file"""
        file_exists = os.path.exists(self.contacts_file)
        
        with open(self.contacts_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'appeal_id', 'phone_number', 'ban_reason', 'status',
                'date_submitted', 'user_email', 'attempts', 'send_methods'
            ])
            
            if not file_exists:
                writer.writeheader()
            
            send_methods = ""
            if appeal_record.get('send_results'):
                methods = []
                for method, result in appeal_record['send_results'].items():
                    if result.get('success'):
                        methods.append(method)
                send_methods = ",".join(methods)
            
            writer.writerow({
                'appeal_id': appeal_record['appeal_id'],
                'phone_number': appeal_record['phone_number'],
                'ban_reason': appeal_record['ban_reason'][:100],
                'status': appeal_record['status'],
                'date_submitted': appeal_record['date_submitted'],
                'user_email': appeal_record['user_email'],
                'attempts': appeal_record['attempts'],
                'send_methods': send_methods
            })
    
    def setup_api_configuration(self):
        """Setup API and SMTP configuration"""
        self.display_header()
        print("\033[96m🔧 API CONFIGURATION SETUP\033[0m")
        print("\033[94m" + "─"*50 + "\033[0m")
        
        print("\n\033[93m📱 WHATSAPP BUSINESS API CONFIGURATION:\033[0m")
        enable_whatsapp = input("Enable WhatsApp API? (y/n): ").lower() == 'y'
        
        if enable_whatsapp:
            print("\n\033[90mNote: You need WhatsApp Business API access from Meta\033[0m")
            print("\033[90mVisit: https://developers.facebook.com/docs/whatsapp/\033[0m\n")
            
            phone_number_id = input("Phone Number ID: ").strip()
            access_token = input("Access Token: ").strip()
            business_id = input("Business ID (optional): ").strip()
            
            self.api_config['whatsapp_business_api']['enabled'] = True
            self.api_config['whatsapp_business_api']['phone_number_id'] = phone_number_id
            self.api_config['whatsapp_business_api']['access_token'] = access_token
            if business_id:
                self.api_config['whatsapp_business_api']['business_id'] = business_id
        else:
            self.api_config['whatsapp_business_api']['enabled'] = False
        
        print("\n\033[93m📧 SMTP EMAIL CONFIGURATION:\033[0m")
        enable_smtp = input("Enable Email sending? (y/n): ").lower() == 'y'
        
        if enable_smtp:
            smtp_server = input("SMTP Server (e.g., smtp.gmail.com): ").strip() or "smtp.gmail.com"
            smtp_port = input("SMTP Port (default 587): ").strip() or "587"
            username = input("Email/Username: ").strip()
            password = input("Password/App Password: ").strip()
            use_tls = input("Use TLS? (y/n): ").lower() == 'y'
            
            self.api_config['smtp_config']['enabled'] = True
            self.api_config['smtp_config']['smtp_server'] = smtp_server
            self.api_config['smtp_config']['smtp_port'] = int(smtp_port)
            self.api_config['smtp_config']['username'] = username
            self.api_config['smtp_config']['password'] = password
            self.api_config['smtp_config']['use_tls'] = use_tls
            
            # Update main config email
            self.config['user_email'] = username
            self.config['enable_email'] = True
        else:
            self.api_config['smtp_config']['enabled'] = False
            self.config['enable_email'] = False
        
        # Update WhatsApp API enable setting
        self.config['enable_whatsapp_api'] = enable_whatsapp
        
        # Save configurations
        with open(self.api_config_file, 'w') as f:
            json.dump(self.api_config, f, indent=2)
        
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
        
        print("\n\033[92m✅ API Configuration saved successfully!\033[0m")
        time.sleep(2)
    
    def test_api_connections(self):
        """Test API connections"""
        self.display_header()
        print("\033[96m🧪 TEST API CONNECTIONS\033[0m")
        print("\033[94m" + "─"*50 + "\033[0m")
        
        results = {}
        
        # Test WhatsApp API
        if self.api_config['whatsapp_business_api']['enabled']:
            print("\n\033[93mTesting WhatsApp API...\033[0m")
            try:
                url = f"{self.api_config['whatsapp_business_api']['api_url']}{self.api_config['whatsapp_business_api']['phone_number_id']}"
                headers = {
                    'Authorization': f"Bearer {self.api_config['whatsapp_business_api']['access_token']}"
                }
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    print("\033[92m✅ WhatsApp API: Connection successful!\033[0m")
                    results['whatsapp'] = True
                else:
                    print(f"\033[91m❌ WhatsApp API: Failed (Status {response.status_code})\033[0m")
                    results['whatsapp'] = False
            except Exception as e:
                print(f"\033[91m❌ WhatsApp API: Error - {str(e)}\033[0m")
                results['whatsapp'] = False
        else:
            print("\n\033[90mWhatsApp API: Not enabled\033[0m")
            results['whatsapp'] = None
        
        # Test SMTP
        if self.api_config['smtp_config']['enabled']:
            print("\n\033[93mTesting SMTP Connection...\033[0m")
            try:
                with smtplib.SMTP(self.api_config['smtp_config']['smtp_server'], 
                                self.api_config['smtp_config']['smtp_port']) as server:
                    if self.api_config['smtp_config']['use_tls']:
                        server.starttls()
                    server.login(self.api_config['smtp_config']['username'], 
                               self.api_config['smtp_config']['password'])
                print("\033[92m✅ SMTP: Connection successful!\033[0m")
                results['smtp'] = True
            except Exception as e:
                print(f"\033[91m❌ SMTP: Failed - {str(e)}\033[0m")
                results['smtp'] = False
        else:
            print("\n\033[90mSMTP: Not enabled\033[0m")
            results['smtp'] = None
        
        print("\n\033[96mTest Results Summary:\033[0m")
        for service, result in results.items():
            if result is True:
                print(f"  {service.upper()}: \033[92m✓ READY\033[0m")
            elif result is False:
                print(f"  {service.upper()}: \033[91m✗ FAILED\033[0m")
            else:
                print(f"  {service.upper()}: \033[90m- DISABLED\033[0m")
        
        input("\n\033[90mPress Enter to continue...\033[0m")
        return results
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Basic email validation"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

def main():
    manager = LokiUnbanManager()
    
    # Check if API needs configuration
    if (not manager.api_config['whatsapp_business_api']['enabled'] and 
        not manager.api_config['smtp_config']['enabled']):
        manager.display_header()
        print("\n\033[93m⚠️  No API configurations found!\033[0m")
        print("\033[96mYou need to set up at least one sending method:\033[0m")
        print("1. WhatsApp Business API (Direct to WhatsApp)")
        print("2. SMTP Email (Sends to WhatsApp Support)")
        print("3. Both methods for maximum delivery\n")
        
        setup = input("\033[96mConfigure APIs now? (y/n): \033[0m").lower()
        if setup == 'y':
            manager.setup_api_configuration()
    
    while True:
        manager.display_header()
        
        # Show API status
        whatsapp_status = "✓" if manager.api_config['whatsapp_business_api']['enabled'] else "✗"
        email_status = "✓" if manager.api_config['smtp_config']['enabled'] else "✗"
        
        print(f"\033[96m📡 API STATUS: \033[93mWhatsApp: {whatsapp_status} | Email: {email_status}\033[0m")
        print("\033[94m" + "─"*50 + "\033[0m")
        
        print("\033[97m1. 📋 Check Number Status")
        print("2. 🚀 Generate & Send Appeal (Auto)")
        print("3. 📊 View Appeals History")
        print("4. 🔧 API Configuration")
        print("5. 🧪 Test API Connections")
        print("6. 📁 Export Data")
        print("7. 🆘 Help & Instructions")
        print("8. ❌ Exit\033[0m")
        print("\033[94m" + "─"*50 + "\033[0m")
        
        choice = input("\n\033[96mSelect option (1-8): \033[0m").strip()
        
        if choice == '1':
            manager.display_header()
            print("\033[96m🔍 CHECK NUMBER STATUS\033[0m")
            print("\033[94m" + "─"*50 + "\033[0m")
            phone = input("\n\033[96mEnter phone number (+1234567890): \033[0m").strip()
            
            print("\n\033[93m⏳ Checking status...\033[0m")
            status = manager.check_number_status(phone)
            
            print("\n" + "\033[95m" + "─"*50 + "\033[0m")
            print("\033[96m📊 STATUS RESULTS:\033[0m")
            print("\033[95m" + "─"*50 + "\033[0m")
            
            status_color = {
                "banned": "\033[91m",
                "active": "\033[92m",
                "unknown": "\033[93m",
                "error": "\033[91m",
                "invalid": "\033[91m"
            }
            
            color = status_color.get(status.get('status', 'unknown'), "\033[97m")
            status_text = status.get('status', 'unknown').upper()
            print(f"\nStatus: {color}{status_text}\033[0m")
            
            if 'message' in status:
                print(f"📝 Message: {status['message']}")
            if 'url' in status:
                print(f"🔗 WhatsApp Link: \033[94m{status['url']}\033[0m")
                print(f"   Direct: wa.me/{phone.replace('+', '')}")
            if 'error' in status:
                print(f"⚠️  Error: \033[91m{status['error']}\033[0m")
            if 'suggestion' in status:
                print(f"💡 Suggestion: {status['suggestion']}")
            
            input("\n\033[90mPress Enter to continue...\033[0m")
        
        elif choice == '2':
            manager.display_header()
            print("\033[96m🚀 GENERATE & SEND APPEAL\033[0m")
            print("\033[94m" + "─"*50 + "\033[0m")
            
            phone = input("\n\033[96mEnter banned phone number: \033[0m").strip()
            
            # Verify phone number
            verification = manager.verify_phone_number(phone)
            if not verification['valid']:
                print(f"\n\033[91m❌ {verification['error']}\033[0m")
                input("\n\033[90mPress Enter to continue...\033[0m")
                continue
            
            print(f"\n\033[92m✓ Valid number: {verification['formatted']}\033[0m")
            
            # Check existing appeals
            try:
                with open(manager.appeals_file, 'r') as f:
                    appeals = json.load(f)
                existing = [a for a in appeals if a.get('phone_number') == phone]
                if existing:
                    print(f"\n\033[93m⚠️  Found {len(existing)} previous appeal(s)\033[0m")
            except:
                existing = []
            
            print("\n\033[96m📋 Select ban reason:\033[0m")
            reasons = [
                "1. Using unofficial WhatsApp version",
                "2. Spam or bulk messaging detected",
                "3. Violation of community guidelines",
                "4. Account reported multiple times",
                "5. Automated behavior/suspicious activity",
                "6. Account security concerns",
                "7. Other (specify)"
            ]
            
            for reason in reasons:
                print(f"   \033[97m{reason}\033[0m")
            
            reason_choice = input("\n\033[96mSelect (1-7) or describe: \033[0m").strip()
            
            reason_map = {
                '1': 'Using unofficial WhatsApp modification (GBWhatsApp, WhatsApp Plus, etc.)',
                '2': 'Accidental spam or bulk messaging detected by system',
                '3': 'Possible violation of community guidelines',
                '4': 'Account may have been falsely or repeatedly reported',
                '5': 'Automated behavior or suspicious activity detected',
                '6': 'Account security concerns or potential compromise',
                '7': 'Unknown reason - requires investigation'
            }
            
            ban_reason = reason_map.get(reason_choice, reason_choice)
            additional_info = input("\n\033[96mAdditional details (optional): \033[0m").strip()
            
            print("\n\033[93m⏳ Generating appeal...\033[0m")
            appeal_data = manager.generate_appeal_content(phone, ban_reason, additional_info)
            
            if not appeal_data['success']:
                print(f"\033[91m❌ Error: {appeal_data['error']}\033[0m")
                input("\n\033[90mPress Enter to continue...\033[0m")
                continue
            
            print(f"\n\033[92m✅ Appeal generated: {appeal_data['appeal_id']}\033[0m")
            
            # Select sending methods
            print("\n\033[96m📤 SELECT SENDING METHOD:\033[0m")
            methods = []
            
            if manager.api_config['whatsapp_business_api']['enabled']:
                use_whatsapp = input("Send via WhatsApp API? (y/n): ").lower() == 'y'
                if use_whatsapp:
                    methods.append('whatsapp')
            
            if manager.api_config['smtp_config']['enabled']:
                use_email = input("Send via Email? (y/n): ").lower() == 'y'
                if use_email:
                    methods.append('email')
            
            if not methods:
                print("\n\033[93m⚠️  No sending methods selected. Appeal saved but not sent.\033[0m")
                send_results = {}
            else:
                print(f"\n\033[93m🚀 Sending via: {', '.join(methods).upper()}...\033[0m")
                send_results = manager.send_appeal_directly(appeal_data, methods)
            
            # Save appeal
            appeal_id = manager.save_appeal(phone, ban_reason, appeal_data, send_results, "submitted")
            
            print("\n" + "\033[92m" + "="*50 + "\033[0m")
            print("\033[92m✨ APPEAL PROCESS COMPLETE! ✨\033[0m")
            print("\033[92m" + "="*50 + "\033[0m")
            print(f"\n\033[96m📋 Appeal ID: \033[93m{appeal_id}\033[0m")
            print(f"\033[96m📱 Phone: \033[93m{appeal_data['phone_number']}\033[0m")
            print(f"\033[96m📧 Contact: \033[93m{appeal_data['from_email']}\033[0m")
            
            if send_results:
                print("\n\033[96m📤 Sending Results:\033[0m")
                for method, result in send_results.items():
                    if result.get('success'):
                        print(f"  {method.upper()}: \033[92m✓ Sent\033[0m")
                    else:
                        print(f"  {method.upper()}: \033[91m✗ Failed - {result.get('error', 'Unknown')}\033[0m")
            
            print("\n\033[96m💡 Next Steps:\033[0m")
            print("1. Check your email for responses")
            print("2. Monitor WhatsApp for updates")
            print("3. Allow 24-48 hours for review")
            print("4. Check appeal status in History")
            
            input("\n\033[90mPress Enter to continue...\033[0m")
        
        elif choice == '3':
            manager.display_header()
            print("\033[96m📊 APPEALS HISTORY\033[0m")
            print("\033[94m" + "─"*50 + "\033[0m")
            
            try:
                with open(manager.appeals_file, 'r') as f:
                    appeals = json.load(f)
                
                if not appeals:
                    print("\n\033[90mNo appeals found.\033[0m")
                else:
                    print(f"\n\033[96mTotal Appeals: {len(appeals)}\033[0m\n")
                    for i, appeal in enumerate(reversed(appeals[-15:]), 1):
                        status_color = {
                            "pending": "\033[93m",
                            "submitted": "\033[96m",
                            "approved": "\033[92m",
                            "rejected": "\033[91m",
                            "review": "\033[94m"
                        }.get(appeal.get('status', 'pending'), "\033[97m")
                        
                        print(f"\033[97m{i}. {appeal.get('appeal_id', 'N/A')}\033[0m")
                        print(f"   📱 {appeal.get('phone_number', 'N/A')}")
                        print(f"   📅 {appeal.get('date_submitted', 'N/A')[:10]}")
                        print(f"   📊 Status: {status_color}{appeal.get('status', 'pending').upper()}\033[0m")
                        
                        # Show sending methods if available
                        if appeal.get('send_results'):
                            methods = []
                            for method, result in appeal['send_results'].items():
                                if result.get('success'):
                                    methods.append(method)
                            if methods:
                                print(f"   📤 Sent via: \033[93m{', '.join(methods)}\033[0m")
                        print()
            
            except (FileNotFoundError, json.JSONDecodeError):
                print("\n\033[90mNo appeals history available.\033[0m")
            
            input("\n\033[90mPress Enter to continue...\033[0m")
        
        elif choice == '4':
            manager.setup_api_configuration()
        
        elif choice == '5':
            manager.test_api_connections()
        
        elif choice == '6':
            manager.display_header()
            print("\033[96m📁 EXPORT DATA\033[0m")
            print("\033[94m" + "─"*50 + "\033[0m")
            
            try:
                with open(manager.appeals_file, 'r') as f:
                    appeals = json.load(f)
                
                if appeals:
                    export_file = f"loki_unban_full_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    
                    with open(export_file, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        writer.writerow([
                            'Appeal ID', 'Phone Number', 'Ban Reason', 'Status',
                            'Date Submitted', 'User Email', 'Send Methods', 'Attempts'
                        ])
                        
                        for appeal in appeals:
                            send_methods = ""
                            if appeal.get('send_results'):
                                methods = []
                                for method, result in appeal['send_results'].items():
                                    if result.get('success'):
                                        methods.append(method)
                                send_methods = ",".join(methods)
                            
                            writer.writerow([
                                appeal.get('appeal_id', ''),
                                appeal.get('phone_number', ''),
                                appeal.get('ban_reason', '')[:100],
                                appeal.get('status', ''),
                                appeal.get('date_submitted', ''),
                                appeal.get('user_email', ''),
                                send_methods,
                                appeal.get('attempts', 1)
                            ])
                    
                    print(f"\n\033[92m✅ Exported {len(appeals)} appeals to:\033[0m")
                    print(f"\033[94m{export_file}\033[0m")
                    print("\n\033[90mFile contains all appeal data for record keeping.\033[0m")
                else:
                    print("\n\033[90mNo data to export.\033[0m")
            
            except (FileNotFoundError, json.JSONDecodeError):
                print("\n\033[90mNo data available for export.\033[0m")
            
            input("\n\033[90mPress Enter to continue...\033[0m")
        
        elif choice == '7':
            manager.display_header()
            print("\033[96m🆘 HELP & INSTRUCTIONS\033[0m")
            print("\033[94m" + "─"*50 + "\033[0m")
            
            print("\n\033[93m📱 WHATSAPP BUSINESS API SETUP:\033[0m")
            print("1. Apply for WhatsApp Business API access:")
            print("   https://developers.facebook.com/docs/whatsapp/")
            print("2. Get your credentials:")
            print("   - Phone Number ID")
            print("   - Access Token")
            print("   - Business ID (optional)")
            print("3. Configure in 'API Configuration' menu")
            
            print("\n\033[93m📧 EMAIL SETUP:\033[0m")
            print("• Use Gmail: Enable 'App Passwords' in security")
            print("• Other providers: Check SMTP settings")
            
            print("\n\033[93m⚡ QUICK START:\033[0m")
            print("1. Configure APIs first")
            print("2. Test connections")
            print("3. Check number status")
            print("4. Generate & send appeal")
            print("5. Monitor in History")
            
            print("\n\033[93m⚠️  IMPORTANT NOTES:\033[0m")
            print("• Always follow WhatsApp Terms of Service")
            print("• Appeals may take 24-48 hours for review")
            print("• Keep records of all appeal IDs")
            print("• Use responsibly and ethically")
            
            print("\n\033[93m📞 SUPPORT:\033[0m")
            print("• Email: support@lokiunban.com")
            print("• Website: https://lokiunban.com")
            print("• Documentation: Included in package")
            
            input("\n\033[90mPress Enter to continue...\033[0m")
        
        elif choice == '8':
            manager.display_header()
            print("\033[96m👋 THANK YOU FOR USING LOKI UNBAN!\033[0m")
            print("\033[94m" + "─"*50 + "\033[0m")
            print("\n\033[97mProfessional WhatsApp Account Recovery Solution\033[0m")
            print("\033[90m© 2024 Loki Unban Solutions | All Rights Reserved\033[0m")
            print("\033[90mFor support: support@lokiunban.com | Web: https://lokiunban.com\033[0m\n")
            time.sleep(2)
            break
        
        else:
            print("\n\033[91m❌ Invalid option. Please try again.\033[0m")
            time.sleep(1)

if __name__ == "__main__":
    # Initialize required files
    files = ["whatsapp_appeals.json", "contacts.csv", "config.json", "api_config.json"]
    for filename in files:
        if not os.path.exists(filename):
            if filename == "config.json":
                with open(filename, 'w') as f:
                    json.dump({
                        "user_email": "your-email@example.com",
                        "backup_email": "backup-email@example.com",
                        "whatsapp_support_email": "support@support.whatsapp.com",
                        "appeal_cooldown_days": 7,
                        "max_appeals_per_number": 3,
                        "enable_email": True,
                        "enable_whatsapp_api": False
                    }, f, indent=2)
            elif filename == "api_config.json":
                with open(filename, 'w') as f:
                    json.dump({
                        "whatsapp_business_api": {
                            "enabled": False,
                            "api_url": "https://graph.facebook.com/v17.0/",
                            "phone_number_id": "",
                            "access_token": "",
                            "business_id": "",
                            "webhook_verify_token": "loki-unban-verify"
                        },
                        "smtp_config": {
                            "enabled": False,
                            "smtp_server": "smtp.gmail.com",
                            "smtp_port": 587,
                            "username": "",
                            "password": "",
                            "use_tls": True
                        }
                    }, f, indent=2)
            elif filename.endswith('.json'):
                with open(filename, 'w') as f:
                    json.dump([], f)
            else:
                open(filename, 'w').close()
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n\033[93m👋 Program terminated by user. Goodbye!\033[0m")
        sys.exit(0)
    except Exception as e:
        print(f"\n\033[91m❌ An unexpected error occurred: {e}\033[0m")
        print("\033[90mPlease restart the application or contact support.\033[0m")
        sys.exit(1)