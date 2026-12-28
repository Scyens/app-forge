import XCTest

/// Un essai par étape : chacun relance l'app sans effacer ses données, et peut se lancer seul.
@MainActor
final class Parcours: XCTestCase {
    private let ecran = Ecran()

    override func setUp() async throws { continueAfterFailure = false }

    func testOuverture() {
        ecran.lance()
        ecran.capture("ouverture")
    }
}
