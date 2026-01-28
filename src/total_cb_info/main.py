import customtkinter as ctk
# Relative import for package, fallback for script
try:
    from . import backend
except ImportError:
    import backend
import threading

class AssetManagerFrame(ctk.CTkFrame):
    def __init__(self, master, config=None, **kwargs):
        super().__init__(master, **kwargs)

        self.config = config
        
        # Override backend config
        if self.config:
            global_conf = self.config.get('Global', {})
            
            sa_path = global_conf.get('service_account_path')
            if sa_path:
                backend.SERVICE_ACCOUNT_FILE = sa_path
                
            admin_email = global_conf.get('admin_email')
            if admin_email:
                backend.ADMIN_USER_EMAIL = admin_email

        # Layout Logic (unchanged mostly, but self is frame now)
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1) # Detail frame expands

        # Title
        self.title_label = ctk.CTkLabel(self, text="Chromebook Asset Manager", font=("Arial", 24, "bold"))
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")

        # Search Frame
        self.search_frame = ctk.CTkFrame(self)
        self.search_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.search_frame.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(self.search_frame, placeholder_text="Enter Serial Number")
        self.search_entry.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        self.search_entry.bind("<Return>", self.search_event)

        self.search_button = ctk.CTkButton(self.search_frame, text="Search", command=self.search_event)
        self.search_button.grid(row=0, column=1, padx=10, pady=10)

        # Details Frame
        self.details_frame = ctk.CTkScrollableFrame(self, label_text="Device Details")
        self.details_frame.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self.details_frame.grid_columnconfigure(1, weight=1)
        
        # Dictionary to hold label widgets for easy updates
        self.info_labels = {}
        self.fields = [
            ("Status", "status"),
            ("User", "annotatedUser"), # Fallback to recentUsers if empty? Logic in search
            ("Org Unit", "orgUnitPath"),
            ("Model", "model"),
            ("Serial Number", "serialNumber"),
            ("OS Version", "osVersion"),
            ("MAC Address", "macAddress"), # deeply nested
            ("Last Sync", "lastSync"),
            ("AUE Date", "autoUpdateExpiration"),
            ("Location", "annotatedLocation"),
            ("Notes", "notes")
        ]
        
        for i, (label_text, key) in enumerate(self.fields):
            lbl = ctk.CTkLabel(self.details_frame, text=f"{label_text}:", font=("Arial", 12, "bold"))
            lbl.grid(row=i, column=0, padx=10, pady=5, sticky="e")
            
            val = ctk.CTkLabel(self.details_frame, text="-", wraplength=350, justify="left")
            val.grid(row=i, column=1, padx=10, pady=5, sticky="w")
            self.info_labels[key] = val

        # Update Frame
        self.update_frame = ctk.CTkFrame(self)
        self.update_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.update_frame.grid_columnconfigure(0, weight=1)
        
        self.asset_tag_label = ctk.CTkLabel(self.update_frame, text="Asset Tag:")
        self.asset_tag_label.grid(row=0, column=0, padx=10, pady=5, sticky="w")

        self.asset_tag_entry = ctk.CTkEntry(self.update_frame, placeholder_text="Asset Tag")
        self.asset_tag_entry.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        
        self.update_button = ctk.CTkButton(self.update_frame, text="Update Asset Tag", command=self.update_event, state="disabled")
        self.update_button.grid(row=1, column=1, padx=10, pady=(0, 10))

        # Status Bar
        self.status_label = ctk.CTkLabel(self, text="Ready", text_color="gray")
        self.status_label.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="ew")

        # Internal state
        self.current_device_id = None

    def search_event(self, event=None):
        serial = self.search_entry.get().strip()
        if not serial:
            return
        
        self.status_label.configure(text="Searching...", text_color="blue")
        self.search_button.configure(state="disabled")
        self.clear_info()
        
        # Threading to prevent GUI freeze
        threading.Thread(target=self.run_search, args=(serial,)).start()

    def run_search(self, serial):
        try:
            device = backend.lookup_device(serial)
            if device:
                self.after(0, self.display_device, device)
            else:
                self.after(0, self.show_error, "Device not found.")
        except Exception as e:
            self.after(0, self.show_error, str(e))

    def display_device(self, device):
        self.current_device_id = device.get('deviceId')
        
        # Parse complex fields
        display_data = {}
        for label_text, key in self.fields:
            if key == "user":
                # Logic for user display: Annotated User > Last Logged In User
                val = device.get("annotatedUser")
                if not val and device.get("recentUsers"):
                     val = device.get("recentUsers")[0].get("email") + " (Last Login)"
                display_data[key] = val or "-"
            elif key == "macAddress":
                val = device.get("macAddress")
                if not val and device.get("activeTimeRanges"): # sometimes it's elsewhere, but usually top level
                     pass 
                display_data[key] = val or "-"
            else:
                display_data[key] = device.get(key, "-")

        # Update UI Labels
        for label_text, key in self.fields:
             # Handle special mapping for user which I messed up in keys list above
             # Let's fix the mapping in the loop logic actually
             
             clean_key = key
             val = ""
             
             if key == "annotatedUser":
                 val = device.get("annotatedUser")
                 if not val and device.get("recentUsers"):
                     val = f"{device.get('recentUsers')[0].get('email')} (Last Login)"
             elif key == "macAddress":
                 val = device.get("macAddress") 
             else:
                 val = device.get(key)
                 
             self.info_labels[key].configure(text=str(val) if val else "-")

        # Asset Tag
        current_asset_tag = device.get("annotatedAssetId", "")
        self.asset_tag_entry.delete(0, "end")
        self.asset_tag_entry.insert(0, current_asset_tag)
        
        self.status_label.configure(text="Device Found", text_color="green")
        self.search_button.configure(state="normal")
        self.update_button.configure(state="normal")

    def show_error(self, message):
        self.status_label.configure(text=f"Error: {message}", text_color="red")
        self.search_button.configure(state="normal")
        self.current_device_id = None
        self.update_button.configure(state="disabled")

    def clear_info(self):
        for lbl in self.info_labels.values():
            lbl.configure(text="-")
        self.asset_tag_entry.delete(0, "end")
        self.current_device_id = None
        self.update_button.configure(state="disabled")

    def update_event(self):
        if not self.current_device_id:
            return
            
        new_tag = self.asset_tag_entry.get().strip()
        self.status_label.configure(text="Updating...", text_color="blue")
        self.update_button.configure(state="disabled")
        
        threading.Thread(target=self.run_update, args=(self.current_device_id, new_tag)).start()

    def run_update(self, resource_id, new_tag):
        try:
            backend.update_device_asset_tag(resource_id, new_tag)
            self.after(0, self.update_success)
        except Exception as e:
            self.after(0, self.show_error, f"Update failed: {str(e)}")

    def update_success(self):
        self.status_label.configure(text="Asset Tag Updated Successfully!", text_color="green")
        self.update_button.configure(state="normal")

if __name__ == "__main__":
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    app = ctk.CTk()
    app.geometry("600x700")
    app.title("Chromebook Asset Manager")
    frame = AssetManagerFrame(app)
    frame.pack(fill="both", expand=True)
    app.mainloop()
