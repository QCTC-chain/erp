const CompressionWebpackPlugin = require("compression-webpack-plugin");

module.exports = {
  assetsDir: "static",
  configureWebpack:
    process.env.NODE_ENV === "production"
      ? {
          plugins: [
            new CompressionWebpackPlugin({
              algorithm: "gzip",
              test: /\.(js|css|json|txt|html|ico|svg)(\?.*)?$/i,
              threshold: 2048,
              deleteOriginalAssets: false,
              minRatio: 0.8,
            }),
          ],
        }
      : {},
  css: {
    loaderOptions: {
      less: {
        javascriptEnabled: true,
        modifyVars: {
          'primary-color': '#50799e',
          'text-color': '#6e6e6e',
          'border-color': '#eee',
          'nice-blue': '#f0f'

        },
      },
    },
  },
  devServer: {
    host: "0.0.0.0",
    port: 8080,
    public: process.env.DEV_SERVER_PUBLIC || undefined,
    disableHostCheck: true,
    proxy: {
      "/api": {
        target: process.env.VUE_APP_API_BASE_URL || "http://127.0.0.1:8000",
        changeOrigin: true,
      },
      "/open": {
        target: process.env.VUE_APP_API_BASE_URL || "http://127.0.0.1:8000",
        changeOrigin: false,
        xfwd: true,
      },
    },
  },
};
