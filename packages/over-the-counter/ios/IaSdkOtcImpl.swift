import Foundation
import IACore
import IAOverTheCounter
import IaSdkCore

@MainActor
@objc(IaSdkOtcImpl)
public class IaSdkOtcImpl: NSObject {
    @objc public static let shared = IaSdkOtcImpl()

    @objc private override init() {
        super.init()
    }

    @objc public func registerModule() {
        IaSdkCoreImpl.registerModule(.overTheCounter)
    }

    @objc(clearProductGridCacheWithResolve:reject:)
    public func clearProductGridCache(resolve: @escaping IaResolveBlock, reject: @escaping IaRejectBlock) {
        IaSdkPromise.run("clearProductGridCache", resolve: resolve, reject: reject) {
            let overTheCounter = try IASDK.overTheCounter
            await overTheCounter.clearProductGridCache()
            return nil
        }
    }

    @objc(setStartScreenCustomProductGrid:resolve:reject:)
    public func setStartScreenCustomProductGrid(
        _ customProductGrid: NSDictionary?,
        resolve: @escaping IaResolveBlock,
        reject: @escaping IaRejectBlock
    ) {
        IaSdkPromise.run("setStartScreenCustomProductGrid", resolve: resolve, reject: reject) {
            var grid: IACustomProductGrid?
            if let customProductGrid {
                guard let title = customProductGrid["title"] as? String,
                      let pzns = customProductGrid["pzns"] as? [String]
                else {
                    throw IaArgumentError(message: "customProductGrid needs a title and a pzns array.")
                }
                grid = IACustomProductGrid(title: title, pzns: pzns)
            }
            try IASDK.overTheCounter.setStartScreenCustomProductGrid(grid)
            return nil
        }
    }
}
