// Android versiyasini yozadi:  node scripts/version.js 1.0.3 12   (versionName versionCode)
const fs = require('fs');
const [name, code] = process.argv.slice(2);
if (!/^\d+(\.\d+){0,2}$/.test(name || '') || !/^[1-9]\d*$/.test(code || '')) {
  console.error('Ishlatish: node scripts/version.js 1.0.0 1'); process.exit(1);
}
const f = 'android/app/build.gradle';
let s = fs.readFileSync(f, 'utf8');
const out = s.replace(/versionCode \d+/, `versionCode ${code}`).replace(/versionName "[^"]*"/, `versionName "${name}"`);
if (!out.includes(`versionCode ${code}\n`) || !out.includes(`versionName "${name}"`)) { console.error('build.gradle ichida versiya topilmadi'); process.exit(1); }
fs.writeFileSync(f, out);
console.log(`Versiya: ${name} (${code})`);
