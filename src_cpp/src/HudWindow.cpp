#include "../include/HudWindow.hpp"
#include <iostream>

namespace Jarvis {

const wchar_t* CLASS_NAME = L"JarvisNativeHudClass";

HudWindow::HudWindow()
    : hwnd_(NULL),
      hInstance_(NULL),
      isRunning_(false),
      screenWidth_(0),
      screenHeight_(0),
      windowWidth_(420),
      windowHeight_(180),
      hFontTitle_(NULL),
      hFontStatus_(NULL),
      hFontSub_(NULL),
      hBgBrush_(NULL),
      hBorderPen_(NULL),
      hAccentPen_(NULL),
      statusText_(L"R-CHER ONLINE — STANDBY"),
      transcriptText_(L"Reliable Companion Handling Everyday Requests"),
      latencyText_(L"Core Latency: 0.1ms | WAL Active") {}

HudWindow::~HudWindow() {
    close();
}

HudWindow& HudWindow::getInstance() {
    static HudWindow instance;
    return instance;
}

LRESULT CALLBACK HudWindow::WndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam) {
    HudWindow* hud = reinterpret_cast<HudWindow*>(GetWindowLongPtr(hwnd, GWLP_USERDATA));

    switch (msg) {
        case WM_PAINT: {
            PAINTSTRUCT ps;
            HDC hdc = BeginPaint(hwnd, &ps);

            RECT clientRect;
            GetClientRect(hwnd, &clientRect);

            // Double buffering
            HDC memDC = CreateCompatibleDC(hdc);
            HBITMAP memBitmap = CreateCompatibleBitmap(hdc, clientRect.right, clientRect.bottom);
            HGDIOBJ oldBitmap = SelectObject(memDC, memBitmap);

            // Deep futuristic background (#0B0F19)
            HBRUSH bgBrush = CreateSolidBrush(RGB(11, 15, 25));
            FillRect(memDC, &clientRect, bgBrush);
            DeleteObject(bgBrush);

            // Glowing cyan border (#00E5FF)
            HPEN borderPen = CreatePen(PS_SOLID, 2, RGB(0, 229, 255));
            HGDIOBJ oldPen = SelectObject(memDC, borderPen);
            HGDIOBJ oldBrush = SelectObject(memDC, GetStockObject(NULL_BRUSH));
            RoundRect(memDC, 2, 2, clientRect.right - 2, clientRect.bottom - 2, 16, 16);

            // Header accent line
            MoveToEx(memDC, 20, 48, NULL);
            LineTo(memDC, clientRect.right - 20, 48);

            // Draw Title: "R-CHER // NATIVE HUD"
            SetBkMode(memDC, TRANSPARENT);
            SetTextColor(memDC, RGB(0, 229, 255));
            SelectObject(memDC, hud ? hud->hFontTitle_ : GetStockObject(DEFAULT_GUI_FONT));
            TextOutW(memDC, 22, 16, L"R-CHER // NATIVE HUD", 20);

            // Pulsing online dot
            HBRUSH cyanBrush = CreateSolidBrush(RGB(0, 255, 170));
            HGDIOBJ oldB = SelectObject(memDC, cyanBrush);
            Ellipse(memDC, clientRect.right - 36, 22, clientRect.right - 24, 34);
            SelectObject(memDC, oldB);
            DeleteObject(cyanBrush);

            // Draw Status / Action text
            SetTextColor(memDC, RGB(255, 255, 255));
            SelectObject(memDC, hud ? hud->hFontStatus_ : GetStockObject(DEFAULT_GUI_FONT));
            if (hud) {
                TextOutW(memDC, 22, 60, hud->statusText_.c_str(), static_cast<int>(hud->statusText_.length()));
            }

            // Draw Transcript / Voice text
            SetTextColor(memDC, RGB(180, 205, 237));
            SelectObject(memDC, hud ? hud->hFontSub_ : GetStockObject(DEFAULT_GUI_FONT));
            if (hud) {
                TextOutW(memDC, 22, 95, hud->transcriptText_.c_str(), static_cast<int>(hud->transcriptText_.length()));
            }

            // Draw Telemetry footer
            SetTextColor(memDC, RGB(90, 130, 175));
            if (hud) {
                TextOutW(memDC, 22, 135, hud->latencyText_.c_str(), static_cast<int>(hud->latencyText_.length()));
            }

            // BitBlt double buffer to screen
            BitBlt(hdc, 0, 0, clientRect.right, clientRect.bottom, memDC, 0, 0, SRCCOPY);

            // Cleanup
            SelectObject(memDC, oldPen);
            SelectObject(memDC, oldBrush);
            DeleteObject(borderPen);
            SelectObject(memDC, oldBitmap);
            DeleteObject(memBitmap);
            DeleteDC(memDC);

            EndPaint(hwnd, &ps);
            return 0;
        }

        case WM_NCHITTEST: {
            // Make the entire window draggable without title bar
            LRESULT hit = DefWindowProcW(hwnd, msg, wParam, lParam);
            if (hit == HTCLIENT) return HTCAPTION;
            return hit;
        }

        case WM_DESTROY: {
            PostQuitMessage(0);
            return 0;
        }
    }
    return DefWindowProcW(hwnd, msg, wParam, lParam);
}

