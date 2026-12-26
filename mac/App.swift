import Cocoa
import WebKit

// Only the loopback service launched by this process may occupy the web view.
final class Application: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, WKScriptMessageHandler {
    var window: NSWindow!
    var web: WKWebView!
    var task: Process?
    let stream = Pipe()
    var port: Int?
    var terminating = false
    let test = CommandLine.arguments.contains("--smoke-test")
    var checks = 0
    var status: NSTextField!
    var spinner: NSProgressIndicator!

    func applicationDidFinishLaunching(_ note: Notification) {
        let rect = NSScreen.main?.visibleFrame ?? NSRect(x:0,y:0,width:1280,height:820)
        let frame = NSRect(x:0,y:0,width:min(1450,rect.width-38),height:min(990,rect.height-72))
        window=NSWindow(contentRect:frame,styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title="刊向 · JournalPilot   /   2.1"
        window.minSize=NSSize(width:800,height:580)
        window.center()
        window.setFrameAutosaveName("JournalPilot2")
        window.isReleasedWhenClosed=false
        let cfg = WKWebViewConfiguration()
        cfg.websiteDataStore = .nonPersistent()
        cfg.userContentController.add(self,name:"saveFile")
        web=WKWebView(frame:frame,configuration:cfg)
        web.uiDelegate=self
        web.navigationDelegate=self
        web.autoresizingMask=[.width,.height]
        window.contentView=web
        status=NSTextField(labelWithString:"正在载入本地期刊库 · Loading local journals…")
        status.font=NSFont.systemFont(ofSize:16,weight:.medium)
        status.textColor=NSColor(calibratedRed:0.20,green:0.32,blue:0.53,alpha:1)
        status.sizeToFit()
        spinner=NSProgressIndicator()
        spinner.style = .spinning
        spinner.startAnimation(nil)
        for v in [spinner as NSView,status as NSView] {
            v.translatesAutoresizingMaskIntoConstraints=false
            web.addSubview(v)
            v.centerXAnchor.constraint(equalTo:web.centerXAnchor).isActive=true
        }
        spinner.centerYAnchor.constraint(equalTo:web.centerYAnchor,constant:-24).isActive=true
        status.topAnchor.constraint(equalTo:spinner.bottomAnchor,constant:18).isActive=true
        menu()
        if !test {
            window.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps:true)
        } else {
            window.orderBack(nil)
            DispatchQueue.main.asyncAfter(deadline:.now()+25) { self.finish(2) }
        }
        start()
    }
    func menu(){
        let main=NSMenu()
        func add(_ title:String,_ entries:[(String,String,String)]) {
            let menu=NSMenu(title:title)
            let parent=NSMenuItem()
            main.addItem(parent)
            parent.submenu=menu
            for (name,cmd,key) in entries {
                if name.isEmpty { menu.addItem(.separator()); continue }
                menu.addItem(withTitle:name,action:NSSelectorFromString(cmd),keyEquivalent:key)
            }
        }
        add("刊向",[("关于刊向  About","orderFrontStandardAboutPanel:",""),("","",""),("隐藏刊向  Hide","hide:","h"),("退出刊向  Quit","terminate:","q")])
        add("编辑  Edit",[("撤销  Undo","undo:","z"),("重做  Redo","redo:","Z"),("","",""),("剪切  Cut","cut:","x"),("复制  Copy","copy:","c"),("粘贴  Paste","paste:","v"),("全选  Select all","selectAll:","a")])
        add("窗口  Window",[("最小化  Minimize","performMiniaturize:","m"),("关闭  Close","performClose:","w")])
        NSApp.mainMenu=main
    }
    func start(){
        let proc=Process()
        proc.executableURL=Bundle.main.resourceURL!.appendingPathComponent("engine/JournalPilotEngine")
        proc.arguments=["--no-browser","--parent",String(ProcessInfo.processInfo.processIdentifier)]
        proc.standardOutput=stream
        proc.standardInput=FileHandle.nullDevice
        proc.terminationHandler={ [weak self] p in
            DispatchQueue.main.async {
                if let owner=self, !owner.terminating {
                    owner.fail("本地服务已停止，请重新打开应用。Local service stopped. Reopen the app.")
                }
            }
        }
        task=proc
        do { try proc.run() }
        catch { fail("无法启动本地服务。Local service could not start. Check the app bundle.");return }
        let out=stream.fileHandleForReading
        DispatchQueue.global(qos:.userInitiated).async {
            let line=String(data:out.availableData,encoding:.utf8)?.trimmingCharacters(in:.whitespacesAndNewlines) ?? ""
            DispatchQueue.main.async {
                guard let u=URL(string:line),u.host=="127.0.0.1",u.scheme=="http",let p=u.port else {return}
                self.port=p
                self.web.load(URLRequest(url:u))
            }
        }
    }
    func fail(_ text:String){
        if test {finish(3)}
        let a=NSAlert()
        a.messageText="刊向"
        a.informativeText=text
        a.runModal()
        NSApp.terminate(nil)
    }
    func webView(_ webView:WKWebView,didFinish navigation:WKNavigation!){
        spinner.removeFromSuperview()
        status.removeFromSuperview()
        if test { verify() }
    }
    func finish(_ code:Int32){
        terminating=true
        if let p=task,p.isRunning {p.terminate()}
        exit(code)
    }
    func verify(){
        let script="document.querySelectorAll('[data-journal]').length"
        web.evaluateJavaScript(script){value,error in
            self.checks += 1
            if let n=value as? Int, n>0 {
                print("JournalPilot native UI ready. Rows =",n)
                self.finish(0)
            } else if self.checks<60 {
                DispatchQueue.main.asyncAfter(deadline:.now()+0.25) {self.verify()}
            } else { self.finish(1) }
        }
    }
    func webView(_ webView:WKWebView,decidePolicyFor action:WKNavigationAction,decisionHandler:@escaping (WKNavigationActionPolicy)->Void){
        guard let u=action.request.url else {decisionHandler(.cancel);return}
        if u.scheme=="http" && u.host=="127.0.0.1" && u.port==port {
            decisionHandler(.allow)
        } else {
            if action.navigationType == .linkActivated && ["https","http"].contains(u.scheme ?? "") {
                NSWorkspace.shared.open(u)
            }
            decisionHandler(.cancel)
        }
    }
    func webView(_ webView:WKWebView,runOpenPanelWith parameters:WKOpenPanelParameters,initiatedByFrame frame:WKFrameInfo,completionHandler:@escaping ([URL]?)->Void){
        let p=NSOpenPanel()
        p.canChooseDirectories=false
        p.allowsMultipleSelection=false
        p.beginSheetModal(for:window){response in completionHandler(response == .OK ? p.urls : nil)}
    }
    func userContentController(_ controller:WKUserContentController,didReceive message:WKScriptMessage){
        guard message.frameInfo.isMainFrame, message.frameInfo.securityOrigin.host=="127.0.0.1",
              message.frameInfo.securityOrigin.port==port,
              let obj=message.body as? [String:String],let name=obj["name"],let content=obj["content"],
              (name.hasSuffix(".csv") || name.hasSuffix(".html")) else {return}
        let save=NSSavePanel()
        save.nameFieldStringValue=(name as NSString).lastPathComponent
        save.beginSheetModal(for:window){response in
            guard response == .OK,let url=save.url else {return}
            do { try content.write(to:url,atomically:true,encoding:.utf8) }
            catch { NSAlert(error:error).runModal() }
        }
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool {true}
    func applicationWillTerminate(_ note:Notification){
        terminating=true
        if let p=task,p.isRunning {p.terminate()}
    }
}
let app=NSApplication.shared
let delegate=Application()
app.setActivationPolicy(.regular)
app.delegate=delegate
app.run()
