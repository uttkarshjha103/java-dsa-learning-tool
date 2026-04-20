module.exports = {
  testEnvironment: 'node',
  testMatch: ['**/*.test.js'],
  transform: {
    '^.+\\.js$': 'babel-jest'
  },
  collectCoverageFrom: [
    'src/**/*.js',
    '!src/**/*.test.js'
  ],
  coveragePathIgnorePatterns: [
    '/node_modules/',
    '/dist/'
  ],
  // Use jsdom for E2E and popup tests, node for background tests
  projects: [
    {
      displayName: 'unit',
      testEnvironment: 'node',
      testMatch: ['**/src/background/**/*.test.js']
    },
    {
      displayName: 'dom',
      testEnvironment: 'jsdom',
      testMatch: ['**/src/e2e/**/*.test.js', '**/src/popup/**/*.test.js']
    }
  ]
};
