import UIKit
import XCTest

/// Les gestes d'un parcours. On vise comme avec `ecran.py` : « #repère » pour un identifiant (`accessibilityIdentifier`,
/// `testTag` de Compose), « =texte » pour un texte exact, sinon un morceau de texte. Une espace insécable vaut une espace.
@MainActor
final class Ecran {
    let app = XCUIApplication()

    /// Une valeur transmise par `iphone.py essayer --variable NOM`.
    func valeur(_ nom: String) -> String { ProcessInfo.processInfo.environment[nom] ?? "" }

    func lance(langue: String = "fr", arguments: [String] = []) {
        app.launchArguments = ["-AppleLanguages", "(\(langue))"] + arguments
        app.launch()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 30), "l'app ne s'ouvre pas")
    }

    private func cherche(_ vise: String) -> XCUIElementQuery {
        let tous = app.descendants(matching: .any)
        if vise.hasPrefix("#") { return tous.matching(identifier: String(vise.dropFirst())) }
        let exact = vise.hasPrefix("=")
        let motif = NSRegularExpression.escapedPattern(for: exact ? String(vise.dropFirst()) : vise)
            .replacingOccurrences(of: "[ \u{a0}\u{202f}]", with: "[ \u{a0}\u{202f}]", options: .regularExpression)
        return tous.matching(NSPredicate(format: "label MATCHES %@", exact ? motif : "(?s).*\(motif).*"))
    }

    @discardableResult
    func attends(_ vise: String, _ secondes: TimeInterval = 20, fichier: StaticString = #filePath, ligne: UInt = #line) -> XCUIElement {
        let element = cherche(vise).firstMatch
        if !element.waitForExistence(timeout: secondes) { echoue("« \(vise) » absent après \(Int(secondes)) s", fichier, ligne) }
        return element
    }

    func attendsAbsence(_ vise: String, _ secondes: TimeInterval = 20, fichier: StaticString = #filePath, ligne: UInt = #line) {
        if !cherche(vise).firstMatch.waitForNonExistence(timeout: secondes) { echoue("« \(vise) » encore là après \(Int(secondes)) s", fichier, ligne) }
    }

    func touche(_ vise: String, _ secondes: TimeInterval = 20, fichier: StaticString = #filePath, ligne: UInt = #line) {
        let element = attends(vise, secondes, fichier: fichier, ligne: ligne)
        // Sous le clavier, le toucher tomberait sur une touche. La bande des mots proposés déborde au-dessus de son cadre.
        if let haut = hautDuClavier(), let bas = (try? element.snapshot())?.frame.maxY, bas > haut - 50 { fermeClavier() }
        let fin = Date().addingTimeInterval(secondes)
        var tour = 0
        while !(element.exists && element.isHittable && element.isEnabled) {
            if Date() > fin { echoue("« \(vise) » hors d'atteinte ou grisé", fichier, ligne); return }
            if element.exists && element.isEnabled { glisse(versLeHaut: tour < 6); tour = (tour + 1) % 12 } else { Thread.sleep(forTimeInterval: 0.25) }
        }
        element.tap()
    }

    /// Lettre par lettre, puis relecture : tapée d'un coup, une valeur perd des caractères dans un champ Compose.
    /// `typeText` écrit son argument dans le journal de l'essai : des valeurs d'essai seulement, jamais un vrai secret.
    func ecris(_ vise: String, _ valeur: String, secret: Bool = false, fichier: StaticString = #filePath, ligne: UInt = #line) {
        let nu = { (t: String) in t.filter { $0.isLetter || $0.isNumber } }
        for pause in [0.03, 0.3] {
            touche(vise, fichier: fichier, ligne: ligne)
            Thread.sleep(forTimeInterval: 0.8)
            let element = attends(vise, fichier: fichier, ligne: ligne)
            if let ancien = element.value as? String, !ancien.isEmpty {
                app.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: ancien.count + 2))
            }
            for lettre in valeur { app.typeText(String(lettre)); Thread.sleep(forTimeInterval: pause) }
            if secret || element.elementType == .secureTextField { return }
            let fin = Date().addingTimeInterval(3)
            repeat {
                if nu(element.value as? String ?? element.label).contains(nu(valeur)) { return }
                Thread.sleep(forTimeInterval: 0.2)
            } while Date() < fin
        }
        echoue("« \(vise) » ne contient pas la valeur écrite", fichier, ligne)
    }

    /// La vraie touche d'action, en bas à droite : `typeText("\n")` ne ferme pas le clavier d'un champ Compose. Un pavé
    /// numérique n'en a pas, et sa dernière touche efface : ne rien y toucher.
    func fermeClavier() {
        guard let clavier = try? app.keyboards.firstMatch.snapshot() else { return }
        func touches(_ n: XCUIElementSnapshot) -> [XCUIElementSnapshot] {
            ([.key, .button].contains(n.elementType) && !n.frame.isEmpty ? [n] : []) + n.children.flatMap(touches)
        }
        let toutes = touches(clavier), largeurs = toutes.map(\.frame.width).sorted()
        guard let espace = toutes.max(by: { $0.frame.width < $1.frame.width }), espace.frame.width > 1.6 * largeurs[largeurs.count / 2],
              let action = toutes.filter({ abs($0.frame.midY - espace.frame.midY) < 6 && $0.frame.minX >= espace.frame.maxX - 1 })
                  .max(by: { $0.frame.maxX < $1.frame.maxX }) else { return }
        app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: action.frame.midX, dy: action.frame.midY)).tap()
        _ = app.keyboards.firstMatch.waitForNonExistence(timeout: 1.5)
    }

    /// Lu par instantané : demander le cadre directement fait échouer l'essai si le clavier se ferme au même moment.
    private func hautDuClavier() -> CGFloat? { (try? app.keyboards.firstMatch.snapshot())?.frame.minY }

    /// Depuis la marge droite : un geste parti d'un champ ne défile pas, et le bord gauche est celui du retour.
    func glisse(versLeHaut: Bool = true) {
        let ecran = app.frame, haut = ecran.minY + 0.15 * ecran.height, bas = (hautDuClavier() ?? ecran.maxY) - 0.2 * ecran.height
        let point = { (y: CGFloat) in self.app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: ecran.maxX - 9, dy: y)) }
        point(versLeHaut ? bas : haut).press(forDuration: 0.05, thenDragTo: point(versLeHaut ? haut : bas), withVelocity: .default, thenHoldForDuration: 0.1)
    }

    /// Dans le dossier de `iphone.py essayer --captures`.
    func capture(_ nom: String) {
        Thread.sleep(forTimeInterval: 0.6)
        guard let dossier = ProcessInfo.processInfo.environment["CAPTURES"] else { return }
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: dossier).appendingPathComponent(nom + ".png"))
    }

    /// Ce qui est à l'écran, sans jamais la valeur des champs : elle peut être secrète.
    private func echoue(_ raison: String, _ fichier: StaticString, _ ligne: UInt) {
        func textes(_ n: XCUIElementSnapshot) -> [String] {
            let champ = [.textField, .secureTextField, .textView, .keyboard].contains(n.elementType)
            let ici = [n.identifier.isEmpty ? "" : "#" + n.identifier, champ ? "" : n.label].filter { !$0.isEmpty }.joined(separator: " ")
            return (ici.isEmpty ? [] : [ici]) + (n.elementType == .keyboard ? [] : n.children.flatMap(textes))
        }
        capture("echec")
        let vus = (try? app.snapshot()).map(textes) ?? []
        XCTFail(raison + ". Écran : " + vus.prefix(40).joined(separator: " | "), file: fichier, line: ligne)
    }
}
