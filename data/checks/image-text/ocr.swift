// 把图里的字认出来，一张一行 JSON。只用 macOS 自带的 Vision，不联网。用法：swift ocr.swift < 图片清单 > 结果.jsonl
import Foundation
import Vision
import ImageIO

var paths: [String] = []
while let l = readLine() { if !l.isEmpty { paths.append(l) } }
let lock = NSLock()
let gate = DispatchSemaphore(value: 4), all = DispatchGroup()
for p in paths {
    gate.wait(); all.enter()
    DispatchQueue.global().async {
        defer { gate.signal(); all.leave() }
        var out: [String: Any] = ["file": p]
        if let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(s, 0, nil) {
            let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.recognitionLanguages = ["zh-Hans", "en-US"]; r.usesLanguageCorrection = false
            do { try VNImageRequestHandler(cgImage: img).perform([r]); out["text"] = (r.results ?? []).compactMap { $0.topCandidates(1).first?.string } } catch { out["error"] = "\(error)" }
        } else { out["error"] = "打不开" }
        let d = try! JSONSerialization.data(withJSONObject: out, options: [.withoutEscapingSlashes])
        lock.lock(); FileHandle.standardOutput.write(d); FileHandle.standardOutput.write("\n".data(using: .utf8)!); lock.unlock()
    }
}
all.wait()
