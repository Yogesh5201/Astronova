// Babel configuration for the Astrova mobile app.
//
// `babel-preset-expo` is all that is required for Expo SDK 53 + Expo Router:
// it wires up the React Native JSX runtime and the expo-router transform.
// Path aliases (`@/*`, `@astrova/core`) are resolved by Metro via this app's
// tsconfig.json "paths" (Expo reads them automatically), so no
// module-resolver plugin is needed here.
module.exports = function (api) {
  api.cache(true);
  return {
    presets: ['babel-preset-expo'],
  };
};
