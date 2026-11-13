"""
JARVIS Communication Engine: Multi-Platform Messaging & Email Automation.
Supports WhatsApp Desktop/Web, Telegram Desktop/Web, and Gmail Web/System Mail Compose.
Provides Human-in-the-Loop draft review before sending.
"""
import os
import re
import time
import subprocess
import urllib.parse
from jarvis.config.security_policy import security_manager, PermissionLevel
from jarvis.memory.audit_logger import audit_logger
from jarvis.memory.memory_manager import memory_manager
from jarvis.engines.os_engine import os_engine
from jarvis.engines.input_engine import input_engine

class CommunicationEngine:
    def __init__(self):
        self.last_draft = {}

    # -------------------------------------------------------------
    # 1. Email Composition & Review
    # -------------------------------------------------------------
    def draft_email(self, recipient: str, subject: str = "", body: str = "", open_composer: bool = True) -> tuple[bool, str]:
        """
        Drafts an email, formats subject and body, and presents it to the user.
        Opens Gmail Web or native Mail composer so the user reviews the exact draft on screen.
        """
        security_manager.check_permission("draft_email", PermissionLevel.NORMAL_CONTROL, target=recipient)

        to_addr = recipient.strip()
        # Resolve contact name to email if stored in preferences (e.g. tejas -> tejas@...)
        saved_email = memory_manager.get_preference(f"{to_addr.lower()}_email")
        if saved_email:
            to_addr = saved_email

        # Smart fallback for subject & body if user didn't specify both
        subj = subject.strip() if subject else ""
        text_body = body.strip() if body else ""

        if not subj and text_body:
            # Generate a 3-5 word subject from body
            words = text_body.split()
            subj = " ".join(words[:5]).capitalize()
            if len(words) > 5:
                subj += "..."
        elif not subj:
            subj = f"Message for {to_addr}"

        if not text_body:
            text_body = f"Hello,\n\nI am reaching out regarding {subj.lower()}.\n\nBest regards,\nAkash"

        # Store draft for audit and memory
        self.last_draft = {
            "recipient": to_addr,
            "subject": subj,
            "body": text_body,
            "timestamp": time.time()
        }
        memory_manager.record_activity("email_draft", f"To: {to_addr} | Subj: {subj}", to_addr)

        # Open in Gmail Web Compose so the user visually sees and reviews the drafted email
        if open_composer:
            enc_to = urllib.parse.quote(to_addr)
            enc_su = urllib.parse.quote(subj)
            enc_body = urllib.parse.quote(text_body)
            gmail_url = f"https://mail.google.com/mail/?view=cm&fs=1&to={enc_to}&su={enc_su}&body={enc_body}"

            try:
                subprocess.Popen(["cmd", "/c", "start", "", gmail_url], shell=True)
                audit_logger.log(
                    action="draft_email",
                    level=PermissionLevel.NORMAL_CONTROL,
                    status="SUCCESS",
                    target=to_addr,
                    details=f"Subject: {subj} | Body length: {len(text_body)}"
                )
                note = f"Drafted email to {to_addr} with subject '{subj}' and opened the preview composer on your screen. Please review it before sending."
                return True, note
            except Exception as e:
                # Fallback to mailto protocol
                try:
                    mailto_url = f"mailto:{enc_to}?subject={enc_su}&body={enc_body}"
                    os.startfile(mailto_url)
                    return True, f"Drafted email to {to_addr} and opened your system mail composer for review."
                except Exception as mail_err:
                    audit_logger.log("draft_email", PermissionLevel.NORMAL_CONTROL, "ERROR", to_addr, str(mail_err))
                    return False, f"Failed to open email composer: {mail_err}"

        return True, f"Drafted email to {to_addr} with subject '{subj}'."

    # -------------------------------------------------------------
    # 2. WhatsApp Messaging
    # -------------------------------------------------------------
    def send_whatsapp(self, contact: str, message: str = "", auto_send: bool = False) -> tuple[bool, str]:
        """
        Automates WhatsApp Desktop:
        1. Activates WhatsApp Desktop and brings window to front
        2. Searches for the contact (Ctrl+F -> type contact -> Enter)
        3. Pre-fills message in the chat (if provided)
        4. Sends (if auto_send=True) or leaves it ready for user review.
        """
        security_manager.check_permission("send_whatsapp", PermissionLevel.NORMAL_CONTROL, target=contact)
        clean_contact = contact.strip()
        clean_msg = message.strip() if message else ""

        try:
            # 1. Launch WhatsApp Desktop
            try:
                os.startfile("whatsapp:")
            except Exception:
                subprocess.Popen(["explorer.exe", r"shell:AppsFolder\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"])

            time.sleep(1.2)

            # 2. Bring window to foreground
            win = os_engine.find_window("WhatsApp")
            if win and win.get("hwnd"):
                import win32gui, win32con
                win32gui.ShowWindow(win["hwnd"], win32con.SW_RESTORE)
                time.sleep(0.1)
                try:
                    win32gui.SetForegroundWindow(win["hwnd"])
                except Exception:
                    pass

            time.sleep(0.3)

            # 3. Activate Search Bar (Ctrl+F)
            input_engine.hotkey("ctrl", "f")
            time.sleep(0.4)

            # 4. Type contact name
            input_engine.type_text(clean_contact)
            time.sleep(1.0)

            # 5. Open chat (Enter)
            input_engine.press_key("enter")
            time.sleep(0.6)

            # 6. Type message if provided
            if clean_msg:
                input_engine.type_text(clean_msg)
                time.sleep(0.3)
                if auto_send:
                    input_engine.press_key("enter")
                    audit_logger.log("send_whatsapp", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact, f"Sent: '{clean_msg}'")
                    return True, f"opened WhatsApp, selected {clean_contact}, and sent your message: '{clean_msg}'"
                else:
                    audit_logger.log("send_whatsapp", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact, f"Typed: '{clean_msg}' (Awaiting Review)")
                    return True, f"opened WhatsApp, navigated to {clean_contact}, and typed '{clean_msg}' in the chat box for your review"
            else:
                audit_logger.log("open_whatsapp_chat", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact)
                return True, f"opened WhatsApp and navigated directly to your chat with {clean_contact}"

        except Exception as e:
            audit_logger.log("send_whatsapp", PermissionLevel.NORMAL_CONTROL, "ERROR", clean_contact, str(e))
            return False, f"Could not automate WhatsApp: {e}"

    # -------------------------------------------------------------
    # 3. Telegram Messaging
    # -------------------------------------------------------------
    def send_telegram(self, contact: str, message: str = "", auto_send: bool = False) -> tuple[bool, str]:
        """
        Automates Telegram Desktop:
        1. Activates Telegram Desktop (or Web) and brings to front
        2. Searches for contact (Ctrl+K or Ctrl+F -> type contact -> Enter)
        3. Pre-fills message (if provided)
        4. Sends or leaves for user review.
        """
        security_manager.check_permission("send_telegram", PermissionLevel.NORMAL_CONTROL, target=contact)
        clean_contact = contact.strip()
        clean_msg = message.strip() if message else ""

        try:
            # 1. Launch Telegram Desktop
            tele_exe = os.path.expandvars(r"%APPDATA%\Telegram Desktop\Telegram.exe")
            if os.path.exists(tele_exe):
                subprocess.Popen([tele_exe])
            else:
                try:
                    subprocess.Popen(["explorer.exe", r"shell:AppsFolder\Telegram.TelegramDesktop"])
                except Exception:
                    subprocess.Popen(["cmd", "/c", "start", "", "https://web.telegram.org"], shell=True)

            time.sleep(1.2)

            # 2. Bring window to foreground
            win = os_engine.find_window("Telegram")
            if win and win.get("hwnd"):
                import win32gui, win32con
                win32gui.ShowWindow(win["hwnd"], win32con.SW_RESTORE)
                time.sleep(0.1)
                try:
                    win32gui.SetForegroundWindow(win["hwnd"])
                except Exception:
                    pass

            time.sleep(0.3)

            # 3. Activate Search Bar (Ctrl+K in Telegram)
            input_engine.hotkey("ctrl", "k")
            time.sleep(0.4)

            # 4. Type contact name
            input_engine.type_text(clean_contact)
            time.sleep(1.0)

            # 5. Open chat (Enter)
            input_engine.press_key("enter")
            time.sleep(0.6)

            # 6. Type message if provided
            if clean_msg:
                input_engine.type_text(clean_msg)
                time.sleep(0.3)
                if auto_send:
                    input_engine.press_key("enter")
                    audit_logger.log("send_telegram", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact, f"Sent: '{clean_msg}'")
                    return True, f"opened Telegram, selected {clean_contact}, and sent your message: '{clean_msg}'"
                else:
                    audit_logger.log("send_telegram", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact, f"Typed: '{clean_msg}' (Awaiting Review)")
                    return True, f"opened Telegram, navigated to {clean_contact}, and typed '{clean_msg}' in the chat box for your review"
            else:
                audit_logger.log("open_telegram_chat", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact)
                return True, f"opened Telegram and navigated directly to your chat with {clean_contact}"

        except Exception as e:
            audit_logger.log("send_telegram", PermissionLevel.NORMAL_CONTROL, "ERROR", clean_contact, str(e))
            return False, f"Could not automate Telegram: {e}"
            if win and win.get("hwnd"):
                os_engine.bring_to_foreground(win["hwnd"])
                time.sleep(0.3)

            # 3. Activate Search Bar (Ctrl+K in Telegram)
            input_engine.hotkey("ctrl", "k")
            time.sleep(0.4)

            # 4. Type contact name
            input_engine.type_text(clean_contact)
            time.sleep(1.0)

            # 5. Open chat (Enter)
            input_engine.press_key("enter")
            time.sleep(0.6)

            # 6. Type the message
            input_engine.type_text(clean_msg)
            time.sleep(0.3)

            # 7. Deliver or leave for review
            if auto_send:
                input_engine.press_key("enter")
                audit_logger.log("send_telegram", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact, f"Sent: '{clean_msg}'")
                return True, f"opened Telegram, selected {clean_contact}, and sent your message: '{clean_msg}'"
            else:
                audit_logger.log("send_telegram", PermissionLevel.NORMAL_CONTROL, "SUCCESS", clean_contact, f"Typed: '{clean_msg}' (Awaiting Review)")
                return True, f"opened Telegram, navigated to {clean_contact}, and typed '{clean_msg}' in the chat box for your review"

        except Exception as e:
            audit_logger.log("send_telegram", PermissionLevel.NORMAL_CONTROL, "ERROR", clean_contact, str(e))
            return False, f"Could not automate Telegram: {e}"

    # -------------------------------------------------------------
    # Unified Messaging Router
    # -------------------------------------------------------------
    def send_chat_message(self, platform: str, contact: str, message: str, auto_send: bool = False) -> tuple[bool, str]:
        plat = platform.lower().strip()
        if "tele" in plat:
            return self.send_telegram(contact, message, auto_send=auto_send)
        return self.send_whatsapp(contact, message, auto_send=auto_send)

comm_engine = CommunicationEngine()
