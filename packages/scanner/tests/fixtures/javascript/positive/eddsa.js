const crypto = require('crypto');

crypto.generateKeyPairSync('ed25519');
crypto.generateKeyPair('ed25519', {}, () => {});
