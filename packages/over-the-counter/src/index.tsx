import type {
  IaCustomProductGrid,
  IaOverTheCounterModule,
  ProductSearchOptions,
} from '@ihreapotheken/ia-sdk-interface';
import { IaBaseModule } from '@ihreapotheken/ia-sdk-interface';
import { IaSdkInternal, warnUnsupported } from '@ihreapotheken/ia-sdk-core';
import IaSdkOtcNative from './NativeIaSdkOtc';

/**
 * Implementation of the Over-the-Counter module for the ia.de AppSDK.
 * Provides product browsing and purchasing functionality.
 */
export class IaModuleOverTheCounter implements IaOverTheCounterModule {
  readonly moduleType = IaBaseModule.OverTheCounter;

  /**
   * Register the OTC module with the native SDK.
   */
  async register(): Promise<void> {
    IaSdkOtcNative.registerModule();
  }

  /**
   * Launches the product search screen experience on top of the navigation stack.
   *
   * @param options.focusesOnAppear Whether the search field is focused when
   * the screen opens. On Android `true` opens the search input screen. On iOS
   * unset keeps the SDK default.
   */
  async launchProductSearchRoute(
    options?: ProductSearchOptions
  ): Promise<void> {
    return IaSdkInternal.launchScreen(IaSdkInternal.screens.SEARCH, {
      focusesOnAppear: options?.focusesOnAppear ?? null,
    });
  }

  /**
   * Clears the cached products of product grids, so they're loaded again the
   * next time they're shown (iOS only).
   */
  async clearProductGridCache(): Promise<void> {
    if (
      warnUnsupported('IaModuleOverTheCounter', 'clearProductGridCache', 'ios')
    ) {
      return;
    }
    return IaSdkOtcNative.clearProductGridCache!();
  }

  /**
   * Shows a product grid with the given products on the SDK start screen,
   * above "Aktuelle Angebote", or removes it with `null`.
   *
   * The grid is shown only when at least one PZN is not blank. It is kept in
   * memory only, so set it again on every app start. Call it after
   * `initialize`, for example once the PZNs have loaded: an open start screen
   * updates.
   */
  async setStartScreenCustomProductGrid(
    customProductGrid: IaCustomProductGrid | null
  ): Promise<void> {
    return IaSdkOtcNative.setStartScreenCustomProductGrid(
      customProductGrid
        ? { title: customProductGrid.title, pzns: customProductGrid.pzns }
        : null
    );
  }
}

export default IaModuleOverTheCounter;

export { IaProductGrid } from './IaProductGrid';
export type { IaProductGridProps } from './IaProductGrid';
export { IaProductDisplayType } from '@ihreapotheken/ia-sdk-interface';
export type {
  IaCustomProductGrid,
  ProductSearchOptions,
} from '@ihreapotheken/ia-sdk-interface';
