export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  devServer: { host: '127.0.0.1', port: 3000 },
  runtimeConfig: {
    public: {
      wsBase: 'ws://127.0.0.1:8000'
    }
  },
  routeRules: {
    '/api/**': { proxy: 'http://127.0.0.1:8000/**' }
  }
})