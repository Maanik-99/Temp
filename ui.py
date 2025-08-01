import PySimpleGUI as sg
import logging
import time
import re
import pyperclip
import random
from typing import List
from playwright.sync_api import sync_playwright
import os
from faker import Faker
from datetime import datetime
import threading
import webbrowser

# Set modern theme
sg.theme('DarkTeal9')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger()

class PlutioInvoiceSenderGUI:
    def __init__(self):
        self.faker = Faker()
        self.sender = None
        self.running = False
        self.sent_count = 0
        self.last_status = ""
        self.create_window()

    def create_window(self):
        # Layout for the main window
        layout = [
            [sg.Text('Plutio Invoice Sender', font=('Helvetica', 20))],
            [sg.HorizontalSeparator()],
            [
                sg.Column([
                    [sg.Text('Login Credentials', font=('Helvetica', 14))],
                    [sg.Text('Email:'), sg.Input(key='-EMAIL-', default_text="hatodof902@hadvar.com")],
                    [sg.Text('Password:'), sg.Input(key='-PASSWORD-', password_char='*', default_text="Amina@2212sss")],
                    [sg.Text('Invoice URL:'), sg.Input(key='-URL-', default_text="https://paypal34d.plutio.com/financials/invoices/fcGeT4FuMZL5SC3Cx/edit")],
                    [sg.HorizontalSeparator()],
                    [sg.Text('Settings', font=('Helvetica', 14))],
                    [sg.Checkbox('Headless Mode', key='-HEADLESS-')],
                    [sg.Checkbox('Attach PDF', key='-ATTACH_PDF-', default=True)],
                    [sg.Text('Delay (sec):'), sg.Slider(range=(1, 60), default_value=5, orientation='h', key='-DELAY-')],
                    [sg.Text('Emails per batch:'), sg.Input(key='-BATCH_SIZE-', size=(5,1), default_text='3')],
                    [sg.HorizontalSeparator()],
                    [sg.Button('Start', size=(10,1)), sg.Button('Stop', size=(10,1)), sg.Button('Exit', size=(10,1))]
                ], element_justification='left'),
                sg.Column([
                    [sg.Text('Status', font=('Helvetica', 14))],
                    [sg.Multiline('', size=(50,15), key='-OUTPUT-', autoscroll=True, disabled=True)],
                    [sg.ProgressBar(100, orientation='h', size=(40,20), key='-PROGRESS-')],
                    [sg.Text('Sent Count:'), sg.Text('0', key='-SENT_COUNT-')],
                    [sg.HorizontalSeparator()],
                    [sg.Text('Quick Actions', font=('Helvetica', 12))],
                    [sg.Button('Edit Emails'), sg.Button('Edit Message'), sg.Button('Edit Subjects')],
                    [sg.Button('Open Sent Folder'), sg.Button('View Logs')]
                ], element_justification='left')
            ]
        ]

        self.window = sg.Window('Plutio Invoice Sender', layout, finalize=True)
        self.update_status("Ready to start...")

    def update_status(self, message):
        self.last_status = message
        self.window['-OUTPUT-'].update(self.window['-OUTPUT-'].get() + message + '\n')
        logger.info(message)

    def run(self):
        while True:
            event, values = self.window.read(timeout=100)
            
            if event == sg.WINDOW_CLOSED or event == 'Exit':
                if self.running:
                    self.stop_sending()
                break
            
            if event == 'Start' and not self.running:
                self.start_sending(values)
            
            if event == 'Stop' and self.running:
                self.stop_sending()
            
            if event == 'Edit Emails':
                self.edit_file('emails.txt')
            
            if event == 'Edit Message':
                self.edit_file('message.txt')
            
            if event == 'Edit Subjects':
                self.edit_file('subject.txt')
            
            if event == 'Open Sent Folder':
                self.open_sent_folder()
            
            if event == 'View Logs':
                self.view_logs()
            
            # Update UI elements
            self.window['-SENT_COUNT-'].update(str(self.sent_count))
            self.window['-PROGRESS-'].update_bar(self.sent_count % 100)
        
        self.window.close()

    def edit_file(self, filename):
        try:
            if not os.path.exists(filename):
                with open(filename, 'w') as f:
                    f.write('')
            os.startfile(filename)
        except Exception as e:
            self.update_status(f"Error opening {filename}: {str(e)}")

    def open_sent_folder(self):
        try:
            if not os.path.exists('sentemails.txt'):
                with open('sentemails.txt', 'w') as f:
                    f.write('')
            webbrowser.open('sentemails.txt')
        except Exception as e:
            self.update_status(f"Error opening sent folder: {str(e)}")

    def view_logs(self):
        try:
            if not os.path.exists('plutio_sender.log'):
                with open('plutio_sender.log', 'w') as f:
                    f.write('')
            webbrowser.open('plutio_sender.log')
        except Exception as e:
            self.update_status(f"Error opening logs: {str(e)}")

    def start_sending(self, values):
        self.running = True
        self.sent_count = 0
        self.update_status("Starting sending process...")
        
        # Start sender in a separate thread
        threading.Thread(
            target=self.sending_thread,
            args=(
                values['-EMAIL-'],
                values['-PASSWORD-'],
                values['-URL-'],
                values['-HEADLESS-'],
                values['-ATTACH_PDF-'],
                int(values['-DELAY-']),
                int(values['-BATCH_SIZE-'])
            ),
            daemon=True
        ).start()

    def stop_sending(self):
        self.running = False
        if self.sender:
            self.sender.close()
        self.update_status("Sending stopped by user")
        self.window['Start'].update(disabled=False)

    def sending_thread(self, email, password, url, headless, attach_pdf, delay, batch_size):
        try:
            self.sender = PlutioInvoiceSender(headless=headless)
            
            if not self.sender.login(email, password):
                self.update_status("Login failed!")
                return
            
            self.update_status(f"Navigating to invoice: {url}")
            self.sender.page.goto(url, wait_until="networkidle")
            time.sleep(1)

            while self.running:
                if not os.path.exists('emails.txt') or os.stat('emails.txt').st_size == 0:
                    self.update_status("No emails found in emails.txt")
                    time.sleep(delay)
                    continue

                if not os.path.exists('subject.txt') or os.stat('subject.txt').st_size == 0:
                    self.update_status("No subjects found in subject.txt")
                    time.sleep(delay)
                    continue

                success = self.sender.send_invoice_modal(
                    email_file="emails.txt",
                    attach_pdf=attach_pdf,
                    batch_size=batch_size
                )

                if success:
                    self.sent_count += batch_size
                    self.update_status(f"Successfully sent batch of {batch_size} emails")
                else:
                    self.update_status("Failed to send batch")

                time.sleep(delay)

        except Exception as e:
            self.update_status(f"Error in sending thread: {str(e)}")
        finally:
            self.running = False
            self.window.write_event_value('-THREAD-', 'DONE')

