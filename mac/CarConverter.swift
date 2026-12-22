import AppKit
import UniformTypeIdentifiers

final class App: NSObject, NSApplicationDelegate {
    let window = NSWindow(contentRect: NSMakeRect(0, 0, 530, 425),
                          styleMask: [.titled, .closable, .miniaturizable], backing: .buffered, defer: false)
    let mode = NSPopUpButton()
    let quality = NSPopUpButton()
    let target = NSTextField(string: "35000")
    let length = NSTextField(string: "0")
    let filename = NSTextField(labelWithString: "ZIP, DFF, MMRC veya WFT")
    let status = NSTextField(wrappingLabelWithString: "Çıktı için Unity projesinin dışında bir klasör seç.")
    let lod = NSButton(checkboxWithTitle: "Uzak modeller", target: nil, action: nil)
    let preview = NSButton(checkboxWithTitle: "Önizleme", target: nil, action: nil)
    let convert = NSButton()
    let show = NSButton()
    var input: URL?
    var result: URL?
    var process: Process?
    func put(_ v: NSView, _ x: CGFloat, _ y: CGFloat, _ width: CGFloat, _ height: CGFloat = 30) {
        v.frame = NSMakeRect(x, y, width, height)
        window.contentView!.addSubview(v)
    }
    func button(_ b: NSButton, _ title: String, _ action: Selector) {
        b.title = title
        b.target = self
        b.action = action
        b.bezelStyle = .rounded
    }
    func applicationDidFinishLaunching(_ notification: Notification) {
        window.title = "Car Converter"
        let title = NSTextField(labelWithString: "Araç dönüştürücü")
        title.font = .boldSystemFont(ofSize: 24)
        put(title, 26, 367, 460, 35)
        let pick = NSButton()
        button(pick, "Model seç…", #selector(selectFile))
        put(pick, 22, 310, 112)
        filename.lineBreakMode = .byTruncatingMiddle
        put(filename, 148, 315, 355, 20)
        mode.addItems(withTitles: ["Otomobil", "Motosiklet", "Red 75  ·  235987"])
        mode.target = self
        mode.action = #selector(update)
        quality.addItems(withTitles: ["Hızlı  ·  1 aday", "Dengeli  ·  4 aday", "Ultra  ·  10 aday"])
        quality.selectItem(at: 2)
        put(mode, 22, 262, 230)
        put(quality, 268, 262, 238)
        put(NSTextField(labelWithString: "Hedef üçgen"), 26, 225, 200, 20)
        put(NSTextField(labelWithString: "Uzunluk (m)   ·   0 kaynak ölçeği"), 272, 225, 238, 20)
        put(target, 26, 192, 222, 26)
        put(length, 272, 192, 230, 26)
        preview.state = .on
        put(lod, 26, 144, 210)
        put(preview, 272, 144, 210)
        status.textColor = .secondaryLabelColor
        put(status, 26, 70, 470, 60)
        button(convert, "Dönüştür…", #selector(run))
        convert.keyEquivalent = "\r"
        button(show, "Sonuçları aç", #selector(openResult))
        show.isEnabled = false
        put(show, 22, 24, 152)
        put(convert, 354, 24, 152)
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }
    @objc func update() {
        let i = mode.indexOfSelectedItem
        target.stringValue = ["35000", "32000", "75000"][i]
        target.isEnabled = i != 2
        quality.isEnabled = i != 1
        length.isEnabled = i != 2
        length.stringValue = "0"
        lod.isEnabled = i != 1
        lod.state = i == 1 ? .on : .off
    }
    @objc func selectFile() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = ["zip","dff","mmrc","wft"].compactMap { UTType(filenameExtension: $0) }
        if panel.runModal() == .OK, let src = panel.url {
            input = src
            filename.stringValue = src.lastPathComponent
        }
    }
    @objc func openResult() {
        if let url = result { NSWorkspace.shared.open(url.appendingPathComponent("Sonuclar.html")) }
    }
    @objc func run() {
        guard let src = input else { selectFile(); return }
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.canCreateDirectories = true
        panel.prompt = "Çıktı konumunu seç"
        guard panel.runModal() == .OK, let base = panel.url else { return }
        let out = base.appendingPathComponent("Vehicle-" + String(UUID().uuidString.prefix(8)))
        let task = Process()
        let i = mode.indexOfSelectedItem
        let script = Bundle.main.resourceURL!.appendingPathComponent("car_converter.py")
        task.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
        var args = [script.path, src.path, out.path, "--mode", ["car","bike","red75"][i],
                    "--target", target.stringValue, "--length", length.stringValue.replacingOccurrences(of: ",", with: ".")]
        if i != 1 {
            args += ["--tries", ["1","4","10"][quality.indexOfSelectedItem]]
            if lod.state == .on { args.append("--lod") }
        }
        if preview.state == .on { args.append("--preview") }
        let errors = Pipe()
        task.standardError = errors
        task.arguments = args
        task.terminationHandler = { proc in
            let msg = String(decoding: errors.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
            DispatchQueue.main.async {
                self.process = nil
                self.convert.isEnabled = true
                self.show.isEnabled = proc.terminationStatus == 0
                self.status.stringValue = self.show.isEnabled ? "Hazır  •  " + out.path : String(msg.suffix(200))
            }
        }
        do {
            try task.run()
            process = task
            result = out
            convert.isEnabled = false
            show.isEnabled = false
            status.stringValue = "Dönüştürülüyor  •  " + out.path
        } catch { status.stringValue = error.localizedDescription }
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
let application = NSApplication.shared
let delegate = App()
application.delegate = delegate
application.setActivationPolicy(.regular)
application.run()
