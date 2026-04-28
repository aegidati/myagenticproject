module.exports = {
  presets: ['module:metro-react-native-babel-preset'],
  plugins: [
    [
      'module-resolver',
      {
        root: ['./src'],
        extensions: ['.ios.js', '.android.js', '.js', '.ts', '.tsx', '.json'],
        alias: {
          '@saas/shared-types': '../packages/shared-types/index.ts',
          '@saas/api-client': '../packages/api-client/index.ts',
          '@saas/auth-shared': '../packages/auth-shared/index.ts',
        },
      },
    ],
  ],
};