bool HudWindow::initialize(HINSTANCE hInstance) {
    if (hwnd_) return true;

    hInstance_ = hInstance ? hInstance : GetModuleHandle(NULL);

    WNDCLASSEXW wc = { sizeof(wc) };
    wc.cbClsExtra = 0;
    wc.cbWndExtra = 0;
    wc.hbrBackground = NULL;
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    wc.hIcon = LoadIcon(NULL, IDI_APPLICATION);
    wc.hInstance = hInstance_;
    wc.lpfnWndProc = HudWindow::WndProc;
    wc.lpszClassName = CLASS_NAME;
    wc.style = CS_HREDRAW | CS_VREDRAW;

    RegisterClassExW(&wc);

    screenWidth_ = GetSystemMetrics(SM_CXSCREEN);
    screenHeight_ = GetSystemMetrics(SM_CYSCREEN);

    // Place at top-right or bottom-right corner of screen
    int posX = screenWidth_ - windowWidth_ - 40;
    int posY = 50;

    // Frameless, topmost, alpha-blended layered window
    hwnd_ = CreateWindowExW(
        WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_LAYERED,
        CLASS_NAME,
        L"R-CHER Native HUD",
        WS_POPUP,
        posX, posY,
        windowWidth_, windowHeight_,
        NULL, NULL, hInstance_, NULL
    );

    if (!hwnd_) return false;

    SetWindowLongPtr(hwnd_, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(this));

    // Alpha blend 95% opacity
    SetLayeredWindowAttributes(hwnd_, 0, 245, LWA_ALPHA);

    // Modern Typography
    hFontTitle_ = CreateFontW(17, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE,
                              DEFAULT_CHARSET, OUT_OUTLINE_PRECIS, CLIP_DEFAULT_PRECIS,
                              CLEARTYPE_QUALITY, VARIABLE_PITCH, L"Segoe UI");

    hFontStatus_ = CreateFontW(16, 0, 0, 0, FW_SEMIBOLD, FALSE, FALSE, FALSE,
                               DEFAULT_CHARSET, OUT_OUTLINE_PRECIS, CLIP_DEFAULT_PRECIS,
                               CLEARTYPE_QUALITY, VARIABLE_PITCH, L"Segoe UI");

    hFontSub_ = CreateFontW(14, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE,
                            DEFAULT_CHARSET, OUT_OUTLINE_PRECIS, CLIP_DEFAULT_PRECIS,
                            CLEARTYPE_QUALITY, VARIABLE_PITCH, L"Segoe UI");

    return true;
}

void HudWindow::show() {
    if (!hwnd_) initialize();
    ShowWindow(hwnd_, SW_SHOWNOACTIVATE);
    UpdateWindow(hwnd_);
}

void HudWindow::hide() {
    if (hwnd_) {
        ShowWindow(hwnd_, SW_HIDE);
    }
}

void HudWindow::updateStatus(const std::wstring& status, const std::wstring& transcript, const std::wstring& latency) {
    if (!status.empty()) statusText_ = status;
    if (!transcript.empty()) transcriptText_ = transcript;
    if (!latency.empty()) latencyText_ = latency;

    if (hwnd_) {
        InvalidateRect(hwnd_, NULL, FALSE);
        UpdateWindow(hwnd_);
    }
}

void HudWindow::runMessageLoop(bool nonBlocking) {
    MSG msg;
    if (nonBlocking) {
        while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    } else {
        while (GetMessageW(&msg, NULL, 0, 0)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    }
}

void HudWindow::close() {
    if (hwnd_) {
        DestroyWindow(hwnd_);
        hwnd_ = NULL;
    }
    if (hFontTitle_) { DeleteObject(hFontTitle_); hFontTitle_ = NULL; }
    if (hFontStatus_) { DeleteObject(hFontStatus_); hFontStatus_ = NULL; }
    if (hFontSub_) { DeleteObject(hFontSub_); hFontSub_ = NULL; }
}

} // namespace Jarvis
