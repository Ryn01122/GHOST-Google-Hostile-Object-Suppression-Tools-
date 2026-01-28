import customtkinter as ctk
# If running as package
try:
    from .auth import Auth
    from .config import Config
    from .blocker import Blocker
    from .utils import extract_id_from_url, generate_blocking_patterns
except ImportError:
    from auth import Auth
    from config import Config
    from blocker import Blocker
    from utils import extract_id_from_url, generate_blocking_patterns

import threading
import tkinter as tk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class DocBlockerFrame(ctk.CTkFrame):
    def __init__(self, master, config=None, **kwargs):
        super().__init__(master, **kwargs)

        self.root_config = config
        
        # Initialize Core
        self.log_buffer = []
        # Build UI first so it's not blank if init fails
        self.setup_ui()
        
        try:
            self.config = Config() # Local config (target audience options etc)
            
            # Determine Service Account Path
            sa_path = None
            if self.root_config:
                 sa_path = self.root_config.get('Global', {}).get('service_account_path')
            
            self.auth = Auth(service_account_path=sa_path)
            self.blocker = Blocker(self.auth, self.config)
            
            # Run startup check in thread
            threading.Thread(target=self.startup_check, daemon=True).start()
        except Exception as e:
            # We catch here but if setup_ui hasn't run, we can't log to console.
            # print to stdout at least
            print(f"CRITICAL ERROR during startup: {e}")
            if hasattr(self, 'console'):
                 self.log(f"CRITICAL ERROR during startup: {e}")

    def setup_ui(self):
        # Header (Optional inside tab, maybe remove or keep?) kEEP for now
        self.header = ctk.CTkLabel(self, text="DocBlocker", font=("Roboto", 24, "bold"))
        self.header.pack(pady=20)
        
        # Target Selection
        self.target_frame = ctk.CTkFrame(self)
        self.target_frame.pack(pady=10, padx=20, fill="x")
        
        self.target_label = ctk.CTkLabel(self.target_frame, text="Target Audience:")
        self.target_label.pack(side="left", padx=10)
        
        self.target_var = ctk.StringVar(value="Students")
        self.radio_students = ctk.CTkRadioButton(self.target_frame, text="Students", variable=self.target_var, value="Students")
        self.radio_students.pack(side="left", padx=10)
        self.radio_staff = ctk.CTkRadioButton(self.target_frame, text="Staff", variable=self.target_var, value="Staff")
        self.radio_staff.pack(side="left", padx=10)
        self.radio_both = ctk.CTkRadioButton(self.target_frame, text="Both", variable=self.target_var, value="Both")
        self.radio_both.pack(side="left", padx=10)

        # Input
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.pack(pady=10, padx=20, fill="x")
        
        self.url_entry = ctk.CTkEntry(self.input_frame, placeholder_text="Paste Google Drive URL or ID here", width=400)
        self.url_entry.pack(pady=15, padx=10)

        # Buttons
        self.btn_frame = ctk.CTkFrame(self)
        self.btn_frame.pack(pady=10)
        
        self.block_btn = ctk.CTkButton(self.btn_frame, text="BLOCK FILE", fg_color="#D32F2F", hover_color="#B71C1C", command=self.on_block)
        self.block_btn.pack(side="left", padx=10)

        self.clear_btn = ctk.CTkButton(self.btn_frame, text="Clear", fg_color="gray", command=lambda: self.url_entry.delete(0, 'end'))
        self.clear_btn.pack(side="left", padx=10)
        
        # Log Console
        self.console = ctk.CTkTextbox(self, width=560, height=200)
        self.console.pack(pady=20, padx=20)
        self.console.configure(state="disabled")

    def log(self, message):
        self.console.configure(state="normal")
        self.console.insert("end", f"> {message}\n")
        self.console.see("end")
        self.console.configure(state="disabled")
        print(message) # Also print to stdout

    def startup_check(self):
        # Silent loading
        try:
            self.ous = self.blocker.resolve_ous()
            self.log("Ready.")
        except Exception as e:
            self.log(f"Startup Failed: {e}")
            self.log("Please check 'service_account.json' and API permissions.")
        except Exception as e:
            self.log(f"Startup Failed: {e}")
            self.log("Please check 'service_account.json' and API permissions.")

    def on_block(self):
        url_input = self.url_entry.get().strip()
        if not url_input:
            self.log("Error: Please enter a URL or ID.")
            return

        target_mode = self.target_var.get()
        targets = []
        
        if target_mode == "Both":
             # Optimization: If "Both", use the Root "Organization" OU to cover everyone
             targets.extend(self.ous.get("Both", []))
        else:
            # Otherwise extend the specific list
            targets.extend(self.ous.get(target_mode, []))

        if not targets:
            self.log(f"Error: No targets found for mode '{target_mode}'.")
            return

        # Disable button
        self.block_btn.configure(state="disabled")
        
        # Run in thread
        threading.Thread(target=self._run_block, args=(url_input, targets)).start()

    def _run_block(self, url_input, targets):
        try:
            # 1. Extract ID
            doc_id = extract_id_from_url(url_input)
            
            patterns = []
            if doc_id:
                self.log(f"Detected Doc ID: {doc_id}")
                patterns = generate_blocking_patterns(doc_id)
                self.log(f"Generated {len(patterns)} wildcard patterns to block.")
            else:
                self.log("No specific Doc ID found, blocking raw URL.")
                patterns = [url_input]

            self.log(f"Blocking {len(patterns)} items for {len(targets)} OUs...")
            self.blocker.block_url(patterns, targets)
            self.log("Block applied successfully!")
            self.url_entry.delete(0, 'end')
        except Exception as e:
            self.log(f"Blocking Failed: {e}")
        finally:
            self.block_btn.configure(state="normal")

if __name__ == "__main__":
    app = ctk.CTk()
    app.title("DocBlocker")
    app.geometry("600x500")
    frame = DocBlockerFrame(app)
    frame.pack(fill="both", expand=True)
    app.mainloop()
