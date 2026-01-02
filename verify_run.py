import sys
import os

# Add current dir to path
sys.path.append(os.getcwd())

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
import main

def test_startup():
    print("Starting verification...")
    # Create App
    # Check if app instance already exists (unlikely in fresh process, but good practice)
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    
    try:
        print("Initializing MainWindow...")
        window = main.MainWindow()
        window.show()
        print("MainWindow initialized successfully.")
        
        # Check Sidebar population
        print("Checking Sidebar...")
        # Accessing internal sidebar object to verify it has items
        if window.sidebar.layout():
            count = window.sidebar.layout().count()
        print(f"Sidebar has {count} items.")
        
        # Close after 2 seconds
        QTimer.singleShot(2000, app.quit)
        
        print("Entering Event Loop for 2 seconds...")
        app.exec()
        print("Application closed normally.")
        
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    test_startup()
