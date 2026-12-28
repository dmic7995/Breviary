import Foundation
import PDFKit

/// Extracts all 4 volumes of the 1942 Roman Breviary from `/Users/danielmichael/Desktop/1942 scan`
/// into `sources/raw/<volume>.jsonl` with 2-column de-interleaving via PDFKit bounds.

struct PageRecord: Codable {
    let volume: String
    let page: Int
    let width: Double
    let height: Double
    let left_col: String
    let right_col: String
    let full_text: String
}

let scanDir = "/Users/danielmichael/Desktop/1942 scan"
let outDir = "/Users/danielmichael/Breviary/sources/raw"
try FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

let volumes = [
    ("pars-hiemalis", "pars-hiemalis.pdf"),
    ("pars-verna", "pars-verna.pdf"),
    ("pars-aestiva", "pars-aestiva.pdf"),
    ("pars-autumnalis", "pars-autumnalis.pdf"),
]

let encoder = JSONEncoder()

for (slug, filename) in volumes {
    let pdfPath = "\(scanDir)/\(filename)"
    let outPath = "\(outDir)/\(slug).jsonl"
    guard let doc = PDFDocument(url: URL(fileURLWithPath: pdfPath)) else {
        fputs("ERROR: Failed to open \(pdfPath)\n", stderr)
        continue
    }
    FileManager.default.createFile(atPath: outPath, contents: nil)
    guard let fh = FileHandle(forWritingAtPath: outPath) else {
        fputs("ERROR: Failed to open output \(outPath)\n", stderr)
        continue
    }

    let total = doc.pageCount
    print("Extracting \(slug): \(total) pages...")
    for i in 0..<total {
        guard let page = doc.page(at: i) else { continue }
        let bounds = page.bounds(for: .mediaBox)
        let midX = bounds.midX
        let leftRect = CGRect(x: bounds.minX, y: bounds.minY, width: bounds.width / 2.0, height: bounds.height)
        let rightRect = CGRect(x: midX, y: bounds.minY, width: bounds.width / 2.0, height: bounds.height)

        let leftText = page.selection(for: leftRect)?.string ?? ""
        let rightText = page.selection(for: rightRect)?.string ?? ""
        let fullText = page.string ?? ""

        let rec = PageRecord(
            volume: slug,
            page: i + 1,
            width: Double(bounds.width),
            height: Double(bounds.height),
            left_col: leftText,
            right_col: rightText,
            full_text: fullText
        )
        if let data = try? encoder.encode(rec) {
            fh.write(data)
            fh.write(Data([0x0A]))
        }
        if (i + 1) % 250 == 0 || i + 1 == total {
            print("  \(slug): \(i + 1)/\(total)")
        }
    }
    try? fh.close()
}
print("Extraction complete.")
