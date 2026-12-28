# Start Screen

Acts as the central hub for the IhreApotheken experience, giving users quick access to:
  * Pharmacy details
  * Search and filter products
  * Scan prescriptions
  * Recent orders
  * Cart
  * Product recommendations

The start screen is part of the core package, `@ihreapotheken/ia-sdk-core`. Some of its sections are shown only when
the module they need is registered, e.g. the cart button with `@ihreapotheken/ia-sdk-ordering`.

## Launch
```typescript
await iaSdk.startDashboardActivity();
```

## Screen view
The start screen embedded in a tab bar with `IaSdkScreenView`.

```tsx
<Tab.Navigator screenOptions={{ headerShown: false }}>
  <Tab.Screen name="Home">
    {() => <IaSdkScreenView screen={IaSdkScreenViewId.StartScreen} style={{ flex: 1 }} />}
  </Tab.Screen>
  {/* Your other tabs. */}
</Tab.Navigator>
```

## Custom product grid
You can recommend your own products on the start screen. The grid is shown above "Aktuelle Angebote" and has the same
"Mehr laden" and "Alle ansehen" actions as the other product grids there.

```typescript
const overTheCounter = iaSdk.getModule<IaOverTheCounterModule>(IaBaseModule.OverTheCounter);
await overTheCounter.setStartScreenCustomProductGrid({
  title: 'Empfohlene Produkte',
  pzns: ['03464237', '00958281'],
});
```

- Requires the `@ihreapotheken/ia-sdk-over-the-counter` package. You can call it any time after `initialize`, e.g. once
  the PZNs have loaded from your backend. On Android earlier calls fail with an error.
- Products are shown in the order of the given PZNs. Blank PZNs are ignored, and the grid is shown only if at least one
  PZN is not blank.
- Product details (e.g. price and availability) always come from the user's selected pharmacy.
- If the start screen is already open, it updates.
- The grid is kept in memory only, it is not remembered after the app is restarted.
- Pass `null` to remove the grid.

> [!NOTE]
> Read [Presentation](../presentation.md) in order to understand how IA SDK screens can be presented in your app.
