import json
import os
import sys

def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(get_base_path(), 'config.json')

DEFAULT_CONFIG = {
    "admin_email": "admin@example.com", 
    "staff_ou_id": "",
    "student_ou_id": "",
    "staff_domain": "example.com",
    "student_domain": "students.example.com"
}

class Config:
    def __init__(self):
        self.config = DEFAULT_CONFIG
        self.load()

    def load(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                self.config.update(json.load(f))
        # Do not auto-create config.json, user should rename template

    def save(self):
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=4)

    def get(self, key):
        return self.config.get(key)

    def set(self, key, value):
        self.config[key] = value
        self.save()
