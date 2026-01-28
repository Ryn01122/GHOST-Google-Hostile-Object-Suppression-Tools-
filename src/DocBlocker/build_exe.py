import PyInstaller.__main__
import customtkinter
import os
import sys

# Get customtkinter path for data inclusion
ctk_path = os.path.dirname(customtkinter.__file__)

PyInstaller.__main__.run([
    'main.py',
    '--name=DocBlocker',
    '--onefile',
    '--noconsole',
    f'--add-data={ctk_path};customtkinter',
    '--clean',
    '--icon=NONE' # Default icon for now
])
