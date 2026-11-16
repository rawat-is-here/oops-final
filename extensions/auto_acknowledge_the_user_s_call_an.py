import sys
import os

def main():
    try:
        # Acknowledge the user's call and confirm readiness
        print("Hello! I am R-CHER. I have received your call and I am ready to assist you.")
        print("How can I help you today?")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()