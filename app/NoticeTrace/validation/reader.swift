// Replay the already selected page-1 points in another PDF reader.
// No navigation, remote fetch, script execution or OCR.
import Foundation
import PDFKit

struct Point: Codable {
    let file: String
    let index: Int
    let segment: Int
    let local: String
    let x: Double
    let y: Double
}
struct Hit: Codable {
    let file: String
    let index: Int
    let segment: Int
    let status: String
    let uri: String
}
let decoder = JSONDecoder()
let encoder = JSONEncoder()
encoder.outputFormatting = [.sortedKeys, .prettyPrinted, .withoutEscapingSlashes]
let input = try decoder.decode([Point].self,from:FileHandle.standardInput.readDataToEndOfFile())
var hits: [Hit] = []
var previous: String = ""
var doc: PDFDocument? = nil
for p in input {
    if p.local != previous {
        doc = PDFDocument(url:URL(fileURLWithPath: p.local))
        previous = p.local
    }
    func result(_ status:String,_ uri:String = "") -> Hit {
        Hit(file:p.file,index:p.index,segment:p.segment,status:status,uri:uri)
    }
    guard let pdf = doc, let page = pdf.page(at:0) else {
        hits.append(result("unavailable"))
        continue
    }
    let frame=page.bounds(for:.mediaBox)
    let point = CGPoint(x:frame.minX+p.x,y:frame.maxY-p.y)
    guard let annotation = page.annotation(at:point) else {
        hits.append(result("none"))
        continue
    }
    if let action = annotation.action as? PDFActionURL,let uri = action.url {
        hits.append(result("url",uri.absoluteString))
    } else {
        hits.append(result("other"))
    }
}
FileHandle.standardOutput.write(try encoder.encode(hits))
FileHandle.standardOutput.write(Data([0x0A]))

