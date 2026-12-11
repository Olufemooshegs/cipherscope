const crypto = require('crypto');
const forge = require('node-forge');
const jsrsasign = require('jsrsasign');

const key1 = crypto.generateKeyPairSync('rsa', { modulusLength: 2048 });
const key2 = crypto.generateKeyPair('rsa', { modulusLength: 3072 }, () => {});
forge.pki.rsa.generateKeyPair({ bits: 2048 });
jsrsasign.KEYUTIL.generateKeypair('RSA', 2048);

const signer = crypto.createSign('RSA-SHA256');
const verifier = crypto.createVerify('RSA-SHA256');
