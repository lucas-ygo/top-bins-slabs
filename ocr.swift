import Foundation
import Vision
import ImageIO
// prints one line per image: path <TAB> all recognised text
for path in CommandLine.arguments.dropFirst() {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("\(path)\t"); continue }
    var words: [String] = []
    for o in [CGImagePropertyOrientation.up, .right, .left] {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.usesLanguageCorrection = false
        try? VNImageRequestHandler(cgImage: img, orientation: o, options: [:]).perform([req])
        words += (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }
        if words.joined(separator: " ").range(of: "(?<![0-9/#])(1[0-9]{6}|[1-9][0-9]{5})(?![0-9/])", options: .regularExpression) != nil { break }
    }
    print("\(path)\t\(words.joined(separator: " | "))")
}
