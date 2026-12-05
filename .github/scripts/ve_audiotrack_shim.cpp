#include <cstdint>
#include <dlfcn.h>
#include <android/log.h>

namespace {
// Empty libc++ std::__1::basic_string<char> (24 zero bytes in SSO layout on AArch64).
alignas(8) const uint8_t kEmptyStdString[24] = {0};

using TargetCtorFn = void (*)(
    void* self,
    int32_t streamType,
    uint32_t sampleRate,
    int32_t format,
    uint32_t channelMask,
    uintptr_t frameCount,
    int32_t flags,
    const void* cbf,
    int32_t notificationFrames,
    int32_t sessionId,
    int32_t transferType,
    const void* offloadInfo,
    const void* attributionSource,
    const void* attributes,
    bool doNotReconnect,
    float maxRequiredSpeed,
    int32_t selectedDeviceId,
    const void* extraString);

constexpr const char* kTargetSym =
    "_ZN7android10AudioTrackC1E19audio_stream_type_tj14audio_format_t"
    "20audio_channel_mask_tm20audio_output_flags_t"
    "RKNS_2wpINS0_19IAudioTrackCallbackEEEi15audio_session_tNS0_13transfer_typeE"
    "PK20audio_offload_info_tRKNS_7content22AttributionSourceStateE"
    "PK18audio_attributes_tbfi"
    "RKNSt3__112basic_stringIcNSM_11char_traitsIcEENSM_9allocatorIcEEEE";
}  // namespace

extern "C" {

__attribute__((visibility("default")))
void _ZN7android10AudioTrackC1E19audio_stream_type_tj14audio_format_t20audio_channel_mask_tm20audio_output_flags_tRKNS_2wpINS0_19IAudioTrackCallbackEEEi15audio_session_tNS0_13transfer_typeEPK20audio_offload_info_tRKNS_7content22AttributionSourceStateEPK18audio_attributes_tbfi(
    void* self,
    int32_t streamType,
    uint32_t sampleRate,
    int32_t format,
    uint32_t channelMask,
    uintptr_t frameCount,
    int32_t flags,
    const void* cbf,
    int32_t notificationFrames,
    int32_t sessionId,
    int32_t transferType,
    const void* offloadInfo,
    const void* attributionSource,
    const void* attributes,
    bool doNotReconnect,
    float maxRequiredSpeed,
    int32_t selectedDeviceId) {
    static TargetCtorFn fn = reinterpret_cast<TargetCtorFn>(dlsym(RTLD_DEFAULT, kTargetSym));
    if (!fn) {
        void* h = dlopen("libaudioclient.so", RTLD_NOW | RTLD_GLOBAL);
        if (h) fn = reinterpret_cast<TargetCtorFn>(dlsym(h, kTargetSym));
    }
    if (!fn) {
        __android_log_print(ANDROID_LOG_ERROR, "VeAudioShim", "Missing target AudioTrack ctor");
        return;
    }
    fn(self, streamType, sampleRate, format, channelMask, frameCount, flags,
       cbf, notificationFrames, sessionId, transferType, offloadInfo,
       attributionSource, attributes, doNotReconnect, maxRequiredSpeed,
       selectedDeviceId, kEmptyStdString);
}

__attribute__((visibility("default")))
int32_t _ZN7android10MppWrapper28renderAndReleaseOutputBufferEillRKNS_2spINS_8AMessageEEE(
    void* self, int32_t index, int64_t renderTimeNs, int64_t a3, const void* msg) {
    using TargetMppFn = int32_t (*)(void*, int32_t, int64_t, int64_t, const void*, bool);
    constexpr const char* kMppSym =
        "_ZN7android10MppWrapper28renderAndReleaseOutputBufferEillRKNS_2spINS_8AMessageEEEb";
    static TargetMppFn fn = reinterpret_cast<TargetMppFn>(dlsym(RTLD_DEFAULT, kMppSym));
    if (!fn) {
        void* h = dlopen("libmppclient.so", RTLD_NOW | RTLD_GLOBAL);
        if (h) fn = reinterpret_cast<TargetMppFn>(dlsym(h, kMppSym));
    }
    if (!fn) {
        __android_log_print(ANDROID_LOG_ERROR, "VeAudioShim", "Missing target MppWrapper::renderAndReleaseOutputBuffer");
        return -38;  // -ENOSYS
    }
    return fn(self, index, renderTimeNs, a3, msg, false);
}

}  // extern "C"
