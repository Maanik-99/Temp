import logging
import time
import re
import pyperclip
import random
from typing import List
from playwright.sync_api import sync_playwright
import os

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger()

class PlutioInvoiceSender:
    def __init__(self, headless: bool = False, user_data_dir: str = None):
        self.playwright = sync_playwright().start()
        launch_options = {
            "channel": "chrome",
            "headless": headless,
            "slow_mo": 50,
            "args": ["--disable-blink-features=AutomationControlled"]
        }
        if user_data_dir:
            self.context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                **launch_options
            )
        else:
            browser = self.playwright.chromium.launch(**launch_options)
            self.context = browser.new_context()
        self.page = self.context.new_page()
        self.page.set_default_timeout(15000)

    def login(self, email: str, password: str) -> bool:
        try:
            logger.info("Navigating to Plutio login page...")
            self.page.goto("https://paypal34d.plutio.com/financials/invoices/fcGeT4FuMZL5SC3Cx/edit", wait_until="networkidle")
            time.sleep(2)
            
            logger.info("Filling login credentials...")
            email_input = self.page.wait_for_selector("input[name='email']", timeout=10000)
            email_input.fill(email)
            
            password_input = self.page.wait_for_selector("input[name='password']", timeout=10000)
            password_input.fill(password)
            
            logger.info("Clicking login button...")
            self.page.click("button[type='submit']")
            
            self.page.wait_for_selector("div.dashboard", timeout=15000)
            logger.info("Login successful")
            return True
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return False

    def read_emails(self, filepath='emails.txt') -> List[str]:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                emails = [line.strip() for line in f if line.strip()]
            valid = [e for e in emails if re.match(r"[^@]+@[^@]+\.[^@]+", e)]
            if len(valid) != len(emails):
                logger.warning("Some emails in emails.txt are invalid and will be skipped.")
            return valid[:3]
        except Exception as e:
            logger.error(f"Failed to read emails from file: {e}")
            return []

    def read_random_subject(self, filepath='subject.txt') -> str:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                subjects = [line.strip() for line in f if line.strip()]
            if not subjects:
                logger.error("No subjects found in subject.txt")
                return ""
            subject = random.choice(subjects)
            # Fallback cleanup for any encoding artifacts
            return subject.replace("â€“", "–").replace("â€™", "'")
        except Exception as e:
            logger.error(f"Failed to read subjects from file: {e}")
            return ""

    def read_random_message(self, filepath='message.txt') -> str:
        try:
            if not os.path.exists(filepath):
                return ""  # Return empty if file doesn't exist
                
            with open(filepath, 'r', encoding='utf-8') as f:
                messages = [line.strip() for line in f if line.strip()]
            
            if not messages:
                return ""  # Return empty if file is empty
                
            message = random.choice(messages)
            # Fallback cleanup for any encoding artifacts
            return message.replace("â€“", "–").replace("â€™", "'")
        except Exception as e:
            logger.error(f"Failed to read messages from file: {e}")
            return ""

    def move_sent_emails(self, sent_emails: List[str], source_file='emails.txt', dest_file='sentemails.txt'):
        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                all_emails = [line.strip() for line in f if line.strip()]
            
            remaining_emails = [email for email in all_emails if email not in sent_emails]
            
            with open(source_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(remaining_emails) + '\n')
            
            with open(dest_file, 'a', encoding='utf-8') as f:
                f.write('\n'.join(sent_emails) + '\n')
            
            logger.info(f"Moved {len(sent_emails)} emails to {dest_file}")
            return True
        except Exception as e:
            logger.error(f"Error moving sent emails: {e}")
            return False

    def paste_emails_to_cc(self, emails: List[str]) -> bool:
        try:
            if not emails:
                logger.error("No emails provided to paste in CC.")
                return False

            logger.info("Clicking CC label...")
            self.page.locator("//span[normalize-space()='CC']").click(timeout=5000)
            time.sleep(0.3)

            cc_input = self.page.wait_for_selector("//input[@aria-autocomplete='list']", timeout=7000)

            for email in emails:
                pyperclip.copy(email)
                time.sleep(0.3)
                self.page.keyboard.press("Control+V")
                time.sleep(0.3)
                self.page.keyboard.press("Enter")
                logger.info(f"Pasted email: {email}")
                time.sleep(0.5)

            self.page.keyboard.press("Tab")
            return True
        except Exception as e:
            logger.error(f"Failed to paste emails: {e}")
            return False

    def fill_subject_and_message(self, subject: str, message: str) -> bool:
        try:
            logger.info("Filling subject...")
            subject_input = self.page.wait_for_selector("input[name='subject']", timeout=10000)
            subject_input.click()
            subject_input.fill("")
            pyperclip.copy(subject)
            self.page.keyboard.press("Control+V")
            time.sleep(0.3)

            logger.info("Filling message...")
            message_input = self.page.wait_for_selector("textarea[name='message']", timeout=10000)
            message_input.click()
            message_input.fill("")
            pyperclip.copy(message)
            self.page.keyboard.press("Control+V")
            time.sleep(1)

            return True
        except Exception as e:
            logger.error(f"Error filling fields: {e}")
            return False

    def send_invoice_modal(self, email_file='emails.txt') -> bool:
        try:
            logger.info("Opening send modal...")
            self.page.locator('//*[@id="app-root"]/div[2]/div[1]/div[1]/div/div[2]/div[2]/a[2]/div/div').click(timeout=10000)
            time.sleep(1)

            emails = self.read_emails(email_file)
            if not emails:
                logger.error("No valid emails found.")
                return False

            subject = self.read_random_subject()
            if not subject:
                return False
                
            # Get random message (can be empty)
            message = self.read_random_message()
            invoice_number = str(random.randint(10000, 99999))
            
            # If message is empty, use default message
            if not message:
                message = f"Your invoice {invoice_number} is ready."

            if not self.paste_emails_to_cc(emails):
                return False

            if not self.fill_subject_and_message(subject, message):
                return False

            logger.info("Sending invoice...")
            self.page.locator("//button[.//span[contains(text(),'Send')]]").click(timeout=10000)
            time.sleep(2)

            self.move_sent_emails(emails)
            return True
        except Exception as e:
            logger.error(f"Failed in modal: {e}")
            return False

    def close(self):
        try:
            self.context.close()
            self.playwright.stop()
        except Exception as e:
            logger.error(f"Error closing: {e}")

