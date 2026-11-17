export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: false,
  devtools: { enabled: true },
  devServer: { host: '127.0.0.1', port: 3000 },
  runtimeConfig: {
    public: {
      wsBase: 'ws://127.0.0.1:8000'
    }
  },
  modules: ['nuance-ui', '@vueuse/nuxt', '@nuxt/icon'],
  icon: {provider: "iconify", clientBundle: {scan: true}},
  routeRules: {
    '/api/**': {
      proxy: {
        to: 'http://127.0.0.1:8000/**',
        // refresh_token ставится с Path=/auth, а браузер ходит на /api/auth/...
        cookiePathRewrite: { '/auth': '/api/auth' }
      }
    }
  }
})