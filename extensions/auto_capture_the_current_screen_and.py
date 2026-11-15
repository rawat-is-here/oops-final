import sys
import os
import subprocess
import tempfile
import time

def capture_screen_and_ocr():
    """
    Capture the current screen and use OCR to extract visible text.
    """
    try:
        # Check if required libraries are available
        try:
            import pyautogui
        except ImportError:
            print("Error: 'pyautogui' is not installed. Please install it with: pip install pyautogui")
            return
        
        try:
            import pytesseract
        except ImportError:
            print("Error: 'pytesseract' is not installed. Please install it with: pip install pytesseract")
            return
        
        try:
            from PIL import Image
        except ImportError:
            print("Error: 'Pillow' is not installed. Please install it with: pip install Pillow")
            return

        # Check if Tesseract is installed
        try:
            pytesseract.get_tesseract_version()
        except Exception as e:
            print("Error: Tesseract OCR is not installed or not in PATH. Please install Tesseract and ensure it's in your system PATH.")
            print(f"Details: {e}")
            return

        # Capture the screen
        print("Capturing screen...")
        screenshot = pyautogui.screenshot()
        
        # Save screenshot to a temporary file
        temp_dir = tempfile.gettempdir()
        screenshot_path = os.path.join(temp_dir, "rcher_screenshot.png")
        screenshot.save(screenshot_path, "PNG")
        print(f"Screenshot saved to: {screenshot_path}")

        # Perform OCR
        print("Running OCR...")
        try:
            text = pytesseract.image_to_string(screenshot)
        except Exception as e:
            print(f"Error during OCR: {e}")
            return

        # Clean up temporary file
        try:
            os.remove(screenshot_path)
        except Exception:
            pass

        # Output the extracted text
        if text.strip():
            print("\n--- Extracted Text ---")
            print(text)
            print("--- End of Extracted Text ---")
        else:
            print("\nNo text was detected in the screenshot.")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    capture_screen_and_ocr()