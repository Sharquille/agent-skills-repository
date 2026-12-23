// Lists what is on each page of a notebook PDF: page number, count of marked pixels
// in a small rendering, and the first and last line of the main column, tab-separated. The builder reads it to
// catch blank pages and lines left alone at a page edge.
import CoreGraphics
import Foundation
import PDFKit

guard CommandLine.arguments.count == 2 else {
    FileHandle.standardError.write("usage: check_pdf.swift <pdf>\n".data(using: .utf8)!)
    exit(1)
}
guard let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])), doc.pageCount > 0 else {
    exit(2)  // not a readable PDF
}

func ink(_ page: PDFPage, _ box: CGRect) -> Int {
    let w = Int(box.width / 2), h = Int(box.height / 2)
    guard let view = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                               space: CGColorSpaceCreateDeviceGray(),
                               bitmapInfo: CGImageAlphaInfo.none.rawValue) else { return 1 }
    view.setFillColor(gray: 1, alpha: 1)
    view.fill(CGRect(x: 0, y: 0, width: w, height: h))
    view.scaleBy(x: 0.5, y: 0.5)
    page.draw(with: .mediaBox, to: view)
    guard let data = view.data else { return 1 }
    let pixels = data.bindMemory(to: UInt8.self, capacity: w * h)
    return (0..<(w * h)).reduce(0) { $0 + (pixels[$1] < 230 ? 1 : 0) }
}

for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { exit(1) }
    let box = page.bounds(for: .mediaBox)
    var lines: [(CGFloat, String)] = []
    for line in page.selection(for: box)?.selectionsByLine() ?? [] {
        let at = line.bounds(for: page)
        let text = (line.string ?? "").split(whereSeparator: { $0.isWhitespace }).joined(separator: " ")
        if !text.isEmpty && at.minX < box.width * 0.6 { lines.append((at.midY, text)) }
    }
    lines.sort { $0.0 > $1.0 }
    print("\(i + 1)\t\(ink(page, box))\t\(lines.first?.1 ?? "")\t\(lines.last?.1 ?? "")")
}
