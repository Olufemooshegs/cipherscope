const crypto = require('crypto');

crypto.generateKeyPairSync('ec', { namedCurve: 'P-256' });
crypto.generateKeyPair('ec', { namedCurve: 'P-384' }, () => {});

const signer = crypto.createSign('ECDSA-SHA256');
