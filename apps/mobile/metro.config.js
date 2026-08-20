// Metro configuration for the Astrova monorepo.
// Reference: https://docs.expo.dev/guides/monorepos/
//
// The mobile app lives at apps/mobile and depends on the workspace package
// @astrova/core (packages/core). Two things make that resolvable:
//   1. watchFolders — let Metro see files anywhere in the monorepo.
//   2. nodeModulesPaths — resolve deps from the app first, then the hoisted
//      root node_modules (npm workspaces hoists most deps to the root).
// @astrova/core itself is resolved two ways for robustness: via this app's
// tsconfig.json "paths" (Expo/Metro read them) and via its package.json
// "main"/"exports" through the workspace symlink in node_modules.
const { getDefaultConfig } = require('expo/metro-config');
const path = require('path');

const projectRoot = __dirname;
const workspaceRoot = path.resolve(projectRoot, '../..');

const config = getDefaultConfig(projectRoot);

config.watchFolders = [workspaceRoot];
config.resolver.nodeModulesPaths = [
  path.resolve(projectRoot, 'node_modules'),
  path.resolve(workspaceRoot, 'node_modules'),
];

module.exports = config;
