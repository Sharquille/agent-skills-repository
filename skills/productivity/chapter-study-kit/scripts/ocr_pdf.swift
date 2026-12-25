// Extracts a PDF's text page by page. A page that already carries real text gives that text
// exactly, plus any words that appear only in its pictures; every other page is read with
// macOS Vision, column by column. A page with no readable text gets a [LOOK: ...] line, which
// validate_kit.py refuses until someone has viewed the page.
import CoreGraphics
import Foundation
import PDFKit
import Vision

struct Line { let text: String; let box: CGRect }  // box is 0...1, origin bottom left

// PDFs store some letter pairs as one character, which breaks search ("di\u{FB00}er").
let ligatures = ["\u{FB00}": "ff", "\u{FB01}": "fi", "\u{FB02}": "fl", "\u{FB03}": "ffi", "\u{FB04}": "ffl"]

func say(_ message: String) { FileHandle.standardError.write((message + "\n").data(using: .utf8)!) }
func fail(_ message: String) -> Never { say(message); exit(1) }

func words(_ text: String) -> [String] {
    text.lowercased().split(whereSeparator: { !$0.isLetter && !$0.isNumber }).map(String.init).filter { $0.count > 2 }
}

func render(_ page: PDFPage, _ scale: CGFloat, _ number: Int) -> CGImage {
    let bounds = page.bounds(for: .mediaBox)
    let sideways = page.rotation % 180 != 0  // the box is stored unrotated; drawing applies the rotation
    let width = (sideways ? bounds.height : bounds.width) * scale
    let height = (sideways ? bounds.width : bounds.height) * scale
    guard width.isFinite, height.isFinite, width >= 1, height >= 1, width * height <= 60_000_000 else {
        fail("page \(number): invalid or oversized dimensions; try a lower scale")
    }
    guard let ctx = CGContext(data: nil, width: Int(width), height: Int(height), bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
        fail("page \(number): cannot create image context")
    }
    ctx.setFillColor(CGColor(gray: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: width, height: height))
    ctx.scaleBy(x: scale, y: scale)
    page.draw(with: .mediaBox, to: ctx)  // places the page box at the origin itself, cropped or rotated
    guard let image = ctx.makeImage() else { fail("page \(number): cannot render") }
    return image
}

func recognize(_ image: CGImage, _ number: Int) -> [Line] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    do { try VNImageRequestHandler(cgImage: image, options: [:]).perform([request]) }
    catch { fail("page \(number) OCR error: \(error)") }
    return (request.results ?? []).compactMap { found in
        guard let text = found.topCandidates(1).first?.string,
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
        return Line(text: text, box: found.boundingBox)
    }
}

func byRows(_ lines: [Line]) -> [Line] {
    // Group by row first: comparing neighbours with a tolerance is not a consistent sort order.
    var rows: [[Line]] = []
    for line in lines.sorted(by: { $0.box.midY > $1.box.midY }) {
        if let top = rows.last?.first, abs(top.box.midY - line.box.midY) <= 0.012 { rows[rows.count - 1].append(line) }
        else { rows.append([line]) }
    }
    return rows.flatMap { $0.sorted { $0.box.minX < $1.box.minX } }
}

func median(_ values: [CGFloat]) -> CGFloat { values.sorted()[values.count / 2] }

/// The gap between two columns of running text, or nil. Short cells on either side mean a
/// table, which reads row by row, so both sides need lines that are long and fill their column.
func gutter(_ lines: [Line]) -> CGFloat? {
    var best: (x: CGFloat, crossing: Int)?
    for step in 0...40 {
        let x = 0.3 + CGFloat(step) * 0.01
        let left = lines.filter { $0.box.maxX <= x }, right = lines.filter { $0.box.minX >= x }
        let crossing = lines.count - left.count - right.count
        guard left.count >= 6, right.count >= 6, crossing * 5 <= lines.count else { continue }
        let leftWidth = left.map(\.box.maxX).max()! - left.map(\.box.minX).min()!
        let rightWidth = right.map(\.box.maxX).max()! - right.map(\.box.minX).min()!
        guard median(left.map(\.box.width)) >= 0.6 * leftWidth,
              median(right.map(\.box.width)) >= 0.6 * rightWidth,
              median(left.map { CGFloat($0.text.count) }) >= 20,
              median(right.map { CGFloat($0.text.count) }) >= 20 else { continue }
        if best == nil || crossing < best!.crossing { best = (x, crossing) }
    }
    return best?.x
}

/// Reading order: a full-width line ends the columns above it; each column is read to its end.
func inOrder(_ lines: [Line]) -> [String] {
    guard let x = gutter(lines) else { return byRows(lines).map(\.text) }
    var output: [Line] = [], band: [Line] = []
    func flush() {
        output += byRows(band.filter { $0.box.maxX <= x }) + byRows(band.filter { $0.box.minX >= x })
        band = []
    }
    for line in lines.sorted(by: { $0.box.midY > $1.box.midY }) {
        if line.box.minX < x && line.box.maxX > x { flush(); output.append(line) } else { band.append(line) }
    }
    flush()
    return output.map(\.text)
}

