import XCTest
@testable import ARCHiDesktop

final class SeedRecordInspectorTests: XCTestCase {
    func testSelectionRejectsOldSessionsAndAmbiguousOrWithdrawnRecords() {
        var node = CompanionGraphNode(id: "a", title: "A", subtitle: "", kind: .source,
            status: "Current", details: [], target: nil)
        func resolve(_ rows: [CompanionGraphNode], session: String = "active") -> CompanionGraphNode? {
            SeedSelection.resolve("a", in: .init(nodes: rows, edges: [], truncatedCount: 0),
                session: session, current: "active")
        }
        XCTAssertEqual(resolve([node]), node)
        XCTAssertNil(resolve([node], session: "previous"))
        XCTAssertNil(resolve([node, node]))
        XCTAssertNil(resolve([]))
        node.presentationState = .withdrawn
        XCTAssertNil(resolve([node]))
    }

    func testFrameBoundsAndRevisions() {
        let first = CompanionGraph.sourceNodeID(name: "frame", revision: 1, digest: "a")
        XCTAssertNotEqual(first, CompanionGraph.sourceNodeID(name: "frame", revision: 2, digest: "a"))
        XCTAssertNotEqual(first, CompanionGraph.sourceNodeID(name: "frame", revision: 1, digest: "b"))
        let region = PixelRegion(x: 2, y: 2, width: 8, height: 8)
        XCTAssertTrue(region.fits(width: 10, height: 10))
        XCTAssertFalse(region.fits(width: 9, height: 10))
    }
}