class PlutioInvoiceSender:
    def __init__(self, headless: bool = False, user_data_dir: str = None):
        self.playwright = sync_playwright().start()
        self.faker = Faker()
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

    def generate_random_token(self, length=8):
        """Generate a random alphanumeric token"""
        chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
        return ''.join(random.choice(chars) for _ in range(length))

    def process_tags(self, text: str) -> str:
        """Replace tags in text with dynamic values"""
        replacements = {
            '$token': self.generate_random_token(),
            '$token8': self.generate_random_token(8),
            '$token12': self.generate_random_token(12),
            '$time': datetime.now().strftime("%H:%M:%S"),
            '$date': datetime.now().strftime("%Y-%m-%d"),
            '$fulltime': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            '$english_name': self.faker.name(),
            '$first_name': self.faker.first_name(),
            '$last_name': self.faker.last_name(),
            '$phone': self.faker.phone_number(),
            '$company': self.faker.company(),
            '$email': self.faker.email(),
            '$city': self.faker.city(),
            '$state': self.faker.state(),
            '$zip': self.faker.zipcode(),
            '$address': self.faker.street_address(),
            '$invoice': str(random.randint(100000, 999999)),
            '$amount': f"{random.uniform(100, 9999):.2f}",
            '$random_number': str(random.randint(1, 100)),
            '$random_digits': ''.join(random.choice('0123456789') for _ in range(random.randint(3, 8))),
        }
        
        for tag, value in replacements.items():
            text = text.replace(tag, value)
            
        return text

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

    def read_emails(self, filepath='emails.txt', batch_size=3) -> List[str]:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                emails = [line.strip() for line in f if line.strip()]
            valid = [e for e in emails if re.match(r"[^@]+@[^@]+\.[^@]+", e)]
            if len(valid) != len(emails):
                logger.warning("Some emails in emails.txt are invalid and will be skipped.")
            return valid[:batch_size]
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
            subject = self.process_tags(subject)
            return subject.replace("â€“", "–").replace("â€™", "'")
        except Exception as e:
            logger.error(f"Failed to read subjects from file: {e}")
            return ""

    def read_message_template(self, filepath='message.txt') -> str:
        try:
            if not os.path.exists(filepath):
                default_message = """Dear $first_name,

Your invoice #$invoice for $amount has been generated on $date. 
Please make the payment at your earliest convenience.

Transaction ID: $token12
Support Contact: $phone

Best regards,
$english_name
$company"""
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(default_message)
                
            with open(filepath, 'r', encoding='utf-8') as f:
                message = f.read().strip()
            
            if not message:
                logger.error("Message template is empty")
                return ""
                
            return self.process_tags(message)
        except Exception as e:
            logger.error(f"Failed to read message template: {e}")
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
                time.sleep(0.2)
                self.page.keyboard.press("Control+V")
                time.sleep(0.2)
                self.page.keyboard.press("Enter")
                logger.info(f"Pasted email: {email}")
                time.sleep(0.3)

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
            time.sleep(0.3)

            return True
        except Exception as e:
            logger.error(f"Error filling fields: {e}")
            return False

    def enable_pdf_attachment(self) -> bool:
        try:
            logger.info("Enabling PDF attachment...")
            pdf_checkbox = self.page.locator('//*[@id="app-root"]/div[4]/div[2]/div[2]/form/div[1]/div[5]/label/div[1]')
            pdf_checkbox.click(timeout=10000)
            time.sleep(0.5)
            logger.info("PDF attachment enabled")
            return True
        except Exception as e:
            logger.error(f"Failed to enable PDF attachment: {e}")
            return False

    def send_invoice_modal(self, email_file='emails.txt', attach_pdf=True, batch_size=3) -> bool:
        try:
            logger.info("Opening send modal...")
            self.page.locator('//*[@id="app-root"]/div[2]/div[1]/div[1]/div/div[2]/div[2]/a[2]/div/div').click(timeout=10000)
            time.sleep(0.5)

            emails = self.read_emails(email_file, batch_size)
            if not emails:
                logger.error("No valid emails found.")
                return False

            subject = self.read_random_subject()
            if not subject:
                return False
                
            message = self.read_message_template()
            if not message:
                return False

            if not self.paste_emails_to_cc(emails):
                return False

            if not self.fill_subject_and_message(subject, message):
                return False

            if attach_pdf and not self.enable_pdf_attachment():
                return False

            logger.info("Sending invoice...")
            self.page.locator("//button[.//span[contains(text(),'Send')]]").click(timeout=10000)
            time.sleep(1)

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

if __name__ == "__main__":
    # Initialize required files if they don't exist
    if not os.path.exists('sentemails.txt'):
        with open('sentemails.txt', 'w', encoding='utf-8') as f:
            pass
    if not os.path.exists('subject.txt'):
        with open('subject.txt', 'w', encoding='utf-8') as f:
            f.write("Urgent: Suspicious Transaction Detected – Avoid Further Issues, Call $phone\n")
            f.write("Let's Review a Transaction Together – Call Our Support Line at $phone\n")
            f.write("Important: Your invoice #$invoice for $amount needs attention\n")
            f.write("Payment reminder for transaction $token12 - Due $date\n")
    if not os.path.exists('message.txt'):
        with open('message.txt', 'w', encoding='utf-8') as f:
            f.write("")
    # Start the GUI
    app = PlutioInvoiceSenderGUI()
    app.run()