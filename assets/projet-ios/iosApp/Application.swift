import SwiftUI
import {{CADRE}}

@main
struct Application: App {
    var body: some Scene {
        WindowGroup { Racine().ignoresSafeArea() }
    }
}

/// L'interface commune. En Kotlin, dans `iosMain/kotlin/MainViewController.kt` :
/// `fun MainViewController() = ComposeUIViewController { App() }`
private struct Racine: UIViewControllerRepresentable {
    func makeUIViewController(context: Context) -> UIViewController { MainViewControllerKt.MainViewController() }
    func updateUIViewController(_ vue: UIViewController, context: Context) {}
}
