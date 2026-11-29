import UIKit
import WebKit

@main
final class WebKitProbe: UIResponder, UIApplicationDelegate {
  func application(
    _ application: UIApplication, configurationForConnecting session: UISceneSession,
    options: UIScene.ConnectionOptions
  ) -> UISceneConfiguration {
    let configuration = UISceneConfiguration(name: "Trial", sessionRole: session.role)
    configuration.delegateClass = ProbeScene.self
    return configuration
  }
}

final class ProbeScene: UIResponder, UIWindowSceneDelegate {
  var window: UIWindow?

  func scene(
    _ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions
  ) {
    guard let scene = scene as? UIWindowScene else { return }
    let controller = UIViewController()
    let web = WKWebView(frame: .zero, configuration: WKWebViewConfiguration())
    controller.view = web
    let window = UIWindow(windowScene: scene)
    window.rootViewController = controller
    window.makeKeyAndVisible()
    self.window = window
    let device = UIDevice.current.userInterfaceIdiom == .pad ? "ipad" : "iphone"
    web.load(URLRequest(url: URL(string: "http://127.0.0.1:5391/probe?device=\(device)-webview")!))
  }
}
