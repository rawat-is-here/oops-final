#include "../include/AudioEngine.hpp"
#include <iostream>
#include <algorithm>

namespace Jarvis {

// Windows Core Audio COM Interfaces & GUIDs
static const GUID CLSID_MMDeviceEnumerator_Local = { 0xBCDE0395, 0xE52F, 0x467C, { 0x8E, 0x3D, 0xC4, 0x57, 0x92, 0x91, 0x69, 0x2E } };
static const GUID IID_IMMDeviceEnumerator_Local   = { 0xA95664D2, 0x9614, 0x4F35, { 0xA7, 0x46, 0xDE, 0x8D, 0xB6, 0x36, 0x17, 0xE6 } };
static const GUID IID_IAudioEndpointVolume_Local  = { 0x5BC648DE, 0x3827, 0x4E07, { 0x9B, 0x43, 0x2B, 0x2B, 0x29, 0x44, 0x5C, 0x3B } };

struct IMMDevice_Local : public IUnknown {
    virtual HRESULT STDMETHODCALLTYPE Activate(REFIID iid, DWORD dwClsCtx, void* pActivationParams, void** ppInterface) = 0;
};

struct IMMDeviceEnumerator_Local : public IUnknown {
    virtual HRESULT STDMETHODCALLTYPE EnumAudioEndpoints(int, DWORD, void**) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetDefaultAudioEndpoint(int dataFlow, int role, IMMDevice_Local** ppEndpoint) = 0;
};

struct IAudioEndpointVolume_Local : public IUnknown {
    virtual HRESULT STDMETHODCALLTYPE RegisterControlChangeNotify(void*) = 0;
    virtual HRESULT STDMETHODCALLTYPE UnregisterControlChangeNotify(void*) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetChannelCount(UINT*) = 0;
    virtual HRESULT STDMETHODCALLTYPE SetMasterVolumeLevel(float, LPCGUID) = 0;
    virtual HRESULT STDMETHODCALLTYPE SetMasterVolumeLevelScalar(float fLevel, LPCGUID pguidEventContext) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetMasterVolumeLevel(float*) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetMasterVolumeLevelScalar(float* pfLevel) = 0;
    virtual HRESULT STDMETHODCALLTYPE SetChannelVolumeLevel(UINT, float, LPCGUID) = 0;
    virtual HRESULT STDMETHODCALLTYPE SetChannelVolumeLevelScalar(UINT, float, LPCGUID) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetChannelVolumeLevel(UINT, float*) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetChannelVolumeLevelScalar(UINT, float*) = 0;
    virtual HRESULT STDMETHODCALLTYPE SetMute(BOOL bMute, LPCGUID pguidEventContext) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetMute(BOOL* pbMute) = 0;
};

AudioEngine::AudioEngine() : m_initialized(false), m_endpointVolume(nullptr) {}

AudioEngine::~AudioEngine() {
    shutdown();
}

AudioEngine& AudioEngine::getInstance() {
    static AudioEngine instance;
    return instance;
}

bool AudioEngine::init() {
    if (m_initialized && m_endpointVolume) return true;

    CoInitialize(NULL);
    IMMDeviceEnumerator_Local* enumerator = nullptr;
    HRESULT hr = CoCreateInstance(
        CLSID_MMDeviceEnumerator_Local, NULL, CLSCTX_INPROC_SERVER,
        IID_IMMDeviceEnumerator_Local, (void**)&enumerator
    );

    if (SUCCEEDED(hr) && enumerator) {
        IMMDevice_Local* device = nullptr;
        // eRender = 0, eConsole = 0
        hr = enumerator->GetDefaultAudioEndpoint(0, 0, &device);
        if (SUCCEEDED(hr) && device) {
            IAudioEndpointVolume_Local* endpoint = nullptr;
            hr = device->Activate(IID_IAudioEndpointVolume_Local, CLSCTX_ALL, NULL, (void**)&endpoint);
            if (SUCCEEDED(hr) && endpoint) {
                m_endpointVolume = (void*)endpoint;
                m_initialized = true;
            }
            device->Release();
        }
        enumerator->Release();
    }
    return m_initialized;
}

void AudioEngine::shutdown() {
    if (m_endpointVolume) {
        IAudioEndpointVolume_Local* endpoint = (IAudioEndpointVolume_Local*)m_endpointVolume;
        endpoint->Release();
        m_endpointVolume = nullptr;
    }
    m_initialized = false;
    CoUninitialize();
}

int AudioEngine::getMasterVolume() {
    if (!init()) return 0;
    IAudioEndpointVolume_Local* endpoint = (IAudioEndpointVolume_Local*)m_endpointVolume;
    float level = 0.0f;
    if (SUCCEEDED(endpoint->GetMasterVolumeLevelScalar(&level))) {
        return (int)(level * 100.0f + 0.5f);
    }
    return 0;
}

bool AudioEngine::setMasterVolume(int level) {
    if (!init()) return false;
    level = (std::max)(0, (std::min)(100, level));
    float scalar = level / 100.0f;
    IAudioEndpointVolume_Local* endpoint = (IAudioEndpointVolume_Local*)m_endpointVolume;
    return SUCCEEDED(endpoint->SetMasterVolumeLevelScalar(scalar, NULL));
}

bool AudioEngine::isMuted() {
    if (!init()) return false;
    IAudioEndpointVolume_Local* endpoint = (IAudioEndpointVolume_Local*)m_endpointVolume;
    BOOL muted = FALSE;
    if (SUCCEEDED(endpoint->GetMute(&muted))) {
        return muted != FALSE;
    }
    return false;
}

bool AudioEngine::mute() {
    if (!init()) return false;
    IAudioEndpointVolume_Local* endpoint = (IAudioEndpointVolume_Local*)m_endpointVolume;
    return SUCCEEDED(endpoint->SetMute(TRUE, NULL));
}

bool AudioEngine::unmute() {
    if (!init()) return false;
    IAudioEndpointVolume_Local* endpoint = (IAudioEndpointVolume_Local*)m_endpointVolume;
    return SUCCEEDED(endpoint->SetMute(FALSE, NULL));
}

bool AudioEngine::toggleMute() {
    if (isMuted()) return unmute();
    return mute();
}

} // namespace Jarvis
