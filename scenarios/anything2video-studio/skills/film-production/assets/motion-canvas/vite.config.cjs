const motionCanvas = require('@motion-canvas/vite-plugin').default;

module.exports = {
  base: './',
  plugins: [
    motionCanvas(),
    {
      name: 'studio-html-entry',
      enforce: 'post',
      config(config) {
        config.build.rollupOptions.input = 'index.html';
      }
    }
  ]
};
