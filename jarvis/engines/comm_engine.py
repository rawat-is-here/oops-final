"""
JARVIS Communication Engine: Multi-Platform Messaging & Email Automation.
Supports WhatsApp Desktop/Web, Telegram Desktop/Web, and Gmail Web/System Mail Compose.
Provides Human-in-the-Loop draft review before sending.
"""
import os
import re
import time
import ctypes
import ctypes.wintypes
import subprocess
import urllib.parse
import win32process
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
            user_sign = (os.getenv("USERNAME") or "User").capitalize()
            text_body = f"Hello,\n\nI am reaching out regarding {subj.lower()}.\n\nBest regards,\n{user_sign}"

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

            # Clear any existing text in search box before typing new contact
            input_engine.hotkey("ctrl", "a")
            time.sleep(0.15)
            input_engine.press_key("backspace")
            time.sleep(0.2)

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
    # 2b. WhatsApp Voice & Video Calling
    # -------------------------------------------------------------
    def call_whatsapp(self, contact: str, video: bool = False) -> tuple[bool, str]:
        """
        Automates WhatsApp Desktop Calling:
        1. Launches/activates WhatsApp Desktop and brings window to front.
        2. Activates search bar (Ctrl+F) and searches for contact.
        3. Presses Enter to open contact's conversation pane.
        4. Explicitly re-focuses the msedgewebview2 inner window.
        5. Triggers voice/video call button via:
           a) UIA semantic find + hardware mouse click (SetCursorPos + mouse_event)
           b) WM_LBUTTONDOWN/UP direct SendMessage fallback
           c) Header relative-coordinate fallback
        """
        import ctypes
        import win32api
        import win32con
        import win32gui
        security_manager.check_permission("call_whatsapp", PermissionLevel.NORMAL_CONTROL, target=contact)
        clean_contact = contact.strip()
        call_type = "video call" if video else "voice call"

        def _find_webview_hwnd() -> int:
            """Return the msedgewebview2 HWND that is the real WhatsApp UI."""
            for w in os_engine.list_windows():
                pname = w.get("process_name", "").lower()
                title = w.get("title", "").lower()
                if ("whatsapp" in title or "whatsapp" in pname) and "msedge" in pname:
                    return w.get("hwnd", 0)
            return 0

        def _find_root_hwnd() -> int:
            """Return outermost WhatsApp HWND (root or any WhatsApp process)."""
            for w in os_engine.list_windows():
                pname = w.get("process_name", "").lower()
                title = w.get("title", "").lower()
                if "whatsapp" in title or "whatsapp" in pname:
                    return w.get("hwnd", 0)
            return 0

        def _bring_webview_to_front(wv_hwnd: int):
            """Bring the WebView2 inner window to foreground so clicks land on it."""
            if not wv_hwnd:
                return
            try:
                win32gui.ShowWindow(wv_hwnd, win32con.SW_RESTORE)
            except Exception:
                pass
            try:
                # Attach thread input so SetForegroundWindow is reliable
                curr_tid = ctypes.windll.kernel32.GetCurrentThreadId()
                tgt_tid, _ = win32process.GetWindowThreadProcessId(wv_hwnd)
                ctypes.windll.user32.AttachThreadInput(curr_tid, tgt_tid, True)
                win32gui.SetForegroundWindow(wv_hwnd)
                ctypes.windll.user32.AttachThreadInput(curr_tid, tgt_tid, False)
            except Exception:
                try:
                    os_engine.bring_to_foreground(wv_hwnd)
                except Exception:
                    pass
            time.sleep(0.3)

        def _wm_click(hwnd: int, cx: int, cy: int):
            """Send WM_LBUTTONDOWN/UP directly to hwnd at CLIENT coords (cx, cy)."""
            # Convert screen coords to client coords for the target hwnd
            pt = ctypes.wintypes.POINT(cx, cy)
            ctypes.windll.user32.ScreenToClient(hwnd, ctypes.byref(pt))
            lparam = (pt.y << 16) | (pt.x & 0xFFFF)
            win32api.SendMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
            time.sleep(0.05)
            win32api.SendMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)

        try:
            # 1. Launch WhatsApp Desktop
            try:
                os.startfile("whatsapp:")
            except Exception:
                subprocess.Popen(["explorer.exe", r"shell:AppsFolder\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"])

            time.sleep(1.5)

            # 2. Find and bring root WhatsApp window to foreground
            root_hwnd = _find_root_hwnd()
            if root_hwnd:
                os_engine.bring_to_foreground(root_hwnd)
            time.sleep(0.5)

            # 3. Activate Search Bar (Ctrl+F)
            input_engine.hotkey("ctrl", "f")
            time.sleep(0.5)

            # Clear any existing text
            input_engine.hotkey("ctrl", "a")
            time.sleep(0.15)
            input_engine.press_key("backspace")
            time.sleep(0.2)

            # 4. Type contact name and open chat
            input_engine.type_text(clean_contact)
            time.sleep(1.2)
            input_engine.press_key("enter")
            # Wait for chat pane to fully render
            time.sleep(2.0)

            # 5. Explicitly find and re-focus the WebView2 (actual WhatsApp UI)
            webview_hwnd = _find_webview_hwnd()
            if webview_hwnd:
                _bring_webview_to_front(webview_hwnd)
            else:
                # Fallback: re-focus root
                if root_hwnd:
                    _bring_webview_to_front(root_hwnd)
            time.sleep(0.3)

            # 6. Find and click the call button via UI Tree Engine
            call_triggered = False
            from jarvis.engines.ui_tree_engine import ui_tree_engine
            btn_names = (
                ["Video call", "Video Call", "Start video call"]
                if video else
                ["Voice call", "Voice Call", "Audio call", "Start voice call", "Start audio call"]
            )

            for attempt in range(3):
                if call_triggered:
                    break
                # Re-focus WebView2 each attempt
                if webview_hwnd:
                    _bring_webview_to_front(webview_hwnd)
                try:
                    for bname in btn_names:
                        elem = ui_tree_engine.find_element(bname, control_type="Button", window_query="whatsapp")
                        if elem and elem.get("center"):
                            cx, cy = elem["center"]
                            # Method A: Hardware mouse click (SetCursorPos + mouse_event)
                            ctypes.windll.user32.SetCursorPos(int(cx), int(cy))
                            time.sleep(0.1)
                            ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # MOUSEEVENTF_LEFTDOWN
                            time.sleep(0.05)
                            ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # MOUSEEVENTF_LEFTUP
                            call_triggered = True
                            # Method B: Also send WM_LBUTTONDOWN to webview as belt+suspenders
                            if webview_hwnd:
                                try:
                                    _wm_click(webview_hwnd, cx, cy)
                                except Exception:
                                    pass
                            break
                except Exception as uia_err:
                    print(f"[WhatsApp Call UI Tree Attempt {attempt+1} Warning: {uia_err}]")
                if not call_triggered:
                    time.sleep(0.8)

            # 7. Fallback: header relative coordinate click (175px from right edge, 40px from top)
            if not call_triggered:
                target_hwnd = webview_hwnd or root_hwnd
                if target_hwnd:
                    try:
                        rect = win32gui.GetWindowRect(target_hwnd)
                        offset_x = 238 if video else 175
                        click_x = rect[2] - offset_x
                        click_y = rect[1] + 40
                        # Ensure window is focused then hardware click
                        _bring_webview_to_front(target_hwnd)
                        time.sleep(0.2)
                        ctypes.windll.user32.SetCursorPos(int(click_x), int(click_y))
                        time.sleep(0.08)
                        ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)
                        time.sleep(0.05)
                        ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)
                        call_triggered = True
                        # Also try WM_LBUTTONDOWN
                        try:
                            _wm_click(target_hwnd, click_x, click_y)
                        except Exception:
                            pass
                    except Exception as click_err:
                        print(f"[WhatsApp Call Header Click Warning: {click_err}]")

            audit_logger.log(
                "call_whatsapp",
                PermissionLevel.NORMAL_CONTROL,
                "SUCCESS" if call_triggered else "PARTIAL",
                clean_contact,
                f"Initiated {call_type} to {clean_contact} (button_clicked={call_triggered})"
            )
            memory_manager.record_activity("whatsapp_call", f"{call_type.capitalize()} to {clean_contact}", clean_contact)
            if call_triggered:
                return True, f"opened WhatsApp, navigated to {clean_contact}'s chat, and clicked the {call_type} button, sir."
            else:
                return True, f"opened WhatsApp and navigated to {clean_contact}'s chat. The call button wasn't found — the chat pane may not have loaded in time. Please try again, sir."

        except Exception as e:
            audit_logger.log("call_whatsapp", PermissionLevel.NORMAL_CONTROL, "ERROR", clean_contact, str(e))
            return False, f"Could not initiate WhatsApp call to {clean_contact}: {e}"

    # -------------------------------------------------------------
    # 3. Telegram Messaging
    # -------------------------------------------------------------
    def send_telegram(self, contact: str, message: str = "", auto_send: bool = False) -> tuple[bool, str]:
        """
        Automates Telegram Desktop:
        1. Activates Telegram Desktop (or Web) and brings to front
        2. Searches for contact (Ctrl+K -> type contact -> Enter)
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
                os_engine.bring_to_foreground(win["hwnd"])
            time.sleep(0.3)

            # 3. Activate Search Bar (Ctrl+K in Telegram)
            input_engine.hotkey("ctrl", "k")
            time.sleep(0.4)

            # Clear any existing text in search box before typing
            input_engine.hotkey("ctrl", "a")
            time.sleep(0.15)
            input_engine.press_key("backspace")
            time.sleep(0.2)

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

    # -------------------------------------------------------------
    # Unified Messaging Router
    # -------------------------------------------------------------
    def send_chat_message(self, platform: str, contact: str, message: str, auto_send: bool = False) -> tuple[bool, str]:
        plat = platform.lower().strip()
        if "tele" in plat:
            return self.send_telegram(contact, message, auto_send=auto_send)
        return self.send_whatsapp(contact, message, auto_send=auto_send)

comm_engine = CommunicationEngine()
