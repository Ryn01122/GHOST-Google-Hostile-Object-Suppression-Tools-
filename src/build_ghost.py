import PyInstaller.__main__
import os
import sys

# Ensure we are in the GHOST directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

args = [
    'GHOST.pyw',
    '--name=GHOST',
    '--onefile',
    '--noconsole',
    '--icon=ghost_logo_new (1).ico',
    '--add-data=assets;assets',
    '--add-data=service_account_template.txt;.',
    '--add-data=config_template.txt;.',
    # Hidden imports for all tools
    '--hidden-import=PIL._tkinter_finder',
    '--hidden-import=customtkinter',
    '--hidden-import=googleapiclient.discovery',
    '--hidden-import=google.oauth2.service_account',
    '--hidden-import=CN2.ui',
    '--hidden-import=DocBlocker.gui',
    '--hidden-import=phish_in_a_barrel.phish_in_a_barrel',
    '--hidden-import=total_cb_info.main',
    '--hidden-import=meet_cleaver.ui',
    '--hidden-import=pkg_resources.extern', 
    '--clean'
]

if __name__ == '__main__':
    PyInstaller.__main__.run(args)
