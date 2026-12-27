// capacitor.config.json ni ASVA_URL (saytning HTTPS manzili) bo'yicha yozadi.
// Ishlatish:  ASVA_URL=https://asva.uz node scripts/prepare.js
const fs = require('fs');
const url = (process.env.ASVA_URL || '').replace(/\/+$/, '');
if (!/^https:\/\/[^/\s]+$/.test(url)) {
  console.error("ASVA_URL to'g'ri HTTPS manzil bo'lishi kerak, masalan https://asva.uz");
  process.exit(1);
}
const host = new URL(url).host;
const cfg = {
  appId: process.env.ASVA_APP_ID || 'uz.asva.app',
  appName: 'ASVA',
  webDir: 'www',
  server: {
    url,
    cleartext: false,
    androidScheme: 'https',
    errorPath: 'offline.html',
    allowNavigation: [host],
  },
  android: { allowMixedContent: false },
  ios: { contentInset: 'always' },
  plugins: {
    SplashScreen: { launchShowDuration: 900, launchAutoHide: true, backgroundColor: '#ffe94a', showSpinner: false },
    // Android 16 da ilova holat paneli ostigacha chiziladi; sayt CSS'i env(safe-area-inset-*) bilan joy qoldiradi
    SystemBars: { insetsHandling: 'css', initialViewportFitValueHint: 'cover', style: 'DEFAULT' },
  },
};
fs.writeFileSync('capacitor.config.json', JSON.stringify(cfg, null, 2) + '\n');
console.log('capacitor.config.json yozildi:', url, '|', cfg.appId);
