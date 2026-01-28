import customtkinter as ctk
import threading
import sys
import io
import contextlib
import concurrent.futures
import os
from PIL import Image

# Handle imports (Package vs Script)
try:
    from . import main
    from . import auth
    from . import search
    from . import remediate
    from . import config as app_config
except ImportError:
    import main
    import auth
    import search
    import remediate
    import config as app_config

# Set theme
ctk.set_appearance_mode("Dark")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("dark-blue")  # Themes: "blue" (standard), "green", "dark-blue"

class ReviewWindow(ctk.CTkToplevel):
    def __init__(self, parent, scan_results, on_nuke_callback):
        super().__init__(parent)
        self.title("Review Scan Results")
        self.geometry("1000x800")
        self.scan_results = scan_results
        self.on_nuke_callback = on_nuke_callback
        self.checkboxes = {} # {user_email: {msg_id: checkbox}}

        # Header Frame for Review Layout
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(pady=(10, 5), fill="x", padx=20)

        self.label = ctk.CTkLabel(self.header_frame, text="Select messages to remove:", font=ctk.CTkFont(size=16, weight="bold"))
        self.label.pack(side="left")

        # Select All Checkbox - Move to header
        self.select_all_var = ctk.BooleanVar(value=True)
        self.select_all_chk = ctk.CTkCheckBox(self.header_frame, text="Select All", variable=self.select_all_var, command=self.toggle_select_all)
        self.select_all_chk.pack(side="left", padx=(20, 0))

        # Nuke Button - Move to header (Right side)
        self.nuke_button = ctk.CTkButton(self.header_frame, text="NUKE SELECTED", command=self.nuke_selected, 
                                         fg_color="#D50000", hover_color="#B71C1C", # Vivid Red
                                         font=ctk.CTkFont(size=14, weight="bold"),
                                         text_color="white",
                                         height=32,
                                         width=150)
        self.nuke_button.pack(side="right") # Pack to the right

        self.scroll_frame = ctk.CTkScrollableFrame(self, width=960, height=650)
        self.scroll_frame.pack(pady=5, padx=20, fill="both", expand=True)

        self.populate_results()
        
        # Make window modal and bring to front
        self.lift()
        self.focus_force()
        self.grab_set()

    def toggle_select_all(self):
        state = self.select_all_var.get()
        for user, msgs in self.checkboxes.items():
            for msg_id, chk in msgs.items():
                if state:
                    chk.select()
                else:
                    chk.deselect()

    def populate_results(self):
        for user, messages in self.scan_results.items():
            if not messages:
                continue
            
            user_label = ctk.CTkLabel(self.scroll_frame, text=f"User: {user}", font=ctk.CTkFont(weight="bold"))
            user_label.pack(anchor="w", pady=(10, 5))
            
            self.checkboxes[user] = {}
            for msg in messages:
                msg_id = msg['id']
                subject = msg.get('subject', 'No Subject')
                text = f"{subject} (ID: {msg_id})"
                
                chk = ctk.CTkCheckBox(self.scroll_frame, text=text)
                chk.pack(anchor="w", padx=20, pady=2)
                chk.select() # Default to selected
                self.checkboxes[user][msg_id] = chk

    def nuke_selected(self):
        # Filter results based on checkboxes
        filtered_results = {}
        for user, msgs in self.checkboxes.items():
            selected_ids = []
            for msg_id, chk in msgs.items():
                if chk.get() == 1:
                    selected_ids.append(msg_id)
            if selected_ids:
                filtered_results[user] = selected_ids
        
        self.on_nuke_callback(filtered_results)
        self.destroy()

