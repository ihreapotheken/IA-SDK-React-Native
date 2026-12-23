package de.ihreapotheken.reactnative.otc

import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReadableMap
import com.facebook.react.module.annotations.ReactModule
import de.ihreapotheken.reactnative.core.IaSdkCoreModule
import de.ihreapotheken.reactnative.core.IaSdkRuntime
import de.ihreapotheken.reactnative.core.rejectMethod
import de.ihreapotheken.sdk.integrations.api.IaCustomProductGrid
import de.ihreapotheken.sdk.integrations.api.IaSdk
import de.ihreapotheken.sdk.otc.OtcModule

@ReactModule(name = IaSdkOtcModule.NAME)
class IaSdkOtcModule(
  reactContext: ReactApplicationContext,
) : NativeIaSdkOtcSpec(reactContext) {
  companion object {
    const val NAME = "IaSdkOtc"
  }

  override fun getName(): String = NAME

  override fun registerModule() {
    IaSdkCoreModule.registerModuleType(OtcModule)
  }

  override fun setStartScreenCustomProductGrid(customProductGrid: ReadableMap?, promise: Promise) {
    val grid = customProductGrid?.let {
      val title = it.getString("title")
      val pzns = it.getArray("pzns")
      if (title == null || pzns == null) {
        promise.reject("ARG_ERROR", "customProductGrid needs a title and a pzns array.")
        return
      }
      IaCustomProductGrid(
        title = title,
        pzns = (0 until pzns.size()).mapNotNull { index -> pzns.getString(index) },
      )
    }
    // The SDK ignores calls made before init.
    if (!IaSdkRuntime.requireInitialized(promise)) return
    try {
      IaSdk.otc.setStartScreenCustomProductGrid(grid)
      promise.resolve(null)
    } catch (e: Exception) {
      promise.rejectMethod("setStartScreenCustomProductGrid", e.message, e)
    }
  }
}
