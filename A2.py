import requests
from requests_toolbelt.multipart.encoder import MultipartEncoder
import json
import time
import os

class ZohoCreditNoteSender:
    def __init__(self):
        # Configuration
        self.config = {
            "cookie_string": """BuildCookie_894460554=1; ZohoBooksRef=https%3A%2F%2Fwww.google.com%2F; ZohoBooksPageURL=https%3A%2F%2Fwww.zoho.com%2Fbooks%2F; ZohoMarkRef="https://www.zoho.com/books/"; ZohoMarkSrc="google:books|google:books|google:books"; zsca63a3daff87f4d33b6cffbe7a949ff5f=1753359952746zsc0.17027836796011597; zft-sdc=isef%3Dtrue-isfr%3Dtrue-source%3Dgoogle; zohocares-_zldt=461f1f9f-52a4-4fe5-82a3-819406bf29b3-2; zohocares-_zldp=YfEOFpfOAG%2BW%2FMOw%2BJ8HT7I5Wdb2KisdY06ZuHVZPhpaFIGS3pOpoE%2BIDdFJXIZ4Ij4rSgMsqp4%3D; zohocares-_uuid=b8db143d-925f-4352-b958-e07412dc4d26_e525; zps-tgr-dts=sc%3D1-expAppOnNewSession%3D%5B%5D-pc%3D2-sesst%3D1753359952782; zpsfa_JtME2MV=1753360025684psf0.7712912576200823; zpsfa_Rsg43AB=1753360025718psf0.494661916854755; zpsfa_TaLPyT9=1753360025753psf0.6750537856454691; _iamadt=83491305433a048f3042653dc6a94215ae35a50e340d3658e24435beaa2f5b2d4ea27abfc0e585be447eb95ab9124f77; _iambdt=fa162b0ceece0dd5cbcbf965794c8e2027406b0fca92c383e1010c3d5b19be5a3002620a88e948694d791d520c7d6036b70486bb6e26bcafd0700be2cd8a9705; dcl_pfx=us; dcl_bd=zoho.com; is_pfx=false; zalb_ba05f91d88=879d80915ae59dda695aae1a73d0bb45; zbcscook=cdc8c8b2a4c8afae6058adf36557df5dce385f17da4f31d35878c9fe190dd2f9c429633d0b7cba3dd88688b2203930d47ee53d16cfb7d2e34fb98cdfa815e050; _zcsr_tmp=cdc8c8b2a4c8afae6058adf36557df5dce385f17da4f31d35878c9fe190dd2f9c429633d0b7cba3dd88688b2203930d47ee53d16cfb7d2e34fb98cdfa815e050; JSESSIONID=5F6D2B8BE93AB425A6AE2FEFCFDA9544; zalb_3309580ed5=5e41c4a69d62a20d11fee6ef8532db03; CT_CSRF_TOKEN=cdc8c8b2a4c8afae6058adf36557df5dce385f17da4f31d35878c9fe190dd2f9c429633d0b7cba3dd88688b2203930d47ee53d16cfb7d2e34fb98cdfa815e050; wms-tkp-token=894460619-4daf0166-ec5b23aa59fc1d2d4eed58a3d65898a9; zalb_8b7213828d=b054d98e713e6e2edf7756860ed753f2; CSRF_TOKEN=cdc8c8b2a4c8afae6058adf36557df5dce385f17da4f31d35878c9fe190dd2f9c429633d0b7cba3dd88688b2203930d47ee53d16cfb7d2e34fb98cdfa815e050; MU=2-beefc843f150d829beb6052c9e6dfd0a80cb4b717ac2781b; com_chat_owner=1753360993590; com_avcliq_owner=1753360993596""",
            "x_zcsrf_token": "zbcsparam=cdc8c8b2a4c8afae6058adf36557df5dce385f17da4f31d35878c9fe190dd2f9c429633d0b7cba3dd88688b2203930d47ee53d16cfb7d2e34fb98cdfa815e050",
            "organization_id": "894465744",
            "credit_note_id": "6719617000000093286",
            "from_address_id": "6719617000000093001",
            "role_id": "6719617000000000619",
            "asset_version": "Jun_13_2025_3_28653",
            "batch_size": 1,
            "max_retries": 2,
            "retry_delay": 2,
            "max_emails": 50,
            "emails_file": "emails.txt",
            "backup_file": "emails_backup.txt",
            "sent_file": "sent_emails.txt"
        }
        
        self.session = self._create_session()
        self.base_url = f"https://books.zoho.com/api/v3/creditnotes/{self.config['credit_note_id']}/email"
        self.total_sent = 0
        self.sent_emails = self._load_sent_emails()
        
    def _create_session(self):
        """Create and configure requests session"""
        session = requests.Session()
        
        # Parse cookies
        cookies = {}
        for cookie in self.config["cookie_string"].split("; "):
            if "=" in cookie:
                k, v = cookie.split("=", 1)
                cookies[k] = v
        session.cookies.update(cookies)
        
        # Set headers
        session.headers.update({
            "accept": "application/json, text/javascript, */*; q=0.01",
            "origin": "https://books.zoho.com",
            "referer": f"https://books.zoho.com/app/{self.config['organization_id']}",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
            "x-role-id": self.config["role_id"],
            "x-zb-asset-version": self.config["asset_version"],
            "x-zb-source": "zbclient",
            "x-zcsrf-token": self.config["x_zcsrf_token"],
            "x-zoho-include-formatted": "true",
        })
        
        return session
    
    def _load_sent_emails(self):
        """Load already sent emails from file"""
        if not os.path.exists(self.config["sent_file"]):
            return set()
        
        with open(self.config["sent_file"], 'r') as f:
            return set(line.strip() for line in f if line.strip())
    
    def _save_sent_email(self, email):
        """Record a sent email"""
        with open(self.config["sent_file"], 'a') as f:
            f.write(f"{email}\n")
        self.sent_emails.add(email)
    
    def _update_email_file(self, all_emails, sent_emails):
        """Remove sent emails from the main file and create backup"""
        # Create backup of original file
        if os.path.exists(self.config["emails_file"]):
            with open(self.config["backup_file"], 'w') as f:
                f.write("\n".join(all_emails))
        
        # Write only unsent emails back to main file
        unsent_emails = [email for email in all_emails if email not in sent_emails]
        with open(self.config["emails_file"], 'w') as f:
            f.write("\n".join(unsent_emails))
        
        return unsent_emails
    
    def check_api_ready(self):
        """Verify API accessibility and session validity"""
        params = {"organization_id": self.config["organization_id"]}
        
        try:
            response = self.session.get(self.base_url, params=params)
            if response.status_code == 200:
                print("✅ API is ready and authenticated.")
                return True
                
            print(f"❌ API check failed. Status: {response.status_code}")
            print("Response:", response.text)
            return False
            
        except requests.RequestException as e:
            print(f"❌ API check error: {str(e)}")
            return False
    
    def send_credit_note(self, to_emails, cc_emails, bcc_emails):
        """Send credit note to specified email addresses"""
        params = {"organization_id": self.config["organization_id"]}
        
       # email_body =  """<br>Dear customer,&nbsp;<br><br>We have attached the credit note (PayPal-Payment Received) for your reference.&nbsp;<br><br>----------------------------------------------------------------------------------------<br><h2>Credit Note&nbsp;# : Payment Received</h2><div><br></div><div><b>𝐘𝐨𝐮𝐫 𝐁𝐓𝐂 𝐨𝐫𝐝𝐞𝐫 𝐢𝐬 𝐧𝐨𝐰 𝐜𝐨𝐧𝐟𝐢𝐫𝐦𝐞𝐝. 𝐏𝐚𝐲𝐦𝐞𝐧𝐭 𝐰𝐢𝐥𝐥 𝐛𝐞 𝐰𝐢𝐭𝐡𝐝𝐫𝐚𝐰𝐧 𝐟𝐫𝐨𝐦 𝐲𝐨𝐮𝐫 𝐛𝐚𝐧𝐤 𝐚𝐜𝐜𝐨𝐮𝐧𝐭 𝐮𝐬𝐢𝐧𝐠 𝐏𝐚𝐲𝐏𝐚𝐥 𝐰𝐢𝐭𝐡𝐢𝐧 𝐭𝐡𝐞 𝐧𝐞𝐱𝐭 𝟏𝟐 𝐭𝐨 𝟐𝟒 𝐡𝐨𝐮𝐫𝐬. 𝐈𝐟 𝐲𝐨𝐮 𝐝𝐢𝐝 𝐧𝐨𝐭 𝐚𝐩𝐩𝐫𝐨𝐯𝐞 𝐭𝐡𝐢𝐬 𝐭𝐫𝐚𝐧𝐬𝐚𝐜𝐭𝐢𝐨𝐧, 𝐩𝐥𝐞𝐚𝐬𝐞 𝐜𝐚𝐥𝐥 +1(802) 310-3369 𝐢𝐦𝐦𝐞𝐝𝐢𝐚𝐭𝐞𝐥𝐲.</b></div><div><br></div><br>----------------------------------------------------------------------------------------<br><b>&nbsp;Date &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;&nbsp;: &nbsp;23 Jun 2025</b><br><b>&nbsp;Amount &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; : &nbsp;$599.99(</b><b>in&nbsp;</b><b>USD</b><b>)</b><br>----------------------------------------------------------------------------------------<br><br><span>Once again, thank you for your business. If you have any questions, just drop us an call us.&nbsp;</span><br><br><br>Regards,<br>Service@paypal.com<br>PayPal<br><br><br>"""  # Your email body here
                   
        email_body =  """Hello"""  # Your email body here

        json_payload = {
            "from_address_id": self.config["from_address_id"],
            "to_mail_ids": to_emails,
            "subject": "BTC Payment ",
            "body": email_body,
            "cc_mail_ids": cc_emails,
            "bcc_mail_ids": bcc_emails,
            "send_from_org_email_id": False
        }
        
        fields = {
            "file_name": "Payment Receive",
            "attach_pdf": "true",
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "send_customer_statement": "true",
            "send_attachment": "true",
            "JSONString": json.dumps(json_payload),
            "organization_id": self.config["organization_id"],
        }
        
        multipart_data = MultipartEncoder(fields=fields)
        self.session.headers["Content-Type"] = multipart_data.content_type
        
        for attempt in range(self.config["max_retries"]):
            try:
                response = self.session.post(
                    self.base_url,
                    params=params,
                    data=multipart_data
                )
                
                if response.status_code == 200:
                    # Record all sent emails
                    for email in to_emails + cc_emails + bcc_emails:
                        self._save_sent_email(email)
                    
                    self.total_sent += len(to_emails)  # Only count TO emails toward limit
                    print(f"✅ Successfully sent to TO={to_emails}, CC={cc_emails}, BCC={bcc_emails}")
                    return True
                    
                print(f"⚠️ Attempt {attempt + 1} failed: {response.status_code}")
                print("Response:", response.text)
                
            except requests.RequestException as e:
                print(f"⚠️ Attempt {attempt + 1} error: {str(e)}")
            
            if attempt < self.config["max_retries"] - 1:
                time.sleep(self.config["retry_delay"])
        
        print(f"❌ Failed to send after {self.config['max_retries']} attempts")
        return False
    
    def process_emails(self):
        """Process email list in batches"""
        if not self.check_api_ready():
            print("❌ Exiting due to failed API/authentication check.")
            return False
            
        # Load all emails
        try:
            with open(self.config["emails_file"], 'r') as f:
                all_emails = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"❌ Error: {self.config['emails_file']} not found")
            return False
            
        if not all_emails:
            print("❌ No emails found in the file")
            return False
            
        # Filter out already sent emails
        emails = [email for email in all_emails if email not in self.sent_emails]
        total_emails = len(emails)
        batch_size = self.config["batch_size"]
        
        print(f"\n📨 Starting email processing")
        print(f"Total emails in file: {len(all_emails)}")
        print(f"Already sent: {len(self.sent_emails)}")
        print(f"Remaining to send: {total_emails}")
        print(f"Will stop after sending {min(self.config['max_emails'], total_emails)} more\n")
        
        i = 0
        while i < total_emails and self.total_sent < self.config["max_emails"]:
            batch = emails[i:i + batch_size]
            
            # Distribute emails: 1 TO, 2 CC, 2 BCC
            to_emails = batch[:1]
            cc_emails = batch[1:3] if len(batch) > 1 else []
            bcc_emails = batch[3:5] if len(batch) > 3 else []
            
            remaining_emails = total_emails - i - len(batch)
            remaining_to_send = self.config["max_emails"] - self.total_sent
            
            print(f"\n📧 Processing batch {(i//batch_size)+1}:")
            print(f"TO: {to_emails}")
            print(f"CC: {cc_emails}")
            print(f"BCC: {bcc_emails}")
            print(f"Emails sent: {self.total_sent}/{self.config['max_emails']}")
            print(f"Emails remaining in file: {remaining_emails}")
            print(f"Can still send: {remaining_to_send}")
            
            success = self.send_credit_note(to_emails, cc_emails, bcc_emails)
            
            if success:
                i += len(batch)
            else:
                print("⚠️ Skipping this batch due to failures")
                i += batch_size  # Move to next batch even if failed
            
            # Update email file after each batch
            self._update_email_file(all_emails, self.sent_emails)
            
            # Delay between batches to avoid rate limiting
            if i < total_emails and self.total_sent < self.config["max_emails"]:
                time.sleep(self.config["retry_delay"])
        
        # Final update of email file
        remaining_emails = self._update_email_file(all_emails, self.sent_emails)
        
        # Final report
        print(f"\n🎉 Processing complete!")
        print(f"Total emails sent in this session: {self.total_sent}")
        print(f"Total emails sent overall: {len(self.sent_emails)}")
        print(f"Emails remaining in file: {len(remaining_emails)}")
        
        if self.total_sent >= self.config["max_emails"]:
            print(f"🛑 Reached maximum limit of {self.config['max_emails']} emails")
        
        return True

def main():
    sender = ZohoCreditNoteSender()
    sender.process_emails()

if __name__ == "__main__":
    main()