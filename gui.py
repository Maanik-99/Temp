import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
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

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger()

class PlutioInvoiceSenderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Plutio Invoice Sender")
        self.root.geometry("900x700")
        self.running = False
        self.sender = None
        
        # Initialize Faker for tag generation
        self.faker = Faker()
        
        # Create tabs
        self.tab_control = ttk.Notebook(root)
        
        # Main Tab
        self.tab_main = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab_main, text='Main')
        
        # Settings Tab
        self.tab_settings = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab_settings, text='Settings')
        
        # Log Tab
        self.tab_log = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab_log, text='Log')
        
        self.tab_control.pack(expand=1, fill="both")
        
        # Initialize all UI components
        self.create_main_tab()
        self.create_settings_tab()
        self.create_log_tab()
        
        # Initialize required files
        self.initialize_files()
        
        # Load settings
        self.load_settings()
        
        # Configure logging to display in GUI
        self.setup_gui_logging()
    
    def setup_gui_logging(self):
        """Configure logging to display in GUI log window"""
        class GuiLogHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
            
            def emit(self, record):
                msg = self.format(record)
                self.text_widget.configure(state='normal')
                self.text_widget.insert(tk.END, msg + '\n')
                self.text_widget.configure(state='disabled')
                self.text_widget.see(tk.END)
        
        handler = GuiLogHandler(self.log_text)
        handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(handler)
    
    def initialize_files(self):
        """Initialize required files if they don't exist"""
        files = {
            'sentemails.txt': '',
            'subject.txt': """Urgent: Suspicious Transaction Detected – Avoid Further Issues, Call $phone
Let's Review a Transaction Together – Call Our Support Line at $phone
Important: Your invoice #$invoice for $amount needs attention
Payment reminder for transaction $token12 - Due $date""",
            'message.txt': '',
            'emails.txt': ''
        }
        
        for filename, default_content in files.items():
            if not os.path.exists(filename):
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(default_content)
    
    def load_settings(self):
        """Load settings from file if exists"""
        if os.path.exists('settings.txt'):
            try:
                with open('settings.txt', 'r') as f:
                    settings = {}
                    for line in f:
                        if '=' in line:
                            key, value = line.strip().split('=', 1)
                            settings[key] = value
                    
                    # Apply settings to UI
                    self.email_var.set(settings.get('email', ''))
                    self.password_var.set(settings.get('password', ''))
                    self.invoice_url_var.set(settings.get('invoice_url', 'https://paypal34d.plutio.com/financials/invoices/fcGeT4FuMZL5SC3Cx/edit'))
                    self.headless_var.set(settings.get('headless', 'False') == 'True')
                    self.delay_var.set(settings.get('delay', '5'))
                    
            except Exception as e:
                logger.error(f"Error loading settings: {e}")
    
    def save_settings(self):
        """Save current settings to file"""
        settings = {
            'email': self.email_var.get(),
            'password': self.password_var.get(),
            'invoice_url': self.invoice_url_var.get(),
            'headless': str(self.headless_var.get()),
            'delay': self.delay_var.get()
        }
        
        try:
            with open('settings.txt', 'w') as f:
                for key, value in settings.items():
                    f.write(f"{key}={value}\n")
            messagebox.showinfo("Success", "Settings saved successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
    
    def create_main_tab(self):
        """Create widgets for the main tab"""
        # Frame for controls
        control_frame = ttk.LabelFrame(self.tab_main, text="Controls", padding=10)
        control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Start/Stop button
        self.start_button = ttk.Button(control_frame, text="Start", command=self.toggle_sender)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_var = tk.StringVar(value="Status: Ready")
        ttk.Label(control_frame, textvariable=self.status_var).pack(side=tk.LEFT, padx=10)
        
        # Counters frame
        counters_frame = ttk.Frame(control_frame)
        counters_frame.pack(side=tk.RIGHT)
        
        ttk.Label(counters_frame, text="Sent:").pack(side=tk.LEFT)
        self.sent_count_var = tk.StringVar(value="0")
        ttk.Label(counters_frame, textvariable=self.sent_count_var).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(counters_frame, text="Failed:").pack(side=tk.LEFT)
        self.failed_count_var = tk.StringVar(value="0")
        ttk.Label(counters_frame, textvariable=self.failed_count_var).pack(side=tk.LEFT)
        
        # Email list frame
        email_frame = ttk.LabelFrame(self.tab_main, text="Email List", padding=10)
        email_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Email list controls
        email_controls = ttk.Frame(email_frame)
        email_controls.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(email_controls, text="Load Emails", command=self.load_emails).pack(side=tk.LEFT, padx=2)
        ttk.Button(email_controls, text="Add Email", command=self.add_email).pack(side=tk.LEFT, padx=2)
        ttk.Button(email_controls, text="Remove Selected", command=self.remove_email).pack(side=tk.LEFT, padx=2)
        ttk.Button(email_controls, text="Clear All", command=self.clear_emails).pack(side=tk.LEFT, padx=2)
        ttk.Button(email_controls, text="Import from File", command=self.import_emails).pack(side=tk.LEFT, padx=2)
        ttk.Button(email_controls, text="Export to File", command=self.export_emails).pack(side=tk.LEFT, padx=2)
        
        # Email list
        self.email_list = tk.Listbox(email_frame, selectmode=tk.EXTENDED)
        self.email_list.pack(fill=tk.BOTH, expand=True)
        
        # Load initial emails
        self.load_emails()
    
    def create_settings_tab(self):
        """Create widgets for the settings tab"""
        # Login settings frame
        login_frame = ttk.LabelFrame(self.tab_settings, text="Login Settings", padding=10)
        login_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Email
        ttk.Label(login_frame, text="Email:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.email_var = tk.StringVar()
        ttk.Entry(login_frame, textvariable=self.email_var, width=40).grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Password
        ttk.Label(login_frame, text="Password:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.password_var = tk.StringVar()
        ttk.Entry(login_frame, textvariable=self.password_var, show="*", width=40).grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Invoice URL
        ttk.Label(login_frame, text="Invoice URL:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.invoice_url_var = tk.StringVar()
        ttk.Entry(login_frame, textvariable=self.invoice_url_var, width=40).grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Options frame
        options_frame = ttk.LabelFrame(self.tab_settings, text="Options", padding=10)
        options_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Headless mode
        self.headless_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="Headless Mode", variable=self.headless_var).pack(anchor=tk.W, padx=5, pady=2)
        
        # Delay between sends
        ttk.Label(options_frame, text="Delay between sends (seconds):").pack(anchor=tk.W, padx=5, pady=2)
        self.delay_var = tk.StringVar(value="5")
        ttk.Entry(options_frame, textvariable=self.delay_var, width=10).pack(anchor=tk.W, padx=5, pady=2)
        
        # Save button
        ttk.Button(self.tab_settings, text="Save Settings", command=self.save_settings).pack(pady=10)
        
        # Template frame
        template_frame = ttk.LabelFrame(self.tab_settings, text="Templates", padding=10)
        template_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Template notebook
        template_notebook = ttk.Notebook(template_frame)
        template_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Subject template tab
        subject_tab = ttk.Frame(template_notebook)
        template_notebook.add(subject_tab, text="Subject Template")
        
        self.subject_text = scrolledtext.ScrolledText(subject_tab, wrap=tk.WORD, height=10)
        self.subject_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Load subject template
        self.load_subject_template()
        
        # Message template tab
        message_tab = ttk.Frame(template_notebook)
        template_notebook.add(message_tab, text="Message Template")
        
        self.message_text = scrolledtext.ScrolledText(message_tab, wrap=tk.WORD, height=10)
        self.message_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Load message template
        self.load_message_template()
        
        # Save templates button
        ttk.Button(template_frame, text="Save Templates", command=self.save_templates).pack(pady=5)
    
    def create_log_tab(self):
        """Create widgets for the log tab"""
        self.log_text = scrolledtext.ScrolledText(self.tab_log, wrap=tk.WORD, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Clear log button
        ttk.Button(self.tab_log, text="Clear Log", command=self.clear_log).pack(pady=5)
    
    def load_emails(self):
        """Load emails from emails.txt file"""
        try:
            self.email_list.delete(0, tk.END)
            if os.path.exists('emails.txt'):
                with open('emails.txt', 'r', encoding='utf-8') as f:
                    for line in f:
                        email = line.strip()
                        if email and re.match(r"[^@]+@[^@]+\.[^@]+", email):
                            self.email_list.insert(tk.END, email)
                logger.info(f"Loaded {self.email_list.size()} emails from emails.txt")
            else:
                logger.warning("emails.txt file not found")
        except Exception as e:
            logger.error(f"Error loading emails: {e}")
    
    def save_emails(self):
        """Save emails to emails.txt file"""
        try:
            emails = [self.email_list.get(i) for i in range(self.email_list.size())]
            with open('emails.txt', 'w', encoding='utf-8') as f:
                f.write('\n'.join(emails))
            logger.info(f"Saved {len(emails)} emails to emails.txt")
            return True
        except Exception as e:
            logger.error(f"Error saving emails: {e}")
            return False
    
    def add_email(self):
        """Add a new email to the list"""
        email = simpledialog.askstring("Add Email", "Enter email address:")
        if email and re.match(r"[^@]+@[^@]+\.[^@]+", email):
            self.email_list.insert(tk.END, email)
            self.save_emails()
        elif email:
            messagebox.showerror("Error", "Invalid email format")
    
    def remove_email(self):
        """Remove selected emails from the list"""
        selected = self.email_list.curselection()
        if selected:
            for index in reversed(selected):
                self.email_list.delete(index)
            self.save_emails()
    
    def clear_emails(self):
        """Clear all emails from the list"""
        if messagebox.askyesno("Confirm", "Are you sure you want to clear all emails?"):
            self.email_list.delete(0, tk.END)
            self.save_emails()
    
    def import_emails(self):
        """Import emails from a file"""
        filepath = filedialog.askopenfilename(title="Select email file", 
                                            filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    count = 0
                    for line in f:
                        email = line.strip()
                        if email and re.match(r"[^@]+@[^@]+\.[^@]+", email):
                            self.email_list.insert(tk.END, email)
                            count += 1
                self.save_emails()
                messagebox.showinfo("Success", f"Imported {count} emails from {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import emails: {e}")
    
    def export_emails(self):
        """Export emails to a file"""
        filepath = filedialog.asksaveasfilename(title="Save emails to file", 
                                              defaultextension=".txt",
                                              filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
        if filepath:
            try:
                emails = [self.email_list.get(i) for i in range(self.email_list.size())]
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(emails))
                messagebox.showinfo("Success", f"Exported {len(emails)} emails to {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export emails: {e}")
    
    def load_subject_template(self):
        """Load subject template from file"""
        try:
            if os.path.exists('subject.txt'):
                with open('subject.txt', 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.subject_text.delete(1.0, tk.END)
                    self.subject_text.insert(tk.END, content)
        except Exception as e:
            logger.error(f"Error loading subject template: {e}")
    
    def load_message_template(self):
        """Load message template from file"""
        try:
            if os.path.exists('message.txt'):
                with open('message.txt', 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.message_text.delete(1.0, tk.END)
                    self.message_text.insert(tk.END, content)
        except Exception as e:
            logger.error(f"Error loading message template: {e}")
    
    def save_templates(self):
        """Save both subject and message templates"""
        try:
            # Save subject template
            with open('subject.txt', 'w', encoding='utf-8') as f:
                f.write(self.subject_text.get(1.0, tk.END))
            
            # Save message template
            with open('message.txt', 'w', encoding='utf-8') as f:
                f.write(self.message_text.get(1.0, tk.END))
            
            messagebox.showinfo("Success", "Templates saved successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save templates: {e}")
    
    def clear_log(self):
        """Clear the log window"""
        self.log_text.configure(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state='disabled')
    
    def toggle_sender(self):
        """Start or stop the sender"""
        if self.running:
            self.running = False
            self.start_button.config(text="Start")
            self.status_var.set("Status: Stopped")
            if self.sender:
                self.sender.close()
                self.sender = None
        else:
            # Validate inputs
            if not self.email_var.get():
                messagebox.showerror("Error", "Email is required")
                return
            
            if not self.password_var.get():
                messagebox.showerror("Error", "Password is required")
                return
            
            if not self.invoice_url_var.get():
                messagebox.showerror("Error", "Invoice URL is required")
                return
            
            if self.email_list.size() == 0:
                messagebox.showerror("Error", "No emails to send to")
                return
            
            try:
                delay = float(self.delay_var.get())
                if delay < 0:
                    raise ValueError("Delay must be positive")
            except ValueError:
                messagebox.showerror("Error", "Invalid delay value")
                return
            
            # Start the sender in a new thread
            self.running = True
            self.start_button.config(text="Stop")
            self.status_var.set("Status: Running...")
            
            threading.Thread(target=self.run_sender, daemon=True).start()
    
    def run_sender(self):
        """Run the sender in a separate thread"""
        try:
            self.sender = PlutioInvoiceSender(headless=self.headless_var.get())
            
            if not self.sender.login(self.email_var.get(), self.password_var.get()):
                logger.error("Failed to login")
                self.stop_sender()
                return
            
            logger.info(f"Loading invoice page: {self.invoice_url_var.get()}")
            self.sender.page.goto(self.invoice_url_var.get(), wait_until="networkidle")
            time.sleep(0.5)
            
            sent_count = 0
            failed_count = 0
            
            while self.running:
                if not os.path.exists('emails.txt') or os.stat('emails.txt').st_size == 0:
                    logger.warning("No emails found. Waiting...")
                    time.sleep(10)
                    continue
                
                # Get a random subject (process tags)
                subject = self.sender.read_random_subject()
                if not subject:
                    failed_count += 1
                    self.failed_count_var.set(str(failed_count))
                    logger.error("Failed to get subject. Retrying...")
                    time.sleep(10)
                    continue
                
                # Get message template (process tags)
                message = self.sender.read_message_template()
                if not message:
                    failed_count += 1
                    self.failed_count_var.set(str(failed_count))
                    logger.error("Failed to get message template. Retrying...")
                    time.sleep(10)
                    continue
                
                # Send the invoice
                success = self.sender.send_invoice_modal(email_file="emails.txt")
                
                if success:
                    sent_count += 1
                    self.sent_count_var.set(str(sent_count))
                    logger.info("Batch sent successfully")
                else:
                    failed_count += 1
                    self.failed_count_var.set(str(failed_count))
                    logger.error("Failed to send batch")
                
                # Check if we should continue
                if not self.running:
                    break
                
                # Wait before next send
                delay = float(self.delay_var.get())
                logger.info(f"Waiting {delay} seconds before next send...")
                for _ in range(int(delay * 10)):
                    if not self.running:
                        break
                    time.sleep(0.1)
            
        except Exception as e:
            logger.error(f"Error in sender thread: {e}")
        finally:
            self.stop_sender()
    
    def stop_sender(self):
        """Stop the sender and clean up"""
        self.running = False
        self.start_button.config(text="Start")
        self.status_var.set("Status: Stopped")
        
        if self.sender:
            self.sender.close()
            self.sender = None
        
        logger.info("Sender stopped")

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
            self.page.goto("https://app.plutio.com/login", wait_until="networkidle")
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
            return valid[:3]  # Limit to 3 emails per batch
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
            # Process tags in subject
            subject = self.process_tags(subject)
            # Fallback cleanup for any encoding artifacts
            return subject.replace("â€“", "–").replace("â€™", "'")
        except Exception as e:
            logger.error(f"Failed to read subjects from file: {e}")
            return ""

    def read_message_template(self, filepath='message.txt') -> str:
        try:
            if not os.path.exists(filepath):
                default_message = " "
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(default_message)
                
            with open(filepath, 'r', encoding='utf-8') as f:
                message = f.read().strip()
            
            if not message:
                logger.error("Message template is empty")
                return ""
                
            # Process tags in message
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

    def send_invoice_modal(self, email_file='emails.txt') -> bool:
        try:
            logger.info("Opening send modal...")
            self.page.locator('//*[@id="app-root"]/div[2]/div[1]/div[1]/div/div[2]/div[2]/a[2]/div/div').click(timeout=10000)
            time.sleep(0.5)

            emails = self.read_emails(email_file)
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

            if not self.enable_pdf_attachment():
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
    root = tk.Tk()
    app = PlutioInvoiceSenderGUI(root)
    root.mainloop()