/// Where the page's own text sits, line by line, in page space.
func ownLines(_ page: PDFPage) -> [CGRect] {
    (page.selection(for: NSRange(location: 0, length: page.numberOfCharacters))?.selectionsByLine() ?? [])
        .filter { ($0.string ?? "").contains { $0.isLetter || $0.isNumber } }  // a picture has a placeholder character
        .map { $0.bounds(for: page) }
}

/// A seen line's box in page space, turned back when the page is rotated.
func pageBox(_ seen: CGRect, _ page: PDFPage) -> CGRect {
    let spot: CGRect
    switch ((page.rotation % 360) + 360) % 360 {
    case 90: spot = CGRect(x: 1 - seen.maxY, y: seen.minX, width: seen.height, height: seen.width)
    case 180: spot = CGRect(x: 1 - seen.maxX, y: 1 - seen.maxY, width: seen.width, height: seen.height)
    case 270: spot = CGRect(x: seen.minY, y: 1 - seen.maxX, width: seen.height, height: seen.width)
    default: spot = seen
    }
    let bounds = page.bounds(for: .mediaBox)
    return CGRect(x: bounds.minX + spot.minX * bounds.width, y: bounds.minY + spot.minY * bounds.height,
                  width: spot.width * bounds.width, height: spot.height * bounds.height)
}

/// Lines seen only in pictures: no text of the page's own lies under them, and the page does
/// not already say the same phrase. Single shared words do not count: a figure label may
/// repeat words from the paragraph beside it.
func picturedLines(_ seen: [Line], _ page: PDFPage, _ layer: String) -> [Line] {
    let own = ownLines(page)
    func phrase(_ text: String) -> String {
        " " + text.lowercased().split(whereSeparator: { !$0.isLetter && !$0.isNumber }).joined(separator: " ") + " "
    }
    let said = phrase(layer)
    return seen.filter { line in
        guard line.text.contains(where: { $0.isLetter || $0.isNumber }) else { return false }
        let box = pageBox(line.box, page)
        let covered = own.contains { other in
            let shared = other.intersection(box)
            return !shared.isNull && shared.width * shared.height >= 0.3 * box.width * box.height
        }
        return !covered && !said.contains(phrase(line.text))
    }
}

guard CommandLine.arguments.count > 1 else { fail("usage: ocr_pdf.swift <pdf> [scale]") }
let pdfURL = URL(fileURLWithPath: CommandLine.arguments[1])
let scaleValue = CommandLine.arguments.count > 2 ? Double(CommandLine.arguments[2]) : 3.0
guard let scaleValue = scaleValue, scaleValue.isFinite, scaleValue > 0, scaleValue <= 6 else {
    fail("scale must be greater than 0 and at most 6")
}
guard let doc = PDFDocument(url: pdfURL), doc.pageCount > 0, !doc.isLocked else {
    fail("cannot open readable, nonempty PDF")
}

// Buffer until every page is done: callers never receive a partial extraction.
var output = ["### FILE: \(pdfURL.lastPathComponent) | pages: \(doc.pageCount)"]
var unread: [Int] = []
for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { fail("page \(i + 1): cannot load") }
    let seen = recognize(render(page, CGFloat(scaleValue), i + 1), i + 1)
    var embedded = page.string ?? ""
    for (joined, letters) in ligatures { embedded = embedded.replacingOccurrences(of: joined, with: letters) }
    let layer = embedded.replacingOccurrences(of: "\u{FFFC}", with: "").components(separatedBy: .newlines)
        .map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
    let layerWords = words(layer.joined(separator: " "))
    let seenWords = Set(seen.flatMap { words($0.text) })
    // Trust the PDF's own text only when the picture of the page agrees with it: a bad font
    // table or an old scan can carry text that is not what the page shows.
    let agreed = layerWords.filter { seenWords.contains($0) }.count
    if layerWords.count >= 5 && Double(agreed) >= 0.7 * Double(layerWords.count) {
        output.append("--- page \(i + 1) (text) ---")
        output += layer
        let pictured = picturedLines(seen, page, layer.joined(separator: " "))
        if !pictured.isEmpty { output.append("[in pictures on this page]"); output += inOrder(pictured) }
    } else if seen.isEmpty {
        unread.append(i + 1)
        output += ["--- page \(i + 1) (no text) ---",
                   "[LOOK: page \(i + 1) has no readable text; view it, then replace this line with what it shows or \"blank\"]"]
    } else {
        output.append("--- page \(i + 1) (read from the picture) ---")
        output += inOrder(seen)
    }
}
guard unread.count < doc.pageCount else { fail("no page has readable text; inspect the original") }
if !unread.isEmpty { say("LOOK at page \(unread.map(String.init).joined(separator: ", ")): no readable text") }
print(output.joined(separator: "\n"))