class PhishRemoverFrame(ctk.CTkFrame):
    def __init__(self, master, config=None, **kwargs):
        super().__init__(master, **kwargs)

        self.root_config = config
        
        # Apply Configuration Overrides
        if self.root_config:
            global_conf = self.root_config.get('Global', {})
            phish_conf = self.root_config.get('PhishRemover', {})
            
            # 1. Override Service Account Path
            sa_path = global_conf.get('service_account_path')
            if sa_path:
                # If absolute, use as is. If relative, it's relative to launcher (CWD).
                # config.py usually executes eagerly, so we overwrite the variable via the module import.
                app_config.SERVICE_ACCOUNT_FILE = sa_path
            
            # 2. Override Admin Email
            admin_email = global_conf.get('admin_email')
            if admin_email:
                app_config.ADMIN_USER_EMAIL = admin_email
                
            self.p_conf = phish_conf # store for later use
        else:
            self.p_conf = {}

        # Layout configuration
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar (Optional: keep or remove? keeping for structure but maybe simplifying)
        self.sidebar_frame = ctk.CTkFrame(self, width=140, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Phish in a\nBarrel", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # Main Content Area
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        # Inputs
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        
        self.subject_label = ctk.CTkLabel(self.header_frame, text="Email Subject:")
        self.subject_label.pack(side="left")

        self.reset_button = ctk.CTkButton(self.header_frame, text="Reset", command=self.reset_app, fg_color="#455A64", hover_color="#37474F", width=60, height=24)
        self.reset_button.pack(side="right", padx=(10, 0))

        self.subject_entry = ctk.CTkEntry(self.main_frame, width=400, placeholder_text="e.g. Urgent Action Required")
        self.subject_entry.grid(row=1, column=0, sticky="w", pady=(0, 15))

        self.sender_label = ctk.CTkLabel(self.main_frame, text="Sender Email (Optional):")
        self.sender_label.grid(row=2, column=0, sticky="w", pady=(0, 5))
        self.sender_entry = ctk.CTkEntry(self.main_frame, width=400, placeholder_text="e.g. attacker@bad.com")
        self.sender_entry.grid(row=3, column=0, sticky="w", pady=(0, 15))

        self.or_label = ctk.CTkLabel(self.main_frame, text="--- OR ---", text_color="gray")
        self.or_label.grid(row=4, column=0, sticky="w", pady=(0, 5), padx=150)

        self.msg_id_label = ctk.CTkLabel(self.main_frame, text="Message ID (Optional):")
        self.msg_id_label.grid(row=5, column=0, sticky="w", pady=(0, 5))
        self.msg_id_entry = ctk.CTkEntry(self.main_frame, width=400, placeholder_text="e.g. <12345@example.com>")
        self.msg_id_entry.grid(row=6, column=0, sticky="w", pady=(0, 15))

        # Image Placeholder (Right side)
        # Place 'logo.png' in the same directory as this script
        try:
            image_path = os.path.join(os.path.dirname(__file__), "logo.png")
            if os.path.exists(image_path):
                pil_image = Image.open(image_path)
                # Calculate aspect ratio for resizing (Target Width: 400)
                target_width = 400
                aspect_ratio = pil_image.height / pil_image.width
                target_height = int(target_width * aspect_ratio)
                
                self.logo_image = ctk.CTkImage(light_image=pil_image, 
                                             dark_image=pil_image, 
                                             size=(target_width, target_height))
                self.image_label = ctk.CTkLabel(self.main_frame, image=self.logo_image, text="")
                self.image_label.grid(row=0, column=1, rowspan=7, padx=(0, 20), pady=(50, 0), sticky="nw")
        except Exception as e:
            print(f"Could not load image: {e}")

        # Configuration Frame (Days + Threads)
        self.config_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.config_frame.grid(row=7, column=0, sticky="w", pady=(0, 15))

        # Days
        self.days_label = ctk.CTkLabel(self.config_frame, text="Days to Search:")
        self.days_label.grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.days_entry = ctk.CTkEntry(self.config_frame, width=100)
        
        default_days = self.p_conf.get('default_days', 7)
        self.days_entry.insert(0, str(default_days))
        
        self.days_entry.grid(row=1, column=0, sticky="w", padx=(0, 20))

        # Target Audience
        self.target_label = ctk.CTkLabel(self.config_frame, text="Target Audience:")
        self.target_label.grid(row=0, column=1, sticky="w", padx=(0, 5))
        self.target_var = ctk.StringVar(value="Both")
        self.target_menu = ctk.CTkOptionMenu(self.config_frame, values=["Both", "Staff", "Students"], variable=self.target_var, width=200)
        self.target_menu.grid(row=1, column=1, sticky="w", padx=(0, 5))

        # Options
        self.options_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.options_frame.grid(row=8, column=0, sticky="w", pady=(0, 15))

        self.reset_sender_var = ctk.BooleanVar(value=False)
        self.reset_sender_switch = ctk.CTkSwitch(self.options_frame, text="Reset Sender Cookies", variable=self.reset_sender_var)
        self.reset_sender_switch.grid(row=0, column=0)

        # Action Buttons
        self.button_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.button_frame.grid(row=9, column=0, sticky="w", pady=(10, 0))

        self.run_button = ctk.CTkButton(self.button_frame, text="Scan", command=self.start_scan_thread)
        self.run_button.grid(row=0, column=0, padx=(0, 10))

        self.review_button = ctk.CTkButton(self.button_frame, text="Review & Nuke", command=self.open_review_window, fg_color="#C65D03", hover_color="#A04000", state="disabled")
        self.review_button.grid(row=0, column=1, padx=(0, 10))

        self.abort_button = ctk.CTkButton(self.button_frame, text="Abort", command=self.abort_scan, fg_color="gray", hover_color="darkgray", state="disabled")
        self.abort_button.grid(row=0, column=2, padx=(0, 10))

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self.main_frame, width=800, height=25, progress_color="green")
        self.progress_bar.grid(row=10, column=0, sticky="ew", pady=(10, 10))
        self.progress_bar.set(0)

        # Log Output (Scrollable)
        self.log_textbox = ctk.CTkTextbox(self.main_frame, width=800, height=300)
        self.log_textbox.grid(row=11, column=0, sticky="nsew", pady=(0, 20))
        self.main_frame.grid_rowconfigure(11, weight=1)
        
        # Configure tags for logging
        self.log_textbox.tag_config("yellow", background="yellow", foreground="black")

        self.abort_event = threading.Event()
        self.scan_results = {} # Stores {user_email: [msg_ids]}

    def reset_app(self):
        # Clear Inputs (Only if they have text, to preserve placeholders)
        if self.sender_entry.get(): self.sender_entry.delete(0, "end")
        if self.subject_entry.get(): self.subject_entry.delete(0, "end")
        if self.msg_id_entry.get(): self.msg_id_entry.delete(0, "end")
        
        self.days_entry.delete(0, "end")
        self.days_entry.insert(0, str(self.p_conf.get('default_days', 7))) 
        self.reset_sender_var.set(False)
        
        # Remove focus from entries to ensure placeholders are visible
        self.reset_button.focus_set()

        # Clear Results & Logs
        self.log_textbox.delete("0.0", "end")
        self.progress_bar.set(0)
        self.scan_results = {}
        # self.title("Phish in a barrel") # No title in Frame
        
        # Reset Buttons
        self.review_button.configure(state="disabled")
        self.run_button.configure(state="normal", text="Scan")
        self.abort_button.configure(state="disabled", fg_color="gray", hover_color="darkgray")

    def log(self, message, tag=None):
        self.log_textbox.insert("end", message + "\n", tag)
        self.log_textbox.see("end")

    def start_scan_thread(self):
        self.run_button.configure(state="disabled", text="Scanning...")
        self.review_button.configure(state="disabled")
        self.abort_button.configure(state="normal", fg_color="red", hover_color="darkred")
        self.abort_event.clear()
        self.log_textbox.delete("0.0", "end")
        self.scan_results = {} # Clear previous results
        threading.Thread(target=self.run_scan, daemon=True).start()

    def start_nuke_thread(self, filtered_results=None):
        self.review_button.configure(state="disabled")
        self.run_button.configure(state="disabled")
        self.abort_button.configure(state="normal", fg_color="red", hover_color="darkred")
        self.abort_event.clear()
        threading.Thread(target=self.run_nuke, args=(filtered_results,), daemon=True).start()

    def open_review_window(self):
        if not self.scan_results:
            return
        ReviewWindow(self, self.scan_results, self.start_nuke_thread)

    def abort_scan(self):
        self.abort_event.set()
        self.log("ABORTING... Please wait for running threads to finish.")
        self.abort_button.configure(state="disabled")

    def run_nuke(self, filtered_results=None):
        action = 'delete'
        self.log("-" * 30)
        self.log(f"STARTING REMEDIATION (Action: {action.upper()})")
        
        total_remediated = 0
        
        # Use filtered results if provided, otherwise use all scan results
        # Note: scan_results is now a dict of lists of dicts [{'id':..., 'subject':...}]
        # We need to extract just IDs for remediation
        
        data_source = filtered_results if filtered_results else self.scan_results
        
        # If data_source is from scan_results (all), we need to extract IDs
        # If data_source is from filtered_results (review), it's already {user: [ids]}
        
        users_to_nuke = list(data_source.keys())
        workers = 50
        self.progress_bar.set(0)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            # Create a function to handle remediation for a single user
            def nuke_user(user_email, items):
                # Extract IDs if items are dicts (from full scan results)
                msg_ids = []
                if items and isinstance(items[0], dict):
                    msg_ids = [item['id'] for item in items]
                else:
                    msg_ids = items # Already IDs (from review window)
                
                if not msg_ids:
                    return 0

                return remediate.delete_messages(user_email, msg_ids)

            future_to_user = {executor.submit(nuke_user, user, data_source[user]): user for user in users_to_nuke}
            
            completed_count = 0
            total_users = len(users_to_nuke)
            
            for future in concurrent.futures.as_completed(future_to_user):
                if self.abort_event.is_set():
                    self.log("Remediation Aborted by User.")
                    executor.shutdown(wait=False, cancel_futures=True)
                    break
                
                completed_count += 1
                self.progress_bar.set(completed_count / total_users)
                    
                user_email = future_to_user[future]
                try:
                    count = future.result()
                    self.log(f"[+] {user_email}: Remediated {count}")
                    total_remediated += count
                except Exception as e:
                    self.log(f"[!] Error remediating {user_email}: {e}")

        self.log("-" * 30)
        self.log(f"REMEDIATION COMPLETE. Total Remediated: {total_remediated}")
        
        self.run_button.configure(state="normal", text="Scan")
        self.review_button.configure(state="disabled")
        self.abort_button.configure(state="disabled", fg_color="gray", hover_color="darkgray")

    def run_scan(self):
        subject = self.subject_entry.get()
        sender = self.sender_entry.get()
        msg_id = self.msg_id_entry.get()
        days = int(self.days_entry.get())
        dry_run = True # Always dry run for the scan phase
        reset_sender = self.reset_sender_var.get()
        action = 'delete' # Implicit

        if not subject and not sender and not msg_id:
            self.log("ERROR: Please provide a Subject, Sender, OR Message ID.")
            self.run_button.configure(state="normal", text="Scan")
            return

        self.log(f"Starting Scan...")
        self.log(f"Days: {days}")
        if subject: self.log(f"Subject: {subject}")
        if sender: self.log(f"Sender: {sender}")
        if msg_id: self.log(f"Message ID: {msg_id}")
        self.log("-" * 30)

        # Redirect stdout to capture print statements from backend modules
        # This is a bit hacky but avoids rewriting the backend logic entirely
        # A better way would be to pass a logger callback to the backend functions
        
        try:
            # Handle Sender Remediation
            if reset_sender and sender:
                self.log(f"Attempting to reset cookies for sender: {sender}")
                if remediate.reset_signin_cookies(sender):
                    self.log("SUCCESS: Cookies reset.")
                else:
                    self.log("FAILED: Could not reset cookies.")

            # Search Logic
            users_to_scan = []
            
            # ALWAYS Scan All Active Users (Log Search disabled per user request)
            target = self.target_var.get()
            domain = None
            if "Staff" in target:
                domain = "example.com"
            elif "Students" in target:
                domain = "students.example.com"
            
            self.log(f"Fetching user list ({target})...")
            admin_service = auth.get_admin_service()
            users_to_scan = search.get_all_users(admin_service, domain=domain)
            #users_to_scan=["admin@example.com"]
            self.log(f"Found {len(users_to_scan)} active users.")

            if not users_to_scan:
                self.log("No users to scan. Finished.")
                self.run_button.configure(state="normal", text="Scan")
                return

            # Construct Query
            parts = []
            if sender:
                parts.append(f"from:{sender}")
            if subject:
                parts.append(f"subject:({subject})")
            if msg_id:
                parts.append(f"rfc822msgid:{msg_id}")
            query = " ".join(parts)
            if days:
                query += f" newer_than:{days}d"
            
            self.log(f"Gmail Query: {query}")

            # Parallel Execution
            workers = 50
            self.log(f"Scanning {len(users_to_scan)} users with {workers} threads...")
            self.progress_bar.set(0)
            
            total_found = 0
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                future_to_user = {executor.submit(main.process_user, user, query, action, dry_run): user for user in users_to_scan}
                
                completed_count = 0
                total_users = len(users_to_scan)
                
                for future in concurrent.futures.as_completed(future_to_user):
                    if self.abort_event.is_set():
                        self.log("Scan Aborted by User.")
                        executor.shutdown(wait=False, cancel_futures=True)
                        break

                    completed_count += 1
                    self.progress_bar.set(completed_count / total_users)
                    
                    try:
                        user_email, found, _, error, messages = future.result()
                        
                        if found > 0:
                            msg = f"[+] {user_email}: Found {found}"
                            self.log(msg)
                            for m in messages:
                                subj = m.get('subject', 'No Subject')
                                self.log(f"    Subject: {subj}", "yellow")
                            
                            total_found += found
                            self.scan_results[user_email] = messages
                            
                    except concurrent.futures.CancelledError:
                        pass # Future was cancelled
                    except Exception as e:
                         self.log(f"[!] Error scanning {user_email}: {e}")
                    
                    # Update status periodically (every 10 users or so to avoid spamming GUI)
                    # if completed_count % 10 == 0 or completed_count == total_users:
                    #      self.title(f"Phish in a barrel - {completed_count}/{total_users}")

            self.log("-" * 30)
            if self.abort_event.is_set():
                self.log("SCAN ABORTED")
            else:
                self.log("SCAN COMPLETE")
            
            self.log(f"Total Found: {total_found}")
            if total_found > 0:
                self.log("Ready to Nuke. Press 'Review & Nuke'.")
                self.review_button.configure(state="normal")

        except Exception as e:
            self.log(f"CRITICAL ERROR: {e}")
            import traceback
            self.log(traceback.format_exc())

        self.run_button.configure(state="normal", text="Scan")
        self.abort_button.configure(state="disabled", fg_color="gray", hover_color="darkgray")

if __name__ == "__main__":
    app = ctk.CTk()
    app.title("Phish in a barrel")
    app.geometry("1200x900")
    frame = PhishRemoverFrame(app)
    frame.pack(fill="both", expand=True)
    app.mainloop()
