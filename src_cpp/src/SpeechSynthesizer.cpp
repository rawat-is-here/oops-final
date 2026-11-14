#include "../include/SpeechSynthesizer.hpp"
#include <iostream>

// Self-contained GUID definitions for MinGW compatibility
static const GUID JARVIS_IID_IDispatch = { 0x00020400, 0x0000, 0x0000, { 0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46 } };
static const GUID JARVIS_GUID_NULL = { 0x00000000, 0x0000, 0x0000, { 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00 } };
static const GUID JARVIS_CLSID_SpVoice = { 0x96749377, 0x3391, 0x11D2, { 0x9E, 0xE3, 0x00, 0xC0, 0x4F, 0x79, 0x73, 0x96 } };

namespace Jarvis {

SpeechSynthesizer::SpeechSynthesizer()
    : pSpVoice_(nullptr),
      dispidSpeak_(12),
      dispidPause_(14),
      dispidResume_(15),
      dispidVolume_(6),
      dispidRate_(5),
      initialized_(false) {}

SpeechSynthesizer::~SpeechSynthesizer() {
    shutdown();
}

SpeechSynthesizer& SpeechSynthesizer::getInstance() {
    static SpeechSynthesizer instance;
    return instance;
}

bool SpeechSynthesizer::initialize() {
    if (initialized_ && pSpVoice_) return true;

    CoInitialize(NULL);

    HRESULT hr = CoCreateInstance(JARVIS_CLSID_SpVoice, NULL, CLSCTX_ALL, JARVIS_IID_IDispatch, (void**)&pSpVoice_);
    if (FAILED(hr) || !pSpVoice_) {
        pSpVoice_ = nullptr;
        return false;
    }

    initialized_ = true;
    return true;
}

void SpeechSynthesizer::shutdown() {
    if (pSpVoice_) {
        pSpVoice_->Release();
        pSpVoice_ = nullptr;
    }
    initialized_ = false;
}

bool SpeechSynthesizer::speak(const std::wstring& text, bool async) {
    if (!initialize() || !pSpVoice_) return false;

    // SAPI SpeechVoiceSpeakFlags: SVSFDefault = 0, SVSFlagsAsync = 1
    VARIANTARG args[2];
    VariantInit(&args[0]);
    VariantInit(&args[1]);

    // Parameters are passed in reverse order to IDispatch::Invoke
    // 1st param: Text (BSTR)
    // 2nd param: Flags (long)
    args[0].vt = VT_I4;
    args[0].lVal = async ? 1 : 0; // Flags

    args[1].vt = VT_BSTR;
    args[1].bstrVal = SysAllocString(text.c_str()); // Text

    DISPPARAMS params = {};
    params.rgvarg = args;
    params.cArgs = 2;
    params.cNamedArgs = 0;

    VARIANT result;
    VariantInit(&result);

    HRESULT hr = pSpVoice_->Invoke(
        dispidSpeak_,
        JARVIS_GUID_NULL,
        LOCALE_USER_DEFAULT,
        DISPATCH_METHOD,
        &params,
        &result,
        NULL,
        NULL
    );

    SysFreeString(args[1].bstrVal);
    VariantClear(&result);

    return SUCCEEDED(hr);
}

bool SpeechSynthesizer::pause() {
    if (!pSpVoice_) return false;
    DISPPARAMS params = {};
    VARIANT result;
    VariantInit(&result);
    HRESULT hr = pSpVoice_->Invoke(dispidPause_, JARVIS_GUID_NULL, LOCALE_USER_DEFAULT, DISPATCH_METHOD, &params, &result, NULL, NULL);
    return SUCCEEDED(hr);
}

bool SpeechSynthesizer::resume() {
    if (!pSpVoice_) return false;
    DISPPARAMS params = {};
    VARIANT result;
    VariantInit(&result);
    HRESULT hr = pSpVoice_->Invoke(dispidResume_, JARVIS_GUID_NULL, LOCALE_USER_DEFAULT, DISPATCH_METHOD, &params, &result, NULL, NULL);
    return SUCCEEDED(hr);
}

bool SpeechSynthesizer::stop() {
    if (!pSpVoice_) return false;
    // Speak empty string with SVSFPurgeBeforeInput (2) to stop immediately
    VARIANTARG args[2];
    VariantInit(&args[0]);
    VariantInit(&args[1]);

    args[0].vt = VT_I4;
    args[0].lVal = 2; // SVSFPurgeBeforeInput

    args[1].vt = VT_BSTR;
    args[1].bstrVal = SysAllocString(L"");

    DISPPARAMS params = {};
    params.rgvarg = args;
    params.cArgs = 2;

    VARIANT result;
    VariantInit(&result);

    HRESULT hr = pSpVoice_->Invoke(dispidSpeak_, JARVIS_GUID_NULL, LOCALE_USER_DEFAULT, DISPATCH_METHOD, &params, &result, NULL, NULL);

    SysFreeString(args[1].bstrVal);
    return SUCCEEDED(hr);
}

bool SpeechSynthesizer::setVolume(long volume) {
    if (!initialize() || !pSpVoice_) return false;
    if (volume < 0) volume = 0;
    if (volume > 100) volume = 100;

    VARIANTARG arg;
    VariantInit(&arg);
    arg.vt = VT_I4;
    arg.lVal = volume;

    DISPID dispidNamed = DISPID_PROPERTYPUT;
    DISPPARAMS params = {};
    params.rgvarg = &arg;
    params.rgdispidNamedArgs = &dispidNamed;
    params.cArgs = 1;
    params.cNamedArgs = 1;

    HRESULT hr = pSpVoice_->Invoke(dispidVolume_, JARVIS_GUID_NULL, LOCALE_USER_DEFAULT, DISPATCH_PROPERTYPUT, &params, NULL, NULL, NULL);
    return SUCCEEDED(hr);
}

bool SpeechSynthesizer::setRate(long rate) {
    if (!initialize() || !pSpVoice_) return false;
    if (rate < -10) rate = -10;
    if (rate > 10) rate = 10;

    VARIANTARG arg;
    VariantInit(&arg);
    arg.vt = VT_I4;
    arg.lVal = rate;

    DISPID dispidNamed = DISPID_PROPERTYPUT;
    DISPPARAMS params = {};
    params.rgvarg = &arg;
    params.rgdispidNamedArgs = &dispidNamed;
    params.cArgs = 1;
    params.cNamedArgs = 1;

    HRESULT hr = pSpVoice_->Invoke(dispidRate_, JARVIS_GUID_NULL, LOCALE_USER_DEFAULT, DISPATCH_PROPERTYPUT, &params, NULL, NULL, NULL);
    return SUCCEEDED(hr);
}

} // namespace Jarvis