def main_loop():
    sender = PlutioInvoiceSender(headless=False)
    
    # Login credentials
    login_email = "hatodof902@hadvar.com"
    login_password = "Amina@2212sss"
    
    if not sender.login(login_email, login_password):
        logger.error("Failed to login. Exiting...")
        sender.close()
        return

    invoice_url = "https://paypal34d.plutio.com/financials/invoices/fcGeT4FuMZL5SC3Cx/edit"

    try:
        logger.info(f"Loading invoice page...")
        sender.page.goto(invoice_url, wait_until="networkidle")
        time.sleep(2)

        while True:
            if not os.path.exists('emails.txt') or os.stat('emails.txt').st_size == 0:
                logger.warning("No emails found. Waiting 30 seconds...")
                time.sleep(10)
                continue

            if not os.path.exists('subject.txt') or os.stat('subject.txt').st_size == 0:
                logger.error("No subjects found in subject.txt")
                time.sleep(10)
                continue

            success = sender.send_invoice_modal(email_file="emails.txt")

            if not success:
                logger.error("Failed. Retrying in 10 seconds...")
                time.sleep(10)
            else:
                logger.info("Batch sent. Waiting 5 seconds...")
                time.sleep(3)

    except KeyboardInterrupt:
        logger.info("Stopping...")
    except Exception as e:
        logger.error(f"Main loop error: {e}")
    finally:
        sender.close()

if __name__ == "__main__":
    # Initialize required files with UTF-8 encoding
    if not os.path.exists('sentemails.txt'):
        with open('sentemails.txt', 'w', encoding='utf-8') as f:
            pass
    if not os.path.exists('subject.txt'):
        with open('subject.txt', 'w', encoding='utf-8') as f:
            f.write("Urgent: Suspicious Transaction Detected – Avoid Further Issues, Call +1(808) 864-2131.\n")
            f.write("Let's Review a Transaction Together – Call Our Support Line at +1(808) 864-2131\n")
    if not os.path.exists('message.txt'):
        with open('message.txt', 'w', encoding='utf-8') as f:
            pass  # Create empty file
    
    main_loop()