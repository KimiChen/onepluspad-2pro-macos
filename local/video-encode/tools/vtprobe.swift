// Read-only VideoToolbox capability probe: encoder list, supported ProfileLevel values,
// and whether HEVC_Main444 / low-latency rate control are accepted. Encodes no frames.
import Foundation
import VideoToolbox

func s(_ v: Any?) -> String { v.map { "\($0)" } ?? "-" }

print("== encoder list (avc1/hvc1)")
var listRef: CFArray?
VTCopyVideoEncoderList(nil, &listRef)
for case let e as [String: Any] in (listRef as? [Any]) ?? [] {
    let t = (e[kVTVideoEncoderList_CodecType as String] as? NSNumber)?.uint32Value ?? 0
    guard t == kCMVideoCodecType_H264 || t == kCMVideoCodecType_HEVC else { continue }
    let sel = (e[kVTVideoEncoderList_SupportedSelectionProperties as String] as? [String: Any])?.keys.sorted() ?? []
    print("    selection: \(sel)")
    print("  \(s(e[kVTVideoEncoderList_EncoderID as String])) | name=\(s(e[kVTVideoEncoderList_EncoderName as String])) | hw=\(s(e[kVTVideoEncoderList_IsHardwareAccelerated as String])) | perf=\(s(e[kVTVideoEncoderList_PerformanceRating as String]))")
}

func probe(_ codec: CMVideoCodecType, _ label: String, spec: [String: Any]?, tryProfile: CFString?) {
    var session: VTCompressionSession?
    let st = VTCompressionSessionCreate(allocator: nil, width: 1920, height: 1080, codecType: codec,
                                        encoderSpecification: spec as CFDictionary?, imageBufferAttributes: nil,
                                        compressedDataAllocator: nil, outputCallback: nil, refcon: nil,
                                        compressionSessionOut: &session)
    print("== \(label): create status \(st)")
    guard st == noErr, let sess = session else { return }
    defer { VTCompressionSessionInvalidate(sess) }
    var hw: CFTypeRef?
    VTSessionCopyProperty(sess, key: kVTCompressionPropertyKey_UsingHardwareAcceleratedVideoEncoder, allocator: nil, valueOut: &hw)
    print("  UsingHardwareAcceleratedVideoEncoder=\(s(hw))")
    var dict: CFDictionary?
    VTSessionCopySupportedPropertyDictionary(sess, supportedPropertyDictionaryOut: &dict)
    if let d = dict as? [String: Any], let pl = d[kVTCompressionPropertyKey_ProfileLevel as String] as? [String: Any] {
        let list = (pl[kVTPropertySupportedValueListKey as String] as? [String]) ?? []
        print("  ProfileLevel SupportedValueList count=\(list.count) has444=\(list.contains { $0.contains("444") })")
        if !list.isEmpty { print("    " + list.filter { $0.contains("444") || $0.hasSuffix("AutoLevel") }.joined(separator: ", ")) }
        print("  ProfileLevel keys: \(pl.keys.sorted())")
    }
    if let p = tryProfile {
        print("  set ProfileLevel \(p) -> \(VTSessionSetProperty(sess, key: kVTCompressionPropertyKey_ProfileLevel, value: p))")
    }
}

probe(kCMVideoCodecType_HEVC, "hvc1 default", spec: nil, tryProfile: "HEVC_Main444_AutoLevel" as CFString)
probe(kCMVideoCodecType_H264, "avc1 low-latency RC", spec: [kVTVideoEncoderSpecification_EnableLowLatencyRateControl as String: true], tryProfile: nil)
