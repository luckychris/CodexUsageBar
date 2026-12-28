import AppKit
import SwiftUI
@testable import CodexDemoApp

@main struct DemoControls {
    @MainActor static func main() throws {
        let destination = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        for style in ["small", "rings", "split", "segments"] {
            let view = VStack(alignment: .leading, spacing: 4) {
                Text("Menu bar display").font(.caption)
                ChoicePills(selection: .constant(style), options: [("Status Bar Standard", "standard"), ("Status Bar Small", "small")])
                ChoicePills(selection: .constant(style), options: [("Rings", "rings"), ("Split", "split"), ("Segments", "segments")])
            }
            .padding(2)
            .foregroundColor(.white)
            .background(Color(red: 0.102, green: 0.114, blue: 0.137))
            .environment(\.colorScheme, .dark)
            let renderer = ImageRenderer(content: view)
            renderer.scale = 4
            guard let image = renderer.cgImage,
                  let bytes = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]) else {
                fatalError("Unable to render menu bar controls")
            }
            try bytes.write(to: destination.appendingPathComponent("demo-controls-\(style).png"))
        }
    }
}
