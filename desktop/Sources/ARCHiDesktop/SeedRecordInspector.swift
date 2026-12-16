import SwiftUI
import ARCHiSpatial

/// Resolve only the current map selection. No cached records or provider requests.
enum SeedSelection {
    static func resolve(_ id: String?, in snapshot: CompanionGraphSnapshot,
                        session: String, current: String) -> CompanionGraphNode? {
        guard session == current, !session.isEmpty, let id,
              let node = snapshot.nodes.first(where: { $0.id == id }),
              node.presentationState != .withdrawn, node.presentationState != .unavailable,
              snapshot.nodes.lazy.filter({ $0.id == id }).prefix(2).count == 1 else { return nil }
        return node
    }

    static func invocation(for id: String, receipts: [AssistantLaneReceipt]) -> HamptonInvocationReceipt? {
        for receipt in receipts where receipt.provider == .qwen {
            let key = CompanionGraph.receiptKey(receipt)
            for (index, call) in (receipt.localInvocationReceipts ?? []).prefix(32).enumerated() {
                if CompanionGraph.invocationNodeID(requestID: key, index: index, invocation: call) == id {
                    return call
                }
            }
        }
        return nil
    }
}

@MainActor
struct SeedRecordInspector: View {
    @ObservedObject var store: CompanionStore
    let snapshot: CompanionGraphSnapshot
    let scene: CompanionParticleScene?
    let sessionID: String

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 8) {
                if !store.isShuttingDown, store.profileRecoveryBlock == nil,
                   let node = SeedSelection.resolve(store.selectedGraphNodeID, in: snapshot,
                        session: sessionID, current: store.liminalStructureSessionID) {
                    let object = RepresentationObjectReference(semanticObjectID: node.id,
                        artifactID: "native-map", revision: LiminalKnowledgeBindings.digest(snapshot))
                    let reference = RepresentationReference.node(.init(object: object,
                        graphID: "native-map", nodeID: node.id))
                    if reference.isWellFormed {
                        Text(node.title).font(.headline)
                        let links = snapshot.edges.filter { $0.source == node.id || $0.target == node.id }
                        row("Nodes", "\(node.kind.title) · \(links.count) links · \(node.id)")
                        particles(node)
                        neurons(node)
                        pixels(node)
                        controller(node)
                        Text("Map revision \(object.revision)").foregroundStyle(.secondary)
                    } else {
                        Text("The current record has no valid representation ID.")
                    }
                } else {
                    Text("Select a memory to inspect its Seed particle. In All activity, select a model call, image source or document revision.")
                }
            }.frame(maxWidth: .infinity, alignment: .leading).font(.caption).textSelection(.enabled)
        }.frame(maxHeight: 176)
    }

    private func row(_ title: String, _ value: String) -> some View {
        HStack(alignment: .firstTextBaseline) {
            Text(title).bold().frame(width: 76, alignment: .leading)
            Text(value).fixedSize(horizontal: false, vertical: true)
        }
    }

    @ViewBuilder private func particles(_ node: CompanionGraphNode) -> some View {
        if let scene, scene.sessionID == sessionID, scene.graph.nodes.contains(node),
           let particle = scene.field.particles.first(where: { $0.nodeID == node.id }) {
            let ref = RepresentationReference.particles(.init(object: .init(semanticObjectID: node.id,
                artifactID: scene.originDigest, revision: scene.graphDigest), emitterID: sessionID,
                checkpointID: scene.digest))
            if ref.isWellFormed {
                row("Particles", "Seed layout · x \(particle.orb.x.formatted()) · y \(particle.orb.y.formatted()) · \(scene.digest.prefix(12))")
            }
        } else {
            row("Particles", "No matching Seed particle in this session.")
        }
    }

    @ViewBuilder private func neurons(_ node: CompanionGraphNode) -> some View {
        if node.kind == .invocation, let call = SeedSelection.invocation(for: node.id,
            receipts: store.compareResults.values.compactMap(\.receipt)) {
            if let model = call.model {
                let ref = RepresentationReference.neural(.init(object: .init(semanticObjectID: node.id,
                    artifactID: call.inputDigest, revision: model.digest), modelID: model.name,
                    checkpointID: model.digest))
                if ref.isWellFormed {
                    row("Model", "\(model.name) · \(model.digest)")
                }
            }
            if call.representationReceipt.status == .recorded, let assay = call.representationReceipt.assay,
               let sample = assay.samples.last {
                row("Neurons", "Recorded projection · layer \(assay.basis.layer) · \(assay.samples.count) samples · latest coordinate \(sample.coordinate.formatted()) · \(assay.phase)")
            } else {
                row("Neurons", call.representationReceipt.detail)
            }
        } else {
            row("Neurons", "Select a recorded local model call in All activity.")
        }
    }

    @ViewBuilder private func pixels(_ node: CompanionGraphNode) -> some View {
        if node.kind == .source, let doc = store.imageRegionWorkingSource,
           let image = store.imageRegionWorkingImage, doc.source.isValid,
           image.imageSHA256 == doc.source.imageSHA256,
           image.pixelWidth == doc.source.pixelWidth, image.pixelHeight == doc.source.pixelHeight,
           store.sourceName == doc.title, store.sharedText.utf8.elementsEqual(doc.text.utf8),
           node.id == CompanionGraph.sourceNodeID(name: doc.title, revision: store.sourceRevision,
               digest: LessonSource.digest(of: doc.text)),
           let box = try? ImageRegionReader.pixelRect(for: doc.source.region, in: image) {
            let region = PixelRegion(x: Int(box.minX), y: Int(box.minY), width: Int(box.width), height: Int(box.height))
            let ref = RepresentationReference.pixels(.init(object: .init(semanticObjectID: node.id,
                artifactID: image.imageSHA256, revision: String(store.sourceRevision)), frameIndex: 0,
                frameWidth: image.pixelWidth, frameHeight: image.pixelHeight, region: region))
            if ref.isWellFormed {
                row("Pixels", "\(region.width) × \(region.height) at (\(region.x), \(region.y)) · reviewed source")
                ImageRegionCanvas(image: image, region: doc.source.region).frame(height: 110)
            }
        } else {
            row("Pixels", "No current reviewed image region linked to this selection.")
        }
    }

    @ViewBuilder private func controller(_ node: CompanionGraphNode) -> some View {
        if let record = store.documentWork.records.first(where: { DocumentWorkGraph.nodeID(recordID: $0.id) == node.id }),
           let decision = record.q2eDecision, decision.domain == "document-revision",
           decision.contextID == record.sourceDigest, decision.isValid {
            row("Q2E", "\(decision.lane.title) · v\(decision.revision) · \(decision.reason)")
            let values = decision.laneWeights.sorted { $0.key < $1.key }
            row("Weights", values.map { "\($0.key) \($0.value.formatted())" }.joined(separator: " · "))
        } else if let evidence = node.evidenceTrail.first(where: { $0.stage == .adaptation }) {
            row("Q2E", evidence.summary)
        } else {
            row("Q2E", "No verified decision attached to this record.")
        }
    }
}
