import customtkinter as ctk
import os
import sys
import json
from PIL import Image

# Use the directory of the script as the base path for assets and imports
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

# Import tool classes
# We use try-except blocks to allow the launcher to run even if one tool is broken
try:
    from CN2.ui import CalendarNukeFrame
except ImportError as e:
    CalendarNukeFrame = None
    print(f"Could not import CalendarNukeFrame: {e}")

try:
    from DocBlocker.gui import DocBlockerFrame
except ImportError as e:
    DocBlockerFrame = None
    print(f"Could not import DocBlockerFrame: {e}")

try:
    from phish_in_a_barrel.phish_in_a_barrel import PhishRemoverFrame
except ImportError as e:
    PhishRemoverFrame = None
    print(f"Could not import PhishRemoverFrame: {e}")

try:
    from total_cb_info.main import AssetManagerFrame
except ImportError as e:
    AssetManagerFrame = None
    print(f"Could not import AssetManagerFrame: {e}")




class GhostLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("GHOST Launcher")
        self.geometry("1400x900")
        
        # Load Config
        config_path = os.path.join(BASE_DIR, "config.json")
        try:
            with open(config_path, "r") as f:
                self.config = json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            self.config = {}

        # Set Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        
        # Logo
        try:
            logo_path = os.path.join(BASE_DIR, "assets", "ghost_logo_new.jpg")
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                
                # Set Window Icon
                # iconphoto requires a Tkinter PhotoImage. CTkImage isn't directly compatible for this specific call usually,
                # but we can use ImageTk or just try passing the CTkImage object's internal tk_image if available?
                # Actually, customtkinter apps are tk apps. We can use ImageTk.PhotoImage(img)
                # But we need to keep a reference.
                from PIL import ImageTk
                self.icon_photo = ImageTk.PhotoImage(img)
                self.iconphoto(False, self.icon_photo)
                self.wm_iconbitmap() # clear bitmap if any to ensure photo icon is used (sometimes needed on windows)

                # Resize keeping aspect ratio for Sidebar
                base_width = 180
                w_percent = (base_width / float(img.size[0]))
                h_size = int((float(img.size[1]) * float(w_percent)))
                self.logo_image = ctk.CTkImage(light_image=img, dark_image=img, size=(base_width, h_size))
                
                self.logo_label = ctk.CTkLabel(self.sidebar_frame, image=self.logo_image, text="")
                self.logo_label.pack(pady=20, padx=10)
        except Exception as e:
            print(f"Error loading logo: {e}")


        
        # Spacer to push settings to bottom
        self.sidebar_frame.grid_rowconfigure(3, weight=1)

        # Settings Button
        settings_icon_path = os.path.join(BASE_DIR, "assets", "settings_gear_icon_1768222706727.png")
        self.settings_image = None
        if os.path.exists(settings_icon_path):
             try:
                 img = Image.open(settings_icon_path)
                 self.settings_image = ctk.CTkImage(light_image=img, dark_image=img, size=(30, 30))
             except Exception as e:
                 print(f"Error loading settings icon: {e}")

        self.settings_button = ctk.CTkButton(self.sidebar_frame, 
                                             text="", 
                                             image=self.settings_image, 
                                             width=40, 
                                             height=40,
                                             fg_color="transparent",
                                             hover_color=("gray75", "gray25"),
                                             command=self.open_settings)
        # If no image, show text
        if not self.settings_image:
            self.settings_button.configure(text="⚙")

        self.settings_button.pack(side="bottom", pady=20, padx=20)


        # --- Main Tabview ---
        self.tabview = ctk.CTkTabview(self, anchor="nw")
        self.tabview.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        # --- Initialize Tabs ---
        self.tabs = {}
        
        # Tool Definition: (Name, Class)
        tools = [
            ("Calendar Nuke", CalendarNukeFrame),
            ("DocBlocker", DocBlockerFrame),
            ("Phish Remover", PhishRemoverFrame),
            ("Asset Manager", AssetManagerFrame)
        ]

        for name, tool_class in tools:
            self.tabview.add(name)
            if tool_class:
                # Initialize the frame inside the tab
                # We pass the master as the tab's frame
                try:
                    frame = tool_class(master=self.tabview.tab(name), config=self.config)
                    frame.pack(fill="both", expand=True)
                    self.tabs[name] = frame
                except Exception as e:
                    err_lbl = ctk.CTkLabel(self.tabview.tab(name), text=f"Error loading tool: {e}", text_color="red")
                    err_lbl.pack(pady=20)
                    print(f"Error initializing {name}: {e}")
            else:
                 ctk.CTkLabel(self.tabview.tab(name), text="Tool not found or failed to import.", text_color="orange").pack(pady=20)
        
        # Select first tab
        if tools:
            self.tabview.set(tools[0][0])

    def change_appearance_mode_event(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)

    def open_settings(self):
        settings_window = ctk.CTkToplevel(self)
        settings_window.title("Settings")
        settings_window.geometry("400x300")
        settings_window.attributes("-topmost", True)
        
        # Appearance Mode
        lbl = ctk.CTkLabel(settings_window, text="Appearance Mode:", anchor="w")
        lbl.pack(padx=20, pady=(20, 0), anchor="w")
        
        option_menu = ctk.CTkOptionMenu(settings_window, values=["Dark", "Light", "System"],
                                        command=self.change_appearance_mode_event)
        option_menu.set(ctk.get_appearance_mode())
        option_menu.pack(padx=20, pady=(10, 20), anchor="w")
        
        # Close Button
        close_btn = ctk.CTkButton(settings_window, text="Close", command=settings_window.destroy)
        close_btn.pack(side="bottom", pady=20)


if __name__ == "__main__":
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    app = GhostLauncher()
    app.mainloop()